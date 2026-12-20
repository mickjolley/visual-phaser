"""Genomic RP evidence independent of the size of the displayed image.

Mismatch clusters are candidate non-sharing intervals, not proof of a crossover.
The event selector still checks all sibling comparisons and records uncertainty.
"""
import numpy as np
import pandas as pd


def mismatch_intervals(positions, states, mismatch_distance_kb):
    """Locate runs of at least two nearby observed opposite-homozygous SNPs.

    Use the scanner's existing mismatch distance rather than a new threshold.
    Preserve the observed first/last coordinates; do not widen to pixel edges.
    """
    positions, states = np.asarray(positions), np.asarray(states)
    if not np.isfinite(mismatch_distance_kb) or mismatch_distance_kb < 0:
        raise ValueError('Mismatch distance must be finite and nonnegative')
    points = np.unique(positions[states == 'crimson'])
    if len(points) < 2:
        return []
    groups = np.split(points, np.flatnonzero(np.diff(points) >= mismatch_distance_kb*1000)+1)
    return [(int(group[0]), int(group[-1])) for group in groups if len(group) >= 2]


def reconcile_fir_excursions(plots, maximum_span_bp):
    """Remove a short HIR-only hole contradicted by an independent FIR path.

    Both flanks must be FIR in the affected pair and every intervening genomic
    interval must have a path of positive FIR calls through other siblings.
    No NIR or unknown interval is overwritten. This is a local evidence repair,
    not a distance-only rule for merging crossovers.
    """
    if maximum_span_bp is None:
        return []
    proposals = []
    snapshots = [(name, frame.position.to_numpy(), frame.bar.to_numpy(copy=True))
                 for name, frame in plots]
    for name, points, bars in snapshots:
        changes = np.r_[0, np.flatnonzero(bars[1:] != bars[:-1])+1, len(bars)]
        for index in range(1, len(changes)-2):
            a, b = changes[index:index+2]
            if bars[a] != 'blue' or bars[a-1] != 'orange' or bars[b] != 'orange':
                continue
            start, end = int(points[a]), int(points[b])
            if end-start >= maximum_span_bp:
                continue
            probes = np.unique(np.r_[start, *[p[(p > start) & (p < end)]
                                               for other, p, _ in snapshots if other != name]])
            source, target = name.split('-')
            supported = True
            for point in probes:
                edges = {}
                for other, positions, states in snapshots:
                    if other == name:
                        continue
                    j = np.searchsorted(positions, point, side='right')-1
                    if j < 0 or states[j] != 'orange':
                        continue
                    left, right = other.split('-')
                    edges.setdefault(left, set()).add(right)
                    edges.setdefault(right, set()).add(left)
                reached, pending = {source}, [source]
                while pending:
                    for neighbor in edges.get(pending.pop(), ()):
                        if neighbor not in reached:
                            reached.add(neighbor)
                            pending.append(neighbor)
                if target not in reached:
                    supported = False
                    break
            if supported:
                proposals.append((name, start, end))
    # Evaluate against snapshots; one inferred interval must not justify another.
    for name, start, end in proposals:
        frame = next(frame for pair, frame in plots if pair == name)
        frame.loc[(frame.position >= start) & (frame.position < end), 'bar'] = 'orange'
    return [dict(pair=name, start_bp=start, end_bp=end,
                 evidence_source='independent_FIR_path',
                 inference='short_HIR_excursion_incompatible_with_positive_FIR_path')
            for name, start, end in proposals]


def genomic_pair_evidence(tracks, chromosome_length, mismatch_distance_kb,
                          association_distance_kb=None):
    """Use segment endpoints and mismatch intervals instead of display bins.

    Existing accepted HIR/FIR tables are unchanged. Opposite-homozygous clusters
    additionally interrupt HIR in RP evidence, without silently editing a saved
    segment table. Diagnostics disclose the evidence/table disagreement.
    """
    plots, reviews = [], []
    for name, positions, states, hir, fir, coverage in tracks:
        positions, states = np.asarray(positions), np.asarray(states)
        order = np.argsort(positions, kind='stable')
        positions, states = positions[order], states[order]
        if not len(positions):
            continue
        intervals = mismatch_intervals(positions, states, mismatch_distance_kb)
        endpoints = {int(positions[0]), int(positions[-1])}
        # Include the observed right edge even when the configured chromosome
        # limit clips the input. Otherwise the last valid evidence interval
        # disappears and the joint path cannot explain covered graphic pixels.
        endpoints.add(min(int(chromosome_length), int(positions[-1])))
        for table in (hir, fir):
            if not table.empty:
                endpoints.update(int(point) for point in table[['Start Mb', 'Finish Mb']].to_numpy().flat)
        for start, end in intervals:
            endpoints.update((start, end))
        # Coverage boundaries must be represented even when they do not coincide
        # with a reported segment edge. They do not establish a recombination.
        observed_positions = positions
        observed = states != 'grey'
        if coverage is not None:
            observed_positions, observed = (np.asarray(value) for value in coverage)
        if len(observed_positions) > 1:
            covered = (observed[:-1] & observed[1:] & (np.diff(observed_positions) <= 1_000_000))
            changes = np.flatnonzero(covered[1:] != covered[:-1])+1
            endpoints.update(int(point) for point in observed_positions[changes])
        points = np.array(sorted(point for point in endpoints if 0 < point <= chromosome_length), dtype=np.int64)
        bars = np.full(len(points), 'black', dtype=object)
        for table, color in ((hir, 'blue'), (fir, 'orange')):
            if not table.empty:
                for start, end in table[['Start Mb', 'Finish Mb']].itertuples(index=False, name=None):
                    bars[(points >= start) & (points < end)] = color
        for start, end in intervals:
            index = (points >= start) & (points < end)
            overlapping_hir = bool(np.any(bars[index] == 'blue'))
            overlapping_fir = bool(np.any(bars[index] == 'orange'))
            # Positive FIR calls remain definite anchors. A mismatch cluster
            # must not erase an intervening accepted FIR segment.
            bars[index & (bars != 'orange')] = 'black'
            reviews.append(dict(pair=name, start_bp=start, end_bp=end,
                                opposite_homozygous_snps=int(np.sum((states == 'crimson') & (positions >= start) & (positions <= end))),
                                concordant_snps=int(np.sum(np.isin(states, ['yellow', 'limegreen']) & (positions >= start) & (positions <= end))),
                                overlaps_reported_hir=overlapping_hir,
                                overlaps_reported_fir=overlapping_fir,
                                evidence_source='observed_mismatch_cluster',
                                inference='candidate_NIR_interval; crossover_requires_joint_sibling_evidence'))
        if len(observed_positions) > 1:
            index = np.clip(np.searchsorted(observed_positions, points, side='right')-1, 0, len(observed_positions)-2)
            valid = ((points >= observed_positions[0]) & (points < observed_positions[-1])
                     & observed[index] & observed[index+1]
                     & (observed_positions[index+1]-observed_positions[index] <= 1_000_000))
            bars[~valid] = 'grey'
        else:
            bars[:] = 'grey'
        plots.append((name, pd.DataFrame({'position': points, 'bar': bars})))
    reviews.extend(reconcile_fir_excursions(plots,
        None if association_distance_kb is None else association_distance_kb*1000))
    return plots, reviews
