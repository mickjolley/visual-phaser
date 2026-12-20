"""Inspect joint flanks before accepting extra RP excursions.

These provisional error filters operate on evidence, not kit identities or
chromosome coordinates. All dismissed candidates remain in the decision log.
They do not change observed SNP colors or the legacy scanner's segment tables.
"""
import numpy as np
from typing import Any

from vp_recombination import inheritance_consistent, single_event_siblings


# Provisional quality limits, not universal biological crossover thresholds.
SPARSE_MISMATCH_FRACTION = 0.01
MARGINAL_FIR_CM_FRACTION = 0.10
MAX_INVALID_INTERVAL_FIR_CUTOFF_MULTIPLE = 2.0
STATE_VALUES = {'NIR': 0, 'HIR': 1, 'FIR': 2, 'UNKNOWN': None}


def observations(decision, side):
    return {tuple(pair.split('-')): STATE_VALUES[value]
            for pair, value in decision['observed_' + side].items()}


def strict_observations(decision, side, siblings):
    values = observations(decision, side)
    return all(value is not None for value in values.values()) and inheritance_consistent(values, siblings)


def audit_joint_intervals(pair_plots, siblings) -> dict[str, Any]:
    """Check every distinct observed interval and adjacent joint-state change.

    Checks diagnose observed evidence, including unresolved conflicting calls;
    passing a count comparison does not make those observations consistent.
    Multiple simultaneous events are not classified as impossible biology.
    """
    colors = {'black': 0, 'blue': 1, 'orange': 2, 'grey': None}
    sources = [(tuple(name.split('-')), plot.position.to_numpy(), plot.bar.to_numpy())
               for name, plot in pair_plots]
    axis = np.unique(np.concatenate([points for _, points, _ in sources]))
    intervals, transitions = [], []
    previous = None
    for start, end in zip(axis, axis[1:]):
        states = {}
        for pair, positions, bars in sources:
            i = np.searchsorted(positions, start, side='right')-1
            states[pair] = None if i < 0 else colors.get(bars[i])
        consistent = inheritance_consistent(states, siblings)
        partial = any(value is None for value in states.values())
        status = ('inconsistent' if not consistent else
                  'partial_consistent' if partial else 'consistent')
        text = {'-'.join(pair): ('UNKNOWN' if value is None else
                ('NIR', 'HIR', 'FIR')[value]) for pair, value in states.items()}
        if previous is not None and states == previous:
            intervals[-1]['end_bp'] = int(end)
            continue
        intervals.append(dict(start_bp=int(start), end_bp=int(end),
                              status=status, pair_states=text))
        if previous is not None:
            before_consistent = inheritance_consistent(previous, siblings)
            candidates = single_event_siblings(previous, states, siblings)
            if not before_consistent or not consistent:
                event_status = 'inconsistent_observed_flanks'
            elif partial or any(value is None for value in previous.values()):
                event_status = 'coverage_limited'
            elif not candidates:
                event_status = 'requires_multiple_events_or_conflicting_calls'
            elif len(candidates) == 1:
                event_status = 'single_event_supported'
            else:
                event_status = 'single_event_assignment_ambiguous'
            transitions.append(dict(position_bp=int(start), status=event_status,
                                    possible_single_event_siblings=sorted(candidates)))
        previous = states
    return dict(intervals=intervals, transitions=transitions,
                intervals_checked=len(intervals), transitions_checked=len(transitions),
                inconsistent_intervals=sum(row['status'] == 'inconsistent' for row in intervals),
                coverage_limited_intervals=sum(row['status'] == 'partial_consistent' for row in intervals),
                scope='all genomic pair-evidence intervals; diagnostics do not silently repair observed bands')


def dismiss_sparse_nir_excursions(decisions, interval_reviews, siblings, tolerance_kb,
                                 hir_snp_min):
    """Reject a short returning excursion supported by only two sparse loci.

    Require inverse NIR/HIR transitions in the same comparisons, the same unique
    single-event sibling at both ends, identical valid joint outer states, and
    at least the HIR support minimum of called SNPs in every affected pair.
    The two mismatch positions must be shared across those pair comparisons;
    observations involving one kit at the same loci are not independent support.
    """
    retained = [item for item in decisions if item['status'] == 'retained']
    for left, right in zip(retained, retained[1:]):
        if left['status'] != 'retained' or right['status'] != 'retained':
            continue
        if not 0 < right['position_bp']-left['position_bp'] < tolerance_kb*1000:
            continue
        starts = {item['pair']: item for item in left['evidence']}
        stops = {item['pair']: item for item in right['evidence']}
        if not starts or starts.keys() != stops.keys():
            continue
        if any((item['before'], item['after']) != ('HIR', 'NIR') for item in starts.values()):
            continue
        if any((item['before'], item['after']) != ('NIR', 'HIR') for item in stops.values()):
            continue
        a = set(left['full_model_possible_siblings'])
        b = set(right['full_model_possible_siblings'])
        if len(a) != 1 or a != b:
            continue
        if (left['observed_before'] != right['observed_after']
                or not strict_observations(left, 'before', siblings)
                or not strict_observations(left, 'after', siblings)
                or not strict_observations(right, 'after', siblings)):
            continue
        support = []
        for pair, edge in starts.items():
            matches = [row for row in interval_reviews
                       if row.get('evidence_source') == 'observed_mismatch_cluster'
                       and row['pair'] == pair and row['start_bp'] == edge['position_bp']
                       and row['end_bp'] <= stops[pair]['position_bp']]
            if len(matches) != 1:
                break
            row = matches[0]
            bad, good = row['opposite_homozygous_snps'], row.get('concordant_snps', 0)
            if bad != 2 or bad+good <= hir_snp_min or bad/(bad+good) > SPARSE_MISMATCH_FRACTION:
                break
            support.append(row)
        if len(support) != len(starts) or len({(row['start_bp'], row['end_bp']) for row in support}) != 1:
            continue
        review = dict(rule='sparse_two_locus_returning_NIR_excursion',
                      provisional=True, sibling=next(iter(a)),
                      start_bp=left['position_bp'], end_bp=right['position_bp'],
                      max_mismatch_fraction=SPARSE_MISMATCH_FRACTION,
                      support=support, unchanged_joint_flanks=True)
        for item in (left, right):
            item['status'] = 'dismissed_sparse_nir_excursion'
            item['joint_quality_review'] = review.copy()
            item['unresolved'].append('Provisional noise filter: two sparse shared mismatch loci do not establish a returning crossover pair')


def collapse_marginal_fir_conflicts(decisions, segment_tables, siblings, fir_cutoff,
                                   map_bp, map_cm):
    """Collapse a marginal FIR excursion followed by an invalid joint interval.

    Retain the reported FIR endpoint as the coordinate cue for a unique net
    event between valid joint flanks. This is not permission to discard a strong
    FIR island, to bridge another sibling's event, or to ignore missing evidence.
    """
    retained = [item for item in decisions if item['status'] == 'retained']
    for first, middle, last in zip(retained, retained[1:], retained[2:]):
        if any(item['status'] != 'retained' for item in (first, middle, last)):
            continue
        if len(middle['evidence']) != 1 or len(last['evidence']) != 1:
            continue
        leave, end = middle['evidence'][0], last['evidence'][0]
        pair = leave['pair']
        if (pair != end['pair'] or (leave['before'], leave['after']) != ('FIR', 'HIR')
                or (end['before'], end['after']) != ('HIR', 'NIR')):
            continue
        beginnings = [item for item in first['evidence'] if item['pair'] == pair
                      and (item['before'], item['after']) == ('HIR', 'FIR')]
        if len(beginnings) != 1 or len(first['evidence']) < 2:
            continue
        if any(item['pair'] != pair and (item['before'], item['after']) != ('NIR', 'HIR')
               for item in first['evidence']):
            continue
        if (not strict_observations(first, 'before', siblings)
                or not strict_observations(first, 'after', siblings)
                or not strict_observations(last, 'after', siblings)
                or any(value == 'UNKNOWN' for value in middle['observed_after'].values())
                or inheritance_consistent(observations(middle, 'after'), siblings)
                or middle['observed_after'] != last['observed_before']):
            continue
        net = single_event_siblings(observations(first, 'before'), observations(last, 'after'), siblings)
        if len(net) != 1:
            continue
        kit = next(iter(net))
        if any(kit not in item['pair'].split('-') for d in (first, middle, last) for item in d['evidence']):
            continue
        start, stop = beginnings[0]['position_bp'], leave['position_bp']
        reported = []
        for name, _, fir in segment_tables:
            if name != pair or fir.empty:
                continue
            reported.extend(fir.loc[(fir['Start Mb'] == start) & (fir['Finish Mb'] == stop)].to_dict('records'))
        if len(reported) != 1 or not len(map_bp):
            continue
        if first['start_bp'] < map_bp[0] or last['end_bp'] > map_bp[-1] or fir_cutoff <= 0:
            continue
        cm = float(np.interp(stop, map_bp, map_cm)-np.interp(start, map_bp, map_cm))
        if not fir_cutoff < cm <= fir_cutoff*(1+MARGINAL_FIR_CM_FRACTION):
            continue
        invalid_cm = float(np.interp(last['start_bp'], map_bp, map_cm)-np.interp(stop, map_bp, map_cm))
        max_invalid_cm = fir_cutoff*MAX_INVALID_INTERVAL_FIR_CUTOFF_MULTIPLE
        if not 0 < invalid_cm <= max_invalid_cm:
            continue
        review = dict(rule='marginal_FIR_then_invalid_joint_interval', provisional=True,
                      start_bp=first['start_bp'], end_bp=last['end_bp'],
                      fir_pair=pair, fir_start_bp=start, fir_end_bp=stop,
                      fir_cm=cm, fir_cutoff_cm=fir_cutoff,
                      max_fir_cm=fir_cutoff*(1+MARGINAL_FIR_CM_FRACTION),
                      invalid_interval_cm=invalid_cm, max_invalid_interval_cm=max_invalid_cm,
                      unique_net_sibling=kit, retained_position_bp=stop,
                      original_candidate_positions=[d['position_bp'] for d in (first, middle, last)])
        first['position_bp'] = stop
        first['assignment'] = kit
        first['assignment_candidates'] = [kit]
        first['assignment_basis'] = 'joint_flank_model_after_marginal_fir_excursion'
        first['provisional_assignment'] = True
        first['placement'] = 'marginal_fir_endpoint'
        first['observed_after'] = last['observed_after'].copy()
        first['full_model_possible_siblings'] = [kit]
        first['joint_quality_review'] = review.copy()
        first['unresolved'].append('Provisional net event: marginal FIR excursion and impossible intervening joint state collapsed; raw tables unchanged')
        for item in (middle, last):
            item['status'] = 'dismissed_marginal_fir_conflict'
            item['joint_quality_review'] = review.copy()
            item['unresolved'].append('Extra boundary belongs to a marginal FIR excursion with no supported independent joint event')


def review_joint_excursions(decisions, interval_reviews, segment_tables, siblings,
                            tolerance_kb, hir_snp_min, fir_cutoff, map_bp, map_cm):
    dismiss_sparse_nir_excursions(decisions, interval_reviews, siblings,
                                 tolerance_kb, hir_snp_min)
    collapse_marginal_fir_conflicts(decisions, segment_tables, siblings,
                                   fir_cutoff, map_bp, map_cm)
    return sorted(decisions, key=lambda item: item['position_bp'])
