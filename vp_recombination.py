"""Opt-in RP event rules; segment detection and drawing are deliberately separate.

Rules use ordered pairwise transitions, not distance-only voting. Joint sibling
states are checked against a two-parent inheritance model. Conflicting detected
states remain uncertain observations; this module never rewrites their bands.
"""
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
from math import ceil
import json
from io import BytesIO
import os
from pathlib import Path
import tarfile
import tempfile
from threading import Lock

import numpy as np
import pandas as pd


STATES = {'black': 0, 'blue': 1, 'orange': 2}
STATE_NAMES = {0: 'NIR', 1: 'HIR', 2: 'FIR', None: 'UNKNOWN'}
DEFAULT_ARCHIVE = Path(__file__).resolve().parent / 'minmap/bherer2017/Refined_genetic_map_b37.tar.gz'
_map_lock = Lock()

# Provisional quality guard, not a biological minimum crossover distance.
# All structural and segment-support conditions below must also hold.
SUSPECT_CLUSTER_MAX_CM = 0.5
MARGINAL_FIR_SUPPORT_FRACTION = 0.10


@dataclass(frozen=True)
class Transition:
    pair: tuple[str, str]
    bp: int
    before: int | None
    after: int | None
    previous_marker_bp: int

    @property
    def fir(self):
        return 2 in (self.before, self.after)


@dataclass
class PairEvidence:
    pair: tuple[str, str]
    positions: np.ndarray
    states: tuple[int | None, ...]

    def state_at(self, bp):
        index = int(np.searchsorted(self.positions, bp, side='right'))-1
        return self.states[index] if 0 <= index < len(self.states) else None


def collect_evidence(pair_plots, siblings, chromosome_length, ignore_coverage_transitions=False):
    """Copy plot evidence, including directions; do not mutate input frames.

    previous_marker_bp describes a display-bin interval, NOT a statistical
    crossover confidence bound. Segment calls can have wider uncertainty.
    """
    evidence, transitions = [], []
    for name, plot in pair_plots:
        pair = tuple(name.split('-'))
        if len(pair) != 2 or not set(pair).issubset(siblings):
            continue
        clean = plot.loc[(plot['position'] > 0) & (plot['position'] < chromosome_length)]
        clean = clean.sort_values('position').drop_duplicates('position', keep='last')
        positions = clean['position'].to_numpy(dtype=np.int64, copy=True)
        states = tuple(STATES.get(color) for color in clean['bar'])
        item = PairEvidence((pair[0], pair[1]), positions, states)
        evidence.append(item)
        previous = None
        for index in range(len(positions)):
            if ignore_coverage_transitions and states[index] is None:
                continue
            if previous is not None and states[index] != states[previous]:
                transitions.append(Transition(item.pair, int(positions[index]),
                    states[previous], states[index], int(positions[previous])))
            previous = index
    return evidence, sorted(transitions, key=lambda item: (item.bp, item.pair))


def _inheritance_constraints(observations, switched=None, maternal=False):
    """Encode sharing with maternal bits m and q = maternal XOR paternal.

    HIR requires unequal q bits. NIR/FIR require equal q bits and respectively
    unequal/equal maternal bits. The two parity graphs are independent, so
    solving them is exact without enumerating 2**(2*n) inheritance states.
    After a crossover, q changes for the child; m changes only for a maternal
    crossover. Transform after-observations back to the before variables.
    """
    q_constraints, m_constraints = [], []
    for pair, value in observations.items():
        if value is None:
            continue
        if value not in (0, 1, 2):
            raise ValueError('Inheritance observations must be NIR/HIR/FIR or unknown')
        changed = int(switched in pair)
        q_constraints.append((pair, int(value == 1) ^ changed))
        if value != 1:
            m_constraints.append((pair, int(value == 0) ^ int(maternal and changed)))
    return q_constraints, m_constraints


def _parity_consistent(siblings, constraints):
    edges = {kit: [] for kit in siblings}
    for pair, parity in constraints:
        a, b = pair
        edges[a].append((b, parity))
        edges[b].append((a, parity))
    values = {}
    for kit in siblings:
        if kit in values:
            continue
        values[kit] = 0
        pending = [kit]
        while pending:
            current = pending.pop()
            for other, parity in edges[current]:
                expected = values[current] ^ parity
                if other in values:
                    if values[other] != expected:
                        return False
                else:
                    values[other] = expected
                    pending.append(other)
    return True


def inheritance_consistent(observations, siblings):
    """Existence of a maternal/paternal inheritance state, not a SNP classifier."""
    q_constraints, m_constraints = _inheritance_constraints(observations)
    return _parity_consistent(siblings, q_constraints) and _parity_consistent(siblings, m_constraints)


def single_event_siblings(before, after, siblings):
    """Which children could explain both observations with one parental switch?"""
    before_q, before_m = _inheritance_constraints(before)
    possible = set()
    for kit in siblings:
        for maternal in (False, True):
            after_q, after_m = _inheritance_constraints(after, kit, maternal)
            if (_parity_consistent(siblings, before_q+after_q)
                    and _parity_consistent(siblings, before_m+after_m)):
                possible.add(kit)
                break
    return possible


@lru_cache(maxsize=3)
def _load_map_series(archive_path, series):
    """Read a complete combined or EUR map series; immutable shared arrays."""
    if series not in ('sexavg', 'female', 'male'):
        raise ValueError('Map series must be sexavg, female or male')
    maps = {}
    names = {f'{series}_chr{chrom}.txt': chrom for chrom in range(1, 23)}

    def read_map(stream, chrom):
        frame = pd.read_csv(stream, sep='\t')
        bp = frame['pos'].to_numpy(dtype=np.int64, copy=True)
        cm = frame['cM'].to_numpy(dtype=float, copy=True)
        if (len(bp) < 2 or not bool(frame['chr'].astype(str).eq(f'chr{chrom}').all())
                or not np.isfinite(cm).all() or np.any(cm < 0)
                or np.any(np.diff(bp) <= 0) or np.any(np.diff(cm) < 0)):
            raise ValueError(f'Invalid {series} chromosome {chrom} map')
        bp.flags.writeable = cm.flags.writeable = False
        if chrom in maps:
            raise ValueError(f'Duplicate {series} chromosome {chrom} map')
        maps[chrom] = (bp, cm)

    path = Path(archive_path)
    if path.is_dir():
        for name, chrom in names.items():
            members = list(path.rglob(name))
            if len(members) != 1:
                raise ValueError(f'Expected exactly one {name} in {path}')
            read_map(members[0], chrom)
    else:
        # Sequential traversal avoids repeatedly decompressing the archive
        # from its start. Never extract member paths to disk.
        with tarfile.open(path, 'r|gz') as archive:
            for member in archive:
                name = Path(member.name).name
                if member.isfile() and name in names:
                    stream = archive.extractfile(member)
                    if stream is None:
                        raise ValueError(f'Cannot read map archive member: {member.name}')
                    with stream:
                        read_map(BytesIO(stream.read()), names[name])
    if len(maps) != 22:
        raise ValueError(f'Missing {series} maps: {sorted(set(range(1, 23))-set(maps))}')
    return maps


def load_map_series(archive_path=None, series='sexavg'):
    """Validated, thread-safe, cached Build 37 cumulative maps."""
    with _map_lock:
        return _load_map_series(str(Path(archive_path or DEFAULT_ARCHIVE).resolve()), series)


def map_separation(chromosome, start, end, archive_path=None, series='sexavg'):
    """Population map context only; never a hard RP grouping threshold."""
    if chromosome not in range(1, 23):
        return None, 'autosomal_map_not_applicable'
    if series not in ('sexavg', 'female', 'male'):
        raise ValueError('Map series must be sexavg, female or male')
    try:
        bp, cm = load_map_series(archive_path, series)[chromosome]
    except (OSError, ValueError, KeyError, tarfile.TarError) as error:
        return None, f'map_unavailable: {error}'
    if min(start, end) < bp[0] or max(start, end) > bp[-1]:
        return None, 'outside_map_range'
    return abs(float(np.interp(end, bp, cm)-np.interp(start, bp, cm))), 'available'


def _join_block_reason(group, addition, transitions, tolerance, siblings):
    members = group + [addition]
    if max(t.bp for t in members)-min(t.bp for t in members) >= max(1, tolerance):
        return 'outside_association_distance'
    counts = Counter(t.pair for t in members)
    if any(count > 1 for count in counts.values()):
        return 'same_pair_distinct_transitions'
    common = set.intersection(*(set(t.pair) for t in members))
    if not common:
        return 'no_common_sibling'
    lo, hi = min(t.bp for t in members), max(t.bp for t in members)
    if any(lo < t.bp < hi and not common.intersection(t.pair) for t in transitions):
        return 'intervening_third_pair_transition'
    before = {t.pair: t.before for t in members}
    after = {t.pair: t.after for t in members}
    if not common & single_event_siblings(before, after, siblings):
        return 'incompatible_single_event_directions'
    return None


def _joinable(group, addition, transitions, tolerance, siblings):
    return _join_block_reason(group, addition, transitions, tolerance, siblings) is None


def _observed_states(evidence, bp):
    return {item.pair: item.state_at(bp) for item in evidence}


def segment_absence_candidates(before, after, common, paired_model, siblings):
    """A black band reports no accepted segment, not proven IBD0.

    Keep positive HIR/FIR calls as constraints; relax absence of a reported
    segment only for a provisional assignment. Detection and grouping are intact.
    """
    relaxed_before = {pair: None if state == 0 else state for pair, state in before.items()}
    relaxed_after = {pair: None if state == 0 else state for pair, state in after.items()}
    return common & paired_model & single_event_siblings(relaxed_before, relaxed_after, siblings)


def apply_legacy_assignment_fallback(retained, transitions, evidence, tolerance):
    """Fill unresolved labels using upstream vote windows and stable tie order.

    Run after selection/quality checks: provisional votes cannot justify merging
    or dismissing RPs. Keep the model candidates and votes for inspection.
    """
    pair_order = {item.pair: index for index, item in enumerate(evidence)}
    ordered = sorted(transitions, key=lambda item: (pair_order[item.pair], item.bp))
    vote_anchors = {}
    previous = 0
    for bp in sorted({item.bp for item in transitions}):
        if bp-previous >= tolerance:
            previous = bp
        vote_anchors[bp] = previous or bp
    for decision in retained:
        if decision['assignment'] is not None:
            continue
        fir_points = [item['position_bp'] for item in decision['evidence']
                      if 'FIR' in (item['before'], item['after'])]
        point = min(fir_points) if fir_points else decision['start_bp']
        anchor = vote_anchors[point]
        votes = Counter(kit for item in ordered if abs(item.bp-anchor) < max(1, tolerance)
                        for kit in item.pair)
        # Every selected event includes an observed transition in this window.
        winner, count = votes.most_common(1)[0]
        decision['assignment'] = winner
        decision['assignment_basis'] = 'legacy_vote_fallback'
        decision['provisional_assignment'] = True
        decision['legacy_vote'] = dict(anchor_bp=anchor, votes=dict(votes),
            tied_siblings=[kit for kit, total in votes.items() if total == count],
            tie_break='first_in_pair_iteration_order',
            winner_outside_model_candidates=winner not in decision['assignment_candidates'])
        decision['unresolved'].append(
            'Provisional legacy vote: inheritance checks did not identify one sibling; tied votes use original pair order')


def displayed_assignments(retained, assign):
    """One sibling label per displayed RP, preserving supported assignments."""
    if not assign:
        return {}
    labels = {}
    for position in {item['position_bp'] for item in retained}:
        events = [item for item in retained if item['position_bp'] == position]
        if len(events) == 1 and events[0]['assignment'] is not None:
            labels[position] = events[0]['assignment']
        else:
            # One worksheet boundary can hold only one label. Prefer a supported
            # assignment over a fallback; preserve conflicting explanations.
            chosen = min(events, key=lambda item: item['assignment_basis'] == 'legacy_vote_fallback')
            labels[position] = chosen['assignment']
    return labels


def anchor_to_fir_endpoint(decision, segment_tables, preceding_rp=0):
    """Use a reported FIR end inside the first detected transition's marker bin.

    Apply only to the retained net-crossover candidate. A display-bin boundary
    is a fallback when no unambiguous segment endpoint supports that boundary.
    """
    candidates = []
    for transition in decision['evidence']:
        if (transition['before'], transition['after']) != ('FIR', 'HIR'):
            continue
        previous = transition['previous_display_marker_bp']
        for pair, _, fir in segment_tables:
            if pair != transition['pair'] or fir.empty:
                continue
            matches = [(int(row['Start Mb']), int(row['Finish Mb']))
                for _, row in fir.iterrows()
                if int(row['Start Mb']) <= previous <= int(row['Finish Mb'])
                and preceding_rp < int(row['Finish Mb']) <= decision['position_bp']
                and int(row['Finish Mb']) <= transition['position_bp']]
            if len(matches) == 1:
                start, end = matches[0]
                candidates.append((end, pair, start))
    if not candidates:
        return
    end, pair, start = min(candidates)
    decision['plot_position_bp'] = decision['position_bp']
    decision['position_bp'] = end
    decision['placement'] = 'fir_segment_endpoint'
    decision['endpoint_anchor'] = dict(pair=pair, segment_start_bp=start,
                                       segment_end_bp=end, source='FIR_segment_table')


def dismiss_suspect_clusters(decisions, evidence, chromosome,
                             segment_tables, fir_snp_min, archive_path=None):
    """Dismiss tightly clustered FIR/HIR reversals with a marginal FIR island.

    Three consecutive events must belong to the same sibling and all affected
    pairings, with synchronized FIR->HIR->FIR->HIR changes. Every unaffected pair
    must stay FIR. All affected comparisons must report an interior FIR island
    barely above the configured support cutoff. A short map span alone is never
    enough. This heuristic does not read or claim to verify prior cousin phasing.

    Suppress the two short reversals, retaining the first candidate when the
    flanks support one net crossover in that sibling. This retains an observed
    boundary, without inventing a replacement coordinate or resolving its error.
    """
    for item in decisions:
        item['status'] = 'retained'
    index = 0
    while index+2 < len(decisions):
        cluster = decisions[index:index+3]
        assignment = cluster[0]['assignment']
        if assignment is None or any(item['assignment'] != assignment for item in cluster):
            index += 1
            continue
        pair_sets = [{t['pair'] for t in item['evidence']} for item in cluster]
        expected_affected = {'-'.join(item.pair) for item in evidence if assignment in item.pair}
        if (pair_sets[0] != expected_affected
                or any(pairs != expected_affected for pairs in pair_sets[1:])):
            index += 1
            continue
        directions = [('FIR', 'HIR'), ('HIR', 'FIR'), ('FIR', 'HIR')]
        if any(len(item['evidence']) != len(expected_affected) or any(
                (t['before'], t['after']) != direction for t in item['evidence'])
                for item, direction in zip(cluster, directions)):
            index += 1
            continue
        affected = pair_sets[0]
        if any(assignment not in pair.split('-') for pair in affected):
            index += 1
            continue
        lo = min(item['start_bp'] for item in cluster)
        hi = max(item['end_bp'] for item in cluster)
        untouched = [item for item in evidence if assignment not in item.pair]
        if not untouched or any(item.state_at(lo-1) != 2 or any(
                state not in (2, None) for point, state in zip(item.positions, item.states)
                if lo <= point <= hi) for item in untouched):
            index += 1
            continue
        cm, map_status = map_separation(chromosome, lo, hi, archive_path)
        if cm is not None and cm > SUSPECT_CLUSTER_MAX_CM:
            index += 1
            continue
        review: dict[str, object] = dict(start_bp=lo, end_bp=hi, sibling=assignment,
            separation_cm=cm, max_span_cm=SUSPECT_CLUSTER_MAX_CM,
            map_status=map_status,
            support_source='sibling_transition_sequence_and_segment_tables',
            prior_cousin_phasing_automatically_checked=False)
        if cm is None or segment_tables is None or fir_snp_min is None:
            for item in cluster:
                item['cluster_quality_review'] = dict(review, decision='review_required',
                    reason='Map coverage or FIR support metadata unavailable; candidates retained')
                item['unresolved'].append('Rapid same-sibling FIR/HIR reversals need a cluster-quality review')
            index += 1
            continue
        support_limit = fir_snp_min + max(1, ceil(fir_snp_min*MARGINAL_FIR_SUPPORT_FRACTION))
        islands = []
        for pair, _, fir in segment_tables:
            if pair not in affected or fir.empty:
                continue
            for _, row in fir.iterrows():
                start, end, support = int(row['Start Mb']), int(row['Finish Mb']), int(row['No. SNPs'])
                if lo < start < end <= hi:
                    islands.append(dict(pair=pair, start_bp=start, end_bp=end, snps=support))
        # Each comparison must contain the same marginal island, not strong
        # independent support or merely an unrelated short segment nearby.
        if (len(islands) != len(affected) or {item['pair'] for item in islands} != affected
                or any(not fir_snp_min < item['snps'] <= support_limit for item in islands)
                or max(item['start_bp'] for item in islands) >= min(item['end_bp'] for item in islands)):
            index += 1
            continue
        siblings = sorted({kit for item in evidence for kit in item.pair})
        net_model = single_event_siblings(_observed_states(evidence, lo-1),
                                         _observed_states(evidence, hi), siblings)
        if net_model != {assignment}:
            index += 1
            continue
        anchor_to_fir_endpoint(cluster[0], segment_tables,
                               decisions[index-1]['position_bp'] if index else 0)
        retained_position = cluster[0]['position_bp']
        review.update(decision='collapsed_to_one_candidate',
            reason='rapid_same_sibling_reversals_with_marginal_fir_island',
            fir_snp_min=fir_snp_min, marginal_support_limit=support_limit, fir_islands=islands,
            detected_flanks_differ=cluster[0]['observed_before'] != cluster[-1]['observed_after'],
            net_crossover_sibling=assignment, retained_position_bp=retained_position,
            replacement_rp_inferred=False)
        cluster[0]['cluster_quality_review'] = review.copy()
        cluster[0]['unresolved'].append(
            'One net crossover is supported across the suspect cluster; first observed candidate retained provisionally, exact endpoint uncertain')
        for item in cluster[1:]:
            item['status'] = 'dismissed_suspect_cluster'
            item['cluster_quality_review'] = review.copy()
            item['unresolved'].append(
                'Brief reversal suppressed; first candidate retained for the net crossover, detected bands unchanged')
        index += 3  # Never chain overlapping windows into a larger dismissal.


def select_improved_rp_boundaries(pair_plots, chromosome_length, tolerance_kb,
                                  assign, siblings, chromosome, archive_path=None,
                                  segment_tables=None, fir_snp_min=None,
                                  ignore_coverage_transitions=False):
    """Return positions, assignments and per-event inspectable decisions.

    This conservative rule set is for three or more full siblings on autosomes. It
    preserves intervening evidence rather than optimizing for minimum RP count.
    Joint-state conflicts are disclosed, not silently repaired or forced into
    impossible inheritance states. Distance is association evidence only.
    """
    if len(siblings) < 3 or len(set(siblings)) != len(siblings):
        raise ValueError('Improved RP rules require at least three distinct full siblings')
    if not np.isfinite(tolerance_kb) or tolerance_kb < 0:
        raise ValueError('ARP_TOLERANCE must be finite and nonnegative')
    evidence, transitions = collect_evidence(pair_plots, siblings, chromosome_length,
                                            ignore_coverage_transitions)
    expected = {frozenset(pair) for pair in combinations(siblings, 2)}
    if len(evidence) != len(expected) or {frozenset(item.pair) for item in evidence} != expected:
        raise ValueError('Improved RP rules require all sibling pair comparisons exactly once')
    tolerance = tolerance_kb*1000
    groups = []
    # Establish FIR anchors first. Do not move them to NIR/HIR midpoints.
    for transition in (t for t in transitions if t.fir):
        compatible = [group for group in groups
                      if _joinable(group, transition, transitions, tolerance, siblings)]
        if compatible:
            min(compatible, key=lambda group: abs(transition.bp-group[0].bp)).append(transition)
        else:
            groups.append([transition])
    approximate = []
    for transition in (t for t in transitions if not t.fir):
        compatible = [group for group in groups
                      if _joinable(group, transition, transitions, tolerance, siblings)]
        if compatible:
            # Closest compatible FIR event, not the first FIR within a radius.
            min(compatible, key=lambda group: min(abs(transition.bp-t.bp) for t in group if t.fir)).append(transition)
        else:
            approximate.append(transition)
    approximate_groups = []
    for transition in approximate:
        compatible = [group for group in approximate_groups
                      if _joinable(group, transition, transitions, tolerance, siblings)]
        if compatible:
            min(compatible, key=lambda group: abs(transition.bp-group[0].bp)).append(transition)
        else:
            approximate_groups.append([transition])
    groups.extend(approximate_groups)
    labels, decisions = {}, []
    for group in groups:
        group.sort(key=lambda t: (t.bp, t.pair))
        lo, hi = group[0].bp, group[-1].bp
        fir_points = [t.bp for t in group if t.fir]
        position = min(fir_points) if fir_points else (lo+hi+1)//2
        before, after = _observed_states(evidence, lo-1), _observed_states(evidence, hi)
        full_model = single_event_siblings(before, after, siblings)
        common = set.intersection(*(set(t.pair) for t in group))
        paired_model = single_event_siblings({t.pair: t.before for t in group},
                                              {t.pair: t.after for t in group}, siblings)
        supported = common & paired_model if len(group) > 1 else full_model & common
        assignment = next(iter(supported)) if len(supported) == 1 else None
        relaxed = set()
        if assignment is None:
            relaxed = segment_absence_candidates(before, after, common, paired_model, siblings)
            if len(relaxed) == 1:
                assignment = next(iter(relaxed))
        provisional = assignment is not None and assignment in relaxed
        candidates = sorted({assignment} if assignment is not None else
                            relaxed or (common & paired_model) or common)
        unresolved = []
        if not inheritance_consistent(before, siblings) or not inheritance_consistent(after, siblings):
            unresolved.append('Detected surrounding states conflict with full-sibling inheritance; endpoints remain uncertain')
        if not full_model:
            unresolved.append('Complete surrounding observations do not establish one crossover')
        if assignment is None:
            unresolved.append('Sibling assignment is unresolved')
        if provisional:
            unresolved.append('Provisional assignment treats absence of a reported HIR/FIR segment as uncertain, not definite NIR')
        if assign and assignment is not None:
            labels[position] = assignment
        cm, status = map_separation(chromosome, lo, hi, archive_path)
        retention_reasons = set()
        for other in transitions:
            if other in group:
                continue
            if min(abs(other.bp-t.bp) for t in group) < max(1, tolerance):
                reason = _join_block_reason(group, other, transitions, tolerance, siblings)
                if reason:
                    retention_reasons.add(reason)
        if len(group) == 1 and not retention_reasons:
            retention_reasons.add('no_compatible_partner_within_association_distance')
        blocked_fir_merges = []
        for fixed in (t for t in group if t.fir):
            for other in (t for t in transitions if t.fir and t not in group):
                if _join_block_reason([fixed], other, transitions, tolerance, siblings) == 'intervening_third_pair_transition':
                    blocked_fir_merges.append(dict(other_fir_bp=other.bp,
                        intervening_positions=sorted({t.bp for t in transitions
                            if min(fixed.bp, other.bp) < t.bp < max(fixed.bp, other.bp)
                            and not (set(fixed.pair) & set(other.pair)).intersection(t.pair)})))
        decisions.append(dict(position_bp=position, assignment=assignment,
            assignment_candidates=candidates, provisional_assignment=provisional,
            assignment_basis=('segment_absence_relaxed_model' if provisional else
                              'joint_single_crossover_model' if assignment in full_model else
                              'paired_transition_intersection' if assignment is not None else 'unresolved'),
            placement='fir_anchor' if fir_points else 'nir_hir_midpoint',
            start_bp=lo, end_bp=hi, separation_kb=(hi-lo)/1000,
            separation_cm=cm, map_status=status, map_series='sexavg',
            rule='paired_transition_evidence' if len(group) > 1 else 'distinct_transition_retained',
            retention_reasons=sorted(retention_reasons), blocked_fir_merges=blocked_fir_merges,
            evidence=[dict(pair='-'.join(t.pair), position_bp=t.bp,
                before=STATE_NAMES[t.before], after=STATE_NAMES[t.after],
                previous_display_marker_bp=t.previous_marker_bp) for t in group],
            observed_before={'-'.join(pair): STATE_NAMES[value] for pair, value in before.items()},
            observed_after={'-'.join(pair): STATE_NAMES[value] for pair, value in after.items()},
            full_model_possible_siblings=sorted(full_model), unresolved=unresolved))
    decisions.sort(key=lambda item: item['position_bp'])
    dismiss_suspect_clusters(decisions, evidence, chromosome,
                             segment_tables, fir_snp_min, archive_path)
    retained = [item for item in decisions if item['status'] == 'retained']
    apply_legacy_assignment_fallback(retained, transitions, evidence, tolerance)
    positions = sorted({item['position_bp'] for item in retained})
    # Different events at an identical display coordinate cannot occupy separate
    # columns. Keep the evidence and disclose this rather than inventing a SNP.
    for decision in retained:
        if sum(item['position_bp'] == decision['position_bp'] for item in retained) > 1:
            decision['unresolved'].append('Multiple event explanations share one display coordinate')
    labels = displayed_assignments(retained, assign)
    return positions, labels, sorted(decisions, key=lambda item: item['position_bp'])


def write_decisions(path, chromosome_results):
    """Publish diagnostics only after successful workbook generation."""
    payload = dict(rp_set_rules='improved', chromosomes={str(chrom): result.get('rp_decisions', [])
        for chrom, result in sorted(chromosome_results.items())})
    audits = {str(chrom): result['joint_interval_audit']
              for chrom, result in sorted(chromosome_results.items())
              if result.get('joint_interval_audit') is not None}
    if audits:
        payload['joint_interval_audits'] = audits
    inferences = {str(chrom): result['chromosome_inference']
                  for chrom, result in sorted(chromosome_results.items())
                  if result.get('chromosome_inference') is not None}
    if inferences:
        payload['algorithm'] = 'chromosome_wide_inference'
        payload['chromosome_inferences'] = inferences
        payload['rendered_inheritance_audits'] = {
            str(chrom): result['rendered_inheritance_audit']
            for chrom, result in sorted(chromosome_results.items())
            if result.get('rendered_inheritance_audit') is not None}
    path = Path(path)
    descriptor, temporary = tempfile.mkstemp(prefix='.vp-rp-', suffix='.json', dir=path.parent)
    try:
        with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
            json.dump(payload, stream, indent=2)
            stream.write('\n')
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
