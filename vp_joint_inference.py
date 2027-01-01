"""Experimental chromosome-wide sibling inheritance inference.

Every decoded interval has two parental inheritance bits per sibling. Observed
IBS-derived segment calls are evidence, not hard biological truth. This module
does not edit SNPs, segment tables, workbooks, or the legacy RP selector.
"""
from dataclasses import dataclass
from itertools import combinations
from typing import Any

import numpy as np

from vp_recombination import inheritance_consistent
from vp_rp_evidence import mismatch_intervals


STATE_VALUES = {'NIR': 0, 'HIR': 1, 'FIR': 2, 'UNKNOWN': -1}


@dataclass(frozen=True)
class InferenceCosts:
    """Provisional objective weights, not fitted genetic probabilities."""

    crossover: float = 1.0
    fir_disagreement: float = 4.0
    other_disagreement: float = 0.5
    nir_disagreement: float = 0.05
    genotype_error: float = 0.4
    distance_bp: float = 750_000.0

    def validate(self):
        values = np.array(list(vars(self).values()), dtype=float)
        if not np.isfinite(values).all() or np.any(values <= 0):
            raise ValueError('Inference costs must be finite and positive')


def inheritance_bits(codes, count):
    """Canonical vectors fix the first child's two inheritance bits to zero."""
    codes = np.asarray(codes, dtype=np.uint64)
    mask = (1 << count)-1
    maternal = ((codes & mask)[:, None] >> np.arange(count, dtype=np.uint64)) & 1
    paternal = ((codes >> count)[:, None] >> np.arange(count, dtype=np.uint64)) & 1
    return maternal.astype(np.int8), paternal.astype(np.int8)


def sharing(codes, count, pairs):
    m, p = inheritance_bits(codes, count)
    return np.array([(m[:, a] == m[:, b]).astype(np.int8)
                     + (p[:, a] == p[:, b]).astype(np.int8) for a, b in pairs]).T


def parent_crossover_distances(left_codes, right_codes, count):
    """Most probable labelled flip patterns after homolog relabeling.

    Under Haldane r <= 1/2, the smaller of a pattern and its full complement
    has the larger probability. A tie is still reported by the decoder.
    """
    lm, lp = inheritance_bits(left_codes, count)
    rm, rp = inheritance_bits(right_codes, count)
    distances = []
    for left, right in ((lm, rm), (lp, rp)):
        distance = np.count_nonzero(left[:, None] != right[None, :], axis=2)
        distances.append(np.minimum(distance, count-distance).astype(float))
    return distances


def crossover_distances(left_codes, right_codes, count):
    """Minimize over each parent's arbitrary homolog orientation."""
    m, p = parent_crossover_distances(left_codes, right_codes, count)
    return m+p


def _exact_codes(count):
    values = np.arange(1 << (count-1), dtype=np.uint64) << 1
    return (values[:, None] | (values[None, :] << count)).ravel()


def _canonical(code, count):
    mask = (1 << count)-1
    m, p = code & mask, code >> count
    if m & 1:
        m ^= mask
    if p & 1:
        p ^= mask
    return m | (p << count)


def _neighbors(codes, count):
    result = set(map(int, codes))
    for code in codes:
        for bit in range(2*count):
            result.add(_canonical(int(code) ^ (1 << bit), count))
    return np.array(sorted(result), dtype=np.uint64)


def _validate_intervals(intervals, siblings):
    if len(siblings) < 2 or len(siblings) > 30 or len(set(siblings)) != len(siblings):
        raise ValueError('Expected 2 to 30 distinct sibling identifiers')
    previous = None
    for row in intervals:
        a, b = row['start_bp'], row['end_bp']
        if not isinstance(a, int) or not isinstance(b, int) or a < 0 or b <= a:
            raise ValueError('Intervals must have positive lengths and integer genomic coordinates')
        if previous is not None and a != previous:
            raise ValueError('Intervals must be ordered and contiguous; encode missing coverage as UNKNOWN')
        previous = b
        for pair, state in row['pair_states'].items():
            names = pair.split('-')
            if len(names) != 2 or names[0] == names[1] or not set(names).issubset(siblings):
                raise ValueError('Pair identifiers must name two distinct input siblings')
            if state not in STATE_VALUES:
                raise ValueError('Expected NIR, HIR, FIR or UNKNOWN evidence')
        for pair, supported in row.get('nir_supported', {}).items():
            if row['pair_states'].get(pair) != 'NIR' or not isinstance(supported, (bool, np.bool_)):
                raise ValueError('NIR support annotations must be Boolean and refer to a NIR observation')


def _genotype_cost(codes, count, calls):
    """Minimum discordant called genotypes over 16 biallelic founder states.

    Count one kit observation once, rather than treating its pair comparisons
    as independent genotyping-error evidence. Missing calls have zero cost.
    """
    result = np.zeros(len(codes))
    if calls is None or not len(calls):
        return result
    patterns, frequencies = np.unique(calls, axis=0, return_counts=True)
    m, p = inheritance_bits(codes, count)
    founders = ((np.arange(16)[:, None] >> np.arange(4)) & 1)
    for start in range(0, len(codes), 32):
        predicted = (founders[:, m[start:start+32]].transpose(1, 0, 2)
                     + founders[:, 2+p[start:start+32]].transpose(1, 0, 2))
        for j in range(0, len(patterns), 32):
            observed = patterns[j:j+32]
            errors = ((observed[:, None, None] != predicted[None])
                      & (observed[:, None, None] != 3)).sum(axis=-1).min(axis=-1)
            result[start:start+32] += frequencies[j:j+32] @ errors
    return result


def _observations(intervals, siblings):
    pairs = list(combinations(range(len(siblings)), 2))
    values = np.full((len(intervals), len(pairs)), -1, dtype=np.int8)
    for i, row in enumerate(intervals):
        for j, (a, b) in enumerate(pairs):
            key = siblings[a]+'-'+siblings[b]
            reverse = siblings[b]+'-'+siblings[a]
            values[i, j] = STATE_VALUES[row['pair_states'].get(key,
                                          row['pair_states'].get(reverse, 'UNKNOWN'))]
    return pairs, values


def annotate_nir_support(intervals, siblings, genotypes, mismatch_distance_kb):
    """Separate a supported IBS0 cluster from absence of an accepted HIR call.

    Black outside a reported HIR segment need not be positive NIR evidence: a
    genuine short HIR may fail the scanner's length/support thresholds. Preserve
    that soft observation, but do not let unsupported black become a hard NIR
    anchor. Split at support limits so nearby clusters cannot lend support to
    an intervening unobserved or mismatch-free interval.
    """
    _validate_intervals(intervals, siblings)
    if not intervals:
        return [], []
    positions, calls = map(np.asarray, genotypes)
    if (positions.ndim != 1 or calls.shape != (len(positions), len(siblings))
            or np.any(np.diff(positions) <= 0) or not np.isin(calls, [0, 1, 2, 3]).all()):
        raise ValueError('NIR support requires sorted unique loci and valid sibling dosages')
    clusters, evidence = {}, []
    for a, b in combinations(range(len(siblings)), 2):
        name = siblings[a]+'-'+siblings[b]
        opposite = ((calls[:, a] == 0) & (calls[:, b] == 2)
                    | (calls[:, a] == 2) & (calls[:, b] == 0))
        spans = mismatch_intervals(positions, np.where(opposite, 'crimson', 'grey'), mismatch_distance_kb)
        clusters[name] = spans
        for start, end in spans:
            evidence.append(dict(pair=name, start_bp=start, end_bp=end,
                opposite_homozygous_snps=int(np.count_nonzero(opposite & (positions >= start) & (positions <= end))),
                source='observed_opposite_homozygous_cluster'))
    limits = np.array(sorted({p for spans in clusters.values() for span in spans for p in span}), dtype=np.int64)
    output = []
    for original in intervals:
        a, b = original['start_bp'], original['end_bp']
        axis = [a, *limits[(limits > a) & (limits < b)].tolist(), b]
        for start, end in zip(axis, axis[1:]):
            row = dict(original, start_bp=start, end_bp=end, nir_supported={})
            for name, state in row['pair_states'].items():
                if state != 'NIR':
                    continue
                spans = clusters.get(name)
                if spans is None:
                    spans = clusters['-'.join(reversed(name.split('-')))]
                row['nir_supported'][name] = any(lo <= start and end <= hi for lo, hi in spans)
            output.append(row)
    return output, evidence


def _anchor_code(values, pairs, count):
    def bits(constraints):
        edges = [[] for _ in range(count)]
        for a, b, parity in constraints:
            edges[a].append((b, parity))
            edges[b].append((a, parity))
        assigned = {}
        for root in range(count):
            if root in assigned:
                continue
            assigned[root] = 0
            pending = [root]
            while pending:
                a = pending.pop()
                for b, parity in edges[a]:
                    if b not in assigned:
                        assigned[b] = assigned[a] ^ parity
                        pending.append(b)
        return sum(value << key for key, value in assigned.items())
    q = bits([(a, b, int(v == 1)) for (a, b), v in zip(pairs, values) if v >= 0])
    m = bits([(a, b, int(v == 0)) for (a, b), v in zip(pairs, values) if v in (0, 2)])
    return _canonical(m | ((m ^ q) << count), count)


def infer_chromosome(intervals, siblings, candidate_positions=None, genotypes=None,
                     costs=None, beam_width=64, anchor_consistent=True,
                     anchor_nir=True, transition_priors=None) -> dict[str, Any]:
    """Decode one coherent path using evidence from the entire chromosome.

    Exact Viterbi search is used for 2--6 siblings. Larger families use a bounded
    beam with single-crossover neighbors and local observation-fit seeds. The
    latter is explicitly approximate. Neither method proves biological accuracy.

    ``candidate_positions`` restricts the RP grid, never the observed evidence;
    omitted positions use every observed interval boundary. A candidate grid
    cannot recover a genuine crossover outside that grid. Genotypes are a
    (sorted positions, dosage matrix) tuple, with 0/1/2 calls and 3 missing.
    Parents are anonymous: parent1/parent2 do not identify mother or father.
    Optional transition_priors map each candidate bp to a record with two
    nonnegative per-parent switch multipliers. The same edge cost is used
    in forward, backward and equal-cost alternative passes. Map-oriented
    axes remain hypotheses, not pedigree assignments.
    """
    siblings = list(siblings)
    _validate_intervals(intervals, siblings)
    costs = costs or InferenceCosts()
    costs.validate()
    if not isinstance(beam_width, int) or beam_width < 2:
        raise ValueError('Beam width must be an integer of at least two')
    if not intervals:
        return dict(status='no_evidence', intervals=[], events=[], corrections=[])
    count = len(siblings)
    pairs, observed = _observations(intervals, siblings)
    # Only positively supported NIR calls may constrain an inheritance anchor.
    # Callers without this annotation supply their NIR states as observations.
    anchor_observed = observed.copy()
    for i, row in enumerate(intervals):
        support = row.get('nir_supported', {})
        for j, (a, b) in enumerate(pairs):
            name, reverse = siblings[a]+'-'+siblings[b], siblings[b]+'-'+siblings[a]
            if observed[i, j] == 0 and not support.get(name, support.get(reverse, True)):
                anchor_observed[i, j] = -1
            quality = row.get('fir_evidence', {}).get(name,
                         row.get('fir_evidence', {}).get(reverse, {}))
            if observed[i, j] == 2 and quality.get('hard_anchor') is False:
                anchor_observed[i, j] = -1
    first, last = intervals[0]['start_bp'], intervals[-1]['end_bp']
    candidates = ([row['start_bp'] for row in intervals[1:]] if candidate_positions is None
                  else list(candidate_positions))
    if any(not isinstance(x, (int, np.integer)) or x <= first or x >= last for x in candidates):
        raise ValueError('Candidate coordinates must be integers strictly inside the evidence domain')
    axis = np.array(sorted({first, *map(int, candidates), last}), dtype=np.int64)
    # A prior is defined per candidate boundary, never per long RP cell.
    # Reject incomplete/invalid custom priors rather than silently mixing modes.
    if transition_priors is not None:
        if set(transition_priors) != set(map(int, axis[1:-1])):
            raise ValueError('Transition priors must match every candidate boundary')
        for prior in transition_priors.values():
            weights = np.asarray(prior['weights'], dtype=float)
            if weights.shape != (2,) or not np.isfinite(weights).all() or np.any(weights < 0):
                raise ValueError('Transition priors require two finite nonnegative weights')
    source_starts = np.array([row['start_bp'] for row in intervals])
    source_ends = np.array([row['end_bp'] for row in intervals])
    positions, calls = np.array([], dtype=np.int64), None
    if genotypes is not None:
        positions, calls = map(np.asarray, genotypes)
        if (positions.ndim != 1 or calls.shape != (len(positions), count)
                or np.any(np.diff(positions) <= 0) or not np.isin(calls, [0, 1, 2, 3]).all()):
            raise ValueError('Genotypes require sorted unique loci and one 0/1/2/3 dosage per sibling')
    # Keep each observation's duration in the objective, even when its source
    # boundaries were associated into one RP group by the upstream selector.
    pieces, anchors = [], []
    valid_sources = np.array([inheritance_consistent(
        {(siblings[a], siblings[b]): int(v) if v >= 0 else None
         for (a, b), v in zip(pairs, row)}, siblings)
        for row in anchor_observed])
    for a, b in zip(axis, axis[1:]):
        duration = np.maximum(0, np.minimum(source_ends, b)-np.maximum(source_starts, a))
        indexes = np.flatnonzero(duration)
        pieces.append((indexes, duration[indexes]/costs.distance_bp))
        supported_flanks = {}
        for j in indexes:
            if valid_sources[j]:
                pattern = tuple(anchor_observed[j])
                supported_flanks[pattern] = supported_flanks.get(pattern, 0)+int(duration[j])
        maximum = max(supported_flanks.values(), default=0)
        tied = [pattern for pattern, length in supported_flanks.items() if length == maximum]
        anchors.append(np.array(tied[0], dtype=np.int8) if anchor_consistent and len(tied) == 1 else None)
        if anchors[-1] is not None and not anchor_nir:
            anchors[-1] = np.where(anchors[-1] == 0, -1, anchors[-1])

    def emission(codes, index):
        predictions = sharing(codes, count, pairs)
        indexes, sizes = pieces[index]
        output = np.zeros(len(codes))
        for source_index, row, size in zip(indexes, observed[indexes], sizes):
            weights = np.where(row == 2, costs.fir_disagreement, costs.other_disagreement)
            # Black also means "no accepted HIR segment", which is weaker
            # evidence than a positive segment call. Actual IBS0 loci still
            # contribute the separate per-kit genotype incompatibility cost.
            weights[row == 0] = costs.nir_disagreement
            weights[row < 0] = 0
            for j, (a, b) in enumerate(pairs):
                name, reverse = siblings[a]+'-'+siblings[b], siblings[b]+'-'+siblings[a]
                quality = intervals[source_index].get('fir_evidence', {})
                quality = quality.get(name, quality.get(reverse, {}))
                if row[j] == 2 and quality.get('hard_anchor') is False:
                    relative = quality['relative_density']
                    if not np.isfinite(relative) or relative < 0:
                        raise ValueError('FIR evidence density must be finite and nonnegative')
                    weights[j] = costs.other_disagreement*min(1.0, relative)
            output += ((predictions != row)*weights).sum(axis=1)*size
        if anchors[index] is not None:
            # Preserve the longest internally valid observed flank in
            # this RP cell. Tied longest flanks remain soft evidence rather
            # than selecting one by pair order or chromosome coordinate.
            row = anchors[index]
            output[~np.all((predictions == row) | (row < 0), axis=1)] = np.inf
        if calls is not None:
            lo, hi = np.searchsorted(positions, axis[index:index+2], side='left')
            output += costs.genotype_error*_genotype_cost(codes, count, calls[lo:hi])
        return output

    exact = count <= 6
    all_codes = _exact_codes(count) if exact else np.array([0], dtype=np.uint64)
    # Reuse the original exact distance matrices; only the per-parent
    # coefficients change from boundary to boundary. This is compatible
    # with the canonical (first child fixed) representation for 2–30 kits.
    exact_distances = (parent_crossover_distances(all_codes, all_codes, count)
                       if exact else None)
    fixed_edges = (costs.crossover*(exact_distances[0]+exact_distances[1])
                   if exact_distances is not None and transition_priors is None else None)

    def edge_costs(index, left_codes, right_codes):
        """Cost of moving into layer index, also used for backward/tie passes."""
        if fixed_edges is not None:
            return fixed_edges
        dm, dp = exact_distances if exact_distances is not None else parent_crossover_distances(left_codes, right_codes, count)
        if transition_priors is None:
            return costs.crossover*(dm+dp)
        wm, wp = transition_priors[int(axis[index])]['weights']
        return costs.crossover*(wm*dm+wp*dp)

    layers, back, emissions, forwards = [], [], [], []
    previous_codes = all_codes
    previous_scores = np.zeros(len(all_codes))
    for i in range(len(axis)-1):
        if exact:
            codes = all_codes
        else:
            # Observation-fit seeds allow a beam to enter a remote inheritance
            # configuration without requiring it to survive many poor cells.
            seed = 0 if anchors[i] is None else _anchor_code(anchors[i], pairs, count)
            if anchors[i] is None:
                for _ in range(2*count):
                    trial = _neighbors([seed], count)
                    scores = emission(trial, i)
                    best = int(trial[int(scores.argmin())])
                    if best == seed:
                        break
                    seed = best
            codes = np.unique(np.r_[_neighbors(previous_codes, count), np.uint64(seed)])
        emit = emission(codes, i)
        choices = (np.zeros((1, len(codes))) if i == 0 else previous_scores[:, None]
                   + edge_costs(i, previous_codes, codes))
        parents = choices.argmin(axis=0)
        scores = choices[parents, np.arange(len(codes))]+emit
        if not np.isfinite(scores).any():
            raise ValueError('No finite path under the selected evidence anchors')
        if not exact and len(codes) > beam_width:
            keep = np.argsort(scores, kind='stable')[:beam_width]
            codes, emit, parents, scores = codes[keep], emit[keep], parents[keep], scores[keep]
        layers.append(codes)
        back.append(parents)
        emissions.append(emit)
        forwards.append(scores)
        previous_codes, previous_scores = codes, scores
    selected = int(previous_scores.argmin())
    path = np.zeros(len(layers), dtype=np.uint64)
    for i in range(len(layers)-1, -1, -1):
        path[i] = layers[i][selected]
        selected = int(back[i][selected])
    best_score = float(previous_scores.min())
    # Backward scores reveal equal-cost alternatives supported by the whole
    # chromosome. A tie is never turned into a confident first-kit vote.
    backwards = [np.zeros(len(layer)) for layer in layers]
    for i in range(len(layers)-2, -1, -1):
        edges = edge_costs(i+1, layers[i], layers[i+1])
        backwards[i] = (edges+emissions[i+1]+backwards[i+1]).min(axis=1)
    decoded = sharing(path, count, pairs)
    inferred_intervals, events, corrections, candidate_reviews = [], [], [], []
    m, p = inheritance_bits(path, count)
    pair_names = [siblings[a]+'-'+siblings[b] for a, b in pairs]
    for i, (a, b) in enumerate(zip(axis, axis[1:])):
        states = {name: ('NIR', 'HIR', 'FIR')[int(value)]
                  for name, value in zip(pair_names, decoded[i])}
        margins = forwards[i]+backwards[i]-best_score
        alternatives = layers[i][np.isclose(margins, 0, atol=1e-8, rtol=0)]
        alternative_sharing = sharing(alternatives, count, pairs)
        inferred_intervals.append(dict(start_bp=int(a), end_bp=int(b), pair_states=states,
            inheritance_code=int(path[i]), state_ambiguous=bool(np.any(alternative_sharing != decoded[i])),
            observed_pairs=int(np.count_nonzero(np.any(observed[pieces[i][0]] >= 0, axis=0)))))
        for j in pieces[i][0]:
            for k, name in enumerate(pair_names):
                if observed[j, k] >= 0 and observed[j, k] != decoded[i, k]:
                    corrections.append(dict(start_bp=int(max(a, source_starts[j])),
                        end_bp=int(min(b, source_ends[j])), pair=name,
                        observed=('NIR', 'HIR', 'FIR')[int(observed[j, k])], inferred=states[name],
                        state_ambiguous=inferred_intervals[-1]['state_ambiguous']))
        if i == 0:
            continue
        changes = []
        complement_tie = False
        for parent, bits in (('parent1', m), ('parent2', p)):
            changed = bits[i] != bits[i-1]
            if changed.sum() > count/2:
                changed = ~changed
            complement_tie |= bool(changed.sum() and changed.sum() == count/2)
            changes.extend(dict(sibling=siblings[int(k)], parent=parent) for k in np.flatnonzero(changed))
        # Compare every globally tied edge to the selected event explanation.
        edge_scores = (forwards[i-1][:, None]
                       + edge_costs(i, layers[i-1], layers[i])
                       + emissions[i]+backwards[i])
        tied_edges = np.argwhere(np.isclose(edge_scores, best_score, atol=1e-8, rtol=0))
        possible_siblings, possible_event_counts = set(), set()
        possible_axes = {}
        for left, right in tied_edges:
            lm, lp = inheritance_bits([layers[i-1][left], layers[i][right]], count)
            count_changes = 0
            for axis_index, bits in enumerate((lm, lp), 1):
                changed = bits[0] != bits[1]
                if changed.sum() > count/2:
                    changed = ~changed
                count_changes += int(changed.sum())
                possible = list(np.flatnonzero(changed))
                if changed.sum() and changed.sum() == count/2:
                    possible.extend(np.flatnonzero(~changed))
                possible_siblings.update(siblings[int(k)] for k in possible)
                if transition_priors is not None:
                    for k in possible:
                        possible_axes.setdefault(siblings[int(k)], set()).add('parent'+str(axis_index))
            possible_event_counts.add(count_changes)
        ambiguous = complement_tie or len(possible_siblings) != len({x['sibling'] for x in changes}) or len(possible_event_counts) != 1
        review: dict[str, Any] = dict(position_bp=int(a), changes=changes,
            possible_siblings=sorted(possible_siblings), possible_event_counts=sorted(possible_event_counts),
            assignment_ambiguous=bool(ambiguous), search_exact=exact)
        if transition_priors is not None:
            review['transition_prior'] = transition_priors[int(a)]
            review['possible_parent_axes'] = {name: sorted(axes) for name, axes in sorted(possible_axes.items())}
            review['transition_cost'] = float(sum(costs.crossover *
                transition_priors[int(a)]['weights'][0 if change['parent'] == 'parent1' else 1]
                for change in changes))
        candidate_reviews.append(review)
        if changes:
            events.append(review)
    return dict(status='experimental', transition_mode='fixed' if transition_priors is None else 'map_weighted',
        search='exact' if exact else 'bounded_beam',
        search_exact=exact, beam_width=None if exact else beam_width,
        objective=best_score, costs=vars(costs), anchor_consistent=anchor_consistent, anchor_nir=anchor_nir,
        siblings=siblings, intervals=inferred_intervals, events=events, corrections=corrections,
        candidate_reviews=candidate_reviews,
        candidate_grid='all_observed_boundaries' if candidate_positions is None else 'supplied_RP_groups',
        source_interval_count=len(intervals), inferred_interval_count=len(inferred_intervals),
        interpretation='Globally consistent inheritance hypothesis; not a validated biological result')
