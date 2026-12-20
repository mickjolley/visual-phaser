"""Associate unsupported NIR excursions with a single uncertain crossover.

This prepares experimental inference evidence and its candidate grid. It never
changes raw SNPs or scanner tables, and never supplies curated target labels.
"""
from copy import deepcopy

from vp_recombination import inheritance_consistent, single_event_siblings


def center_unsupported_nir_bridges(intervals, siblings, candidates, nir_support, decoded=None):
    """Replace two bounding candidates only when supported flanks fit one child.

    A complete observation block with no positive NIR cluster is not
    allowed to manufacture an extra inheritance state. If its distinct, valid
    flanks have positively supported NIR and admit exactly one child's single
    crossover, its two candidate boundaries become one midpoint. Directional
    observations inside the gap become UNKNOWN, rather than fabricated support
    for either flank. The raw genotypes still participate in global decoding.

    FIR transitions, missing coverage, internal RP candidates, positive NIR
    clusters and ambiguous sibling assignments prevent association. There is no chromosome,
    kit-name, reference-coordinate or family-size special case.
    """
    path = intervals if decoded is None else decoded
    grid = set(map(int, candidates))
    pairs = {a+'-'+b for i, a in enumerate(siblings) for b in siblings[i+1:]}
    values = {'NIR': 0, 'HIR': 1, 'FIR': 2, 'UNKNOWN': None}
    blocks = []
    for i, row in enumerate(path):
        if (blocks and path[blocks[-1][-1]]['end_bp'] == row['start_bp']
                and path[blocks[-1][0]]['pair_states'] == row['pair_states']):
            blocks[-1].append(i)
        else:
            blocks.append([i])

    def complete(states):
        return set(states) == pairs and set(states.values()) <= {'NIR', 'HIR', 'FIR'}

    def observed(states):
        return {tuple(pair.split('-')): values[state] for pair, state in states.items()}

    def supported(block):
        states = path[block[0]]['pair_states']
        start, end = path[block[0]]['start_bp'], path[block[-1]]['end_bp']
        return all(any(row['start_bp'] < end and row['end_bp'] > start
                       and row.get('nir_supported', {}).get(pair, False) for row in intervals)
                   for pair, state in states.items() if state == 'NIR')

    reviews, used = [], set()
    for k in range(1, len(blocks)-1):
        left, middle, right = blocks[k-1:k+2]
        before, gap, after = [path[b[0]]['pair_states'] for b in (left, middle, right)]
        start, end = path[middle[0]]['start_bp'], path[middle[-1]]['end_bp']
        raw_gap = [row for row in intervals if row['start_bp'] < end and row['end_bp'] > start]
        if (not all(complete(states) for states in (before, gap, after))
                or not raw_gap or not all(complete(row['pair_states']) for row in raw_gap)
                or 'NIR' not in gap.values() or before == after
                or start not in grid or end not in grid or {start, end} & used
                or any(start < bp < end for bp in grid)
                or not supported(left) or not supported(right)):
            continue
        # A fourth or later sibling may have an unchanged FIR relationship.
        # Preserve it; only a FIR transition prevents association of this gap.
        if any('FIR' in (before[pair], gap[pair], after[pair])
               and not before[pair] == gap[pair] == after[pair] for pair in pairs):
            continue
        if any(state == 'FIR' and not before[pair] == gap[pair] == after[pair] == 'FIR'
               for row in raw_gap for pair, state in row['pair_states'].items()):
            continue
        # Do not conceal a supported NIR, even when the scanner called that
        # comparison HIR. Support is checked across all pairs in the gap.
        if any(item['start_bp'] < end and item['end_bp'] > start for item in nir_support):
            continue
        if any(row.get('nir_supported', {}).get(pair, False)
               for row in raw_gap for pair in pairs):
            continue
        if not all(inheritance_consistent(observed(states), siblings) for states in (before, after)):
            continue
        possible = single_event_siblings(observed(before), observed(after), siblings)
        if len(possible) != 1 or end-start < 2:
            continue
        midpoint = (start+end+1)//2
        grid.difference_update((start, end))
        grid.add(midpoint)
        used.update((start, end))
        reviews.append(dict(rule='unsupported_NIR_single_crossover_bridge',
                            start_bp=start, end_bp=end, position_bp=midpoint,
                            possible_siblings=sorted(possible), before=deepcopy(before),
                            original_gap=deepcopy(gap), after=deepcopy(after),
                            replaced_candidate_positions=[start, end],
                            uncertainty='placement midpoint; crossover may lie anywhere in the gap'))
    output = []
    for original in intervals:
        cuts = sorted({original['start_bp'], original['end_bp']} | {
            bp for review in reviews for bp in (review['start_bp'], review['end_bp'])
            if original['start_bp'] < bp < original['end_bp']})
        for start, end in zip(cuts, cuts[1:]):
            row = deepcopy(original)
            row.update(start_bp=start, end_bp=end)
            for review in reviews:
                if review['start_bp'] <= start and end <= review['end_bp']:
                    row['pair_states'] = {pair: state if state == review['before'][pair]
                                         == review['after'][pair] else 'UNKNOWN'
                                         for pair, state in row['pair_states'].items()}
                    row['nir_supported'] = {}
            output.append(row)
    return output, sorted(grid), reviews
