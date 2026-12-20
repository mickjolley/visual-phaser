"""Provenance and spacing checks for experimental FIR inheritance evidence.

Raw calls and scanner tables are never edited. The relative-density threshold
is a provisional quality heuristic, not a genetic crossover probability.
"""
from copy import deepcopy
from itertools import combinations

import numpy as np

from vp_recombination import inheritance_consistent


MIN_REPAIRED_FIR_RELATIVE_DENSITY = 0.5


def annotate_fir_quality(intervals, siblings, genotypes, map_bp, map_cm,
                         fir_snp_min, fir_cutoff):
    """Keep direct FIR strong; review sparse repair-dependent returning islands.

    Repair-dependent means no contiguous unrepaired run independently passes
    BOTH of the configured FIR reporting thresholds. A sparse such island may
    be soft evidence only when complete, equal, valid joint flanks disagree with
    it and every NIR flank has positive raw opposite-homozygous support. Global
    inference still considers the original genotypes and may retain the island.
    """
    output = deepcopy(intervals)
    positions, calls = map(np.asarray, genotypes)
    pairs = [(a, b, siblings[a]+'-'+siblings[b])
             for a, b in combinations(range(len(siblings)), 2)]
    expected = {name for _, _, name in pairs}
    values = {'NIR': 0, 'HIR': 1, 'FIR': 2}
    reports = []

    def complete_valid(states):
        return (set(states) == expected and set(states.values()) <= set(values)
                and inheritance_consistent({tuple(k.split('-')): values[v]
                                            for k, v in states.items()}, siblings))

    for a, b, name in pairs:
        called = (calls[:, a] != 3) & (calls[:, b] != 3)
        pair_positions = positions[called]
        pair_equal = calls[called, a] == calls[called, b]
        i = 0
        while i < len(intervals):
            if intervals[i]['pair_states'].get(name) != 'FIR':
                i += 1
                continue
            first = i
            while (i+1 < len(intervals) and intervals[i]['end_bp'] == intervals[i+1]['start_bp']
                   and intervals[i+1]['pair_states'].get(name) == 'FIR'):
                i += 1
            last = i
            start, end = intervals[first]['start_bp'], intervals[last]['end_bp']
            i += 1
            mask = (pair_positions >= start) & (pair_positions <= end)
            points, equal = pair_positions[mask], pair_equal[mask]
            # Missing pair calls break direct support; they cannot create a
            # contiguous raw FIR by disappearing from this provenance check.
            domain = (positions >= start) & (positions <= end)
            raw_equal = called[domain] & (calls[domain, a] == calls[domain, b])
            raw_positions = positions[domain]
            changes = np.diff(np.r_[False, raw_equal, False].astype(np.int8))
            runs = [(int(lo), int(hi)) for lo, hi in zip(np.flatnonzero(changes == 1),
                                                        np.flatnonzero(changes == -1))]
            raw_supported = any(hi-lo > fir_snp_min and len(map_bp) >= 2
                and float(np.interp(raw_positions[hi-1], map_bp, map_cm)
                          - np.interp(raw_positions[lo], map_bp, map_cm)) > fir_cutoff
                for lo, hi in runs)
            width = end-start
            left = (pair_positions >= max(0, start-width)) & (pair_positions < start)
            right = (pair_positions > end) & (pair_positions <= end+width)
            flank_span = min(width, start)+width
            flank_density = int(left.sum()+right.sum())/flank_span
            density = len(points)/width
            relative = density/flank_density if flank_density else None
            before = intervals[first-1]['pair_states'] if first else {}
            after = intervals[last+1]['pair_states'] if last+1 < len(intervals) else {}
            same_flanks = (before == after and complete_valid(before)
                           and before.get(name) != 'FIR')
            covered_island = all(set(intervals[k]['pair_states']) == expected
                and 'UNKNOWN' not in intervals[k]['pair_states'].values()
                for k in range(first, last+1))
            nir_flanks_supported = same_flanks
            if same_flanks:
                for x, y, pair in pairs:
                    if before[pair] != 'NIR':
                        continue
                    opposite = ((calls[:, x] == 0) & (calls[:, y] == 2)
                                | (calls[:, x] == 2) & (calls[:, y] == 0))
                    nir_flanks_supported &= all(np.count_nonzero(opposite & side) >= 2 for side in (
                        (positions >= max(0, start-width)) & (positions < start),
                        (positions > end) & (positions <= end+width)))
            relaxed = bool(not raw_supported and len(points) and np.any(~equal)
                           and relative is not None and relative < MIN_REPAIRED_FIR_RELATIVE_DENSITY
                           and same_flanks and covered_island and nir_flanks_supported)
            report = dict(pair=name, start_bp=start, end_bp=end,
                called_snps=int(len(points)), raw_equal_snps=int(equal.sum()),
                raw_nonidentical_snps=int((~equal).sum()),
                longest_unrepaired_equal_run=max((hi-lo for lo, hi in runs), default=0),
                raw_fir_supported=bool(raw_supported), repair_dependent=bool(not raw_supported and np.any(~equal)),
                max_called_gap_bp=int(np.diff(points).max()) if len(points)>1 else None,
                markers_per_mb=density*1e6, flank_markers_per_mb=flank_density*1e6,
                relative_density=relative,
                relative_density_threshold=MIN_REPAIRED_FIR_RELATIVE_DENSITY,
                consistent_returning_flanks=bool(same_flanks),
                positive_nir_flanks=bool(nir_flanks_supported),
                hard_anchor=not relaxed,
                decision='soft_repair_dependent_sparse_FIR' if relaxed else 'retain_FIR_evidence',
                score_policy='HIR disagreement weight times capped relative density' if relaxed else 'normal FIR weight')
            reports.append(report)
            for k in range(first, last+1):
                output[k].setdefault('fir_evidence', {})[name] = report
    return output, reports


def add_fir_provenance_comments(ws, inference):
    """Keep scanner values, explaining their different inference evidence roles."""
    from openpyxl.comments import Comment
    reviews = {(r['pair'],r['start_bp'],r['end_bp']):r
               for r in inference.get('fir_evidence_reviews',[])}
    pair = None
    for row in range(1,ws.max_row+1):
        title = ws.cell(row,2).value
        if isinstance(title,str) and title.endswith(' FIR Table'):
            pair = title[:-len(' FIR Table')]
        elif isinstance(title,str) and '-' in title:
            pair = None
        review = reviews.get((pair,ws.cell(row,3).value,ws.cell(row,4).value))
        if review is None:
            continue
        text = ('FIR evidence provenance: '+('raw-supported' if review['raw_fir_supported']
                else 'repair-dependent' if review['repair_dependent'] else 'raw support not established')
                +f". Raw equal / called SNPs: {review['raw_equal_snps']} / {review['called_snps']}. "
                +f"Longest unrepaired equal run: {review['longest_unrepaired_equal_run']}. "
                +f"Relative marker density: {review['relative_density']}. "
                +f"Maximum called-marker gap: {review['max_called_gap_bp']} bp. "
                +'Inference decision: '+review['decision']
                +'. Scanner table values are retained for audit; the lower band shows selected inference.')
        ws.cell(row,3).comment = Comment(text,'Visual Phaser')
