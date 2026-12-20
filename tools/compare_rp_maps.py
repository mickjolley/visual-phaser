"""Compare current RP grouping with exploratory Bhérer genetic-distance gates.

Writes diagnostics only. Source DNA, configs and workbooks are never modified.
Run from the repository root with --config and --output (a new directory).
"""
import argparse
import csv
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tarfile
from collections import Counter
from itertools import combinations

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
LENGTHS = [249250621, 243199373, 198022430, 191154276, 180915260,
           171115067, 159138663, 146364022, 141213431, 135534747,
           135006516, 133851895, 115169878, 107349540, 102531392,
           90354753, 81195210, 78077248, 59128983, 63025520,
           48129895, 51304566]


def mapped_distance(a, b, positions, cms):
    """Return cM separation only when both endpoints are in map range."""
    if min(a, b) < positions[0] or max(a, b) > positions[-1]:
        return None
    return abs(float(np.interp(b, positions, cms) - np.interp(a, positions, cms)))


def select(candidates, length, tolerance, siblings, assign, distance, limit=None):
    """Current selection rules with optional map gates on proximity and votes.

    Fixed-mode equality is checked against the engine on every chromosome.
    Origin suppression stays physical. Unmapped proximity tests fall back to
    the physical rule; these are counted and disclosed in the output.
    """
    fallback_pairs = set()

    def near(a, b):
        if abs(a-b) >= max(1, tolerance):
            return False
        if limit is None or a == b:
            return True
        separation = distance(a, b)
        if separation is None:
            fallback_pairs.add(tuple(sorted((a, b))))
            return True
        return separation <= limit

    definite = sorted({bp for bp, _, kind in candidates if kind == 'fir'})
    fir_groups = []
    for bp in definite:
        pairs = {name for point, name, kind in candidates if point == bp and kind == 'fir'}
        common = set.intersection(*(set(name.split('-')) for name in pairs))
        group = next((item for item in reversed(fir_groups)
                      if near(bp, item[0]) and not (pairs & item[1])
                      and common & item[2]), None)
        if group is None:
            fir_groups.append((bp, pairs, common))
        else:
            group[1].update(pairs)
            group[2].intersection_update(common)
    anchors = {bp: bp for bp, _, _ in fir_groups}
    approximate = sorted({bp for bp, _, kind in candidates if kind != 'fir'
                          and bp >= tolerance
                          and not any(near(bp, fixed) for fixed in definite)})
    group = []
    for bp in approximate:
        if group and not near(bp, group[0]):
            anchors[(group[0]+group[-1]+1)//2] = group[0]
            group = []
        group.append(bp)
    if group:
        anchors[(group[0]+group[-1]+1)//2] = group[0]
    vote_anchors = {}
    previous = 0
    for bp in sorted({bp for bp, _, _ in candidates}):
        if bp-previous >= tolerance or (previous and not near(bp, previous)):
            previous = bp
        vote_anchors[bp] = previous or bp
    labels = {}
    for bp, anchor in sorted(anchors.items()):
        anchor = vote_anchors[anchor]
        votes = [kit for other, name, _ in candidates if near(other, anchor)
                 for kit in name.split('-')]
        if votes and assign and len(siblings) > 2:
            labels[bp] = Counter(votes).most_common(1)[0][0]
    return [(bp, labels.get(bp, 'unassigned')) for bp in sorted(anchors)], fallback_pairs


def load_engine(config, engine_path=None):
    sys.path.insert(0, str(ROOT))
    os.environ['VP_CONFIG_PATH'] = str(config.resolve())
    spec = importlib.util.spec_from_file_location('rp_comparison_engine',
        engine_path or ROOT / 'Visual_Phaser.V1.3.2.py')
    if spec is None or spec.loader is None:
        raise RuntimeError('Cannot load engine')
    engine = importlib.util.module_from_spec(spec)
    old_argv = sys.argv
    try:
        sys.argv = [old_argv[0]]
        spec.loader.exec_module(engine)
    finally:
        sys.argv = old_argv
    return engine


def write_csv(path, rows):
    if not rows:
        path.write_text('', encoding='utf-8')
        return
    with path.open('w', newline='', encoding='utf-8-sig') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--limits', type=float, nargs='+', default=[0.25, 0.5, 0.75, 1.0])
    args = parser.parse_args()
    if any(not np.isfinite(limit) or limit <= 0 for limit in args.limits):
        parser.error('Limits must be finite positive cM values')
    args.output.mkdir(parents=True, exist_ok=False)
    engine = load_engine(args.config)
    config = engine._cfg
    siblings = list(config.SIBLINGS)
    params = {name: getattr(config, name) for name in (
        'HIR_CUTOFF', 'FIR_CUTOFF', 'X_HIR_CUTOFF', 'X_FIR_CUTOFF',
        'HIR_SNP_MIN', 'FIR_SNP_MIN', 'MM_DIST', 'NO_CALL', 'REPAIR_FILES',
        'MERGE_FILES', 'RESOLUTION', 'CHROM_TRUE_SIZE', 'LINEAR_CHROMOSOME',
        'ARP_TOLERANCE', 'AUTO_RP_ASSIGN')}
    params.update(UNKNOWN_SNPS=getattr(config, 'UNKNOWN_SNPS', 'legacy'),
                  AUTO_REC_PNTS=True, COUSINS=[], SAVED_LAYOUTS={}, SCALE_ON=False,
                  WORKING_DIRECTORY=str(args.output), REFERENCE_CM=1)
    for sibling in siblings:
        _, dna, error = engine.agnostic_load_individual_dna(
            sibling, config.FILES_PATH, config.NO_CALL, return_error=True)
        if error or dna is None:
            raise RuntimeError(f'{sibling}: {error}')
        engine.worker_dna_cache[sibling] = dna
    problems = engine.check_coordinate_consistency(engine.worker_dna_cache)
    if problems:
        raise ValueError(problems)
    existing_map = pd.read_csv(Path(config.MAP_PATH) / 'min_map.txt', sep='\t')
    archive_path = ROOT / 'minmap/bherer2017/Refined_genetic_map_b37.tar.gz'
    captured = {}

    class Captured(Exception):
        pass

    def capture(indices, names, positions, length, tolerance, assign, kits, kinds):
        captured['args'] = (indices, names, positions.copy(), length, tolerance, assign, kits, kinds)
        raise Captured()  # Stop before image/layout/workbook generation.

    original_select = engine.select_rp_boundaries
    setattr(engine, 'select_rp_boundaries', capture)
    all_rows, changes, pair_rows, chromosome_summary = [], [], [], []
    evidence = {}
    chromosomes = [int(c) for c in config.CHROMOSOMES] if config.CHROMOSOMES else list(range(1, 23))
    chromosomes = [c for c in chromosomes if 1 <= c <= 22]
    with tarfile.open(archive_path, 'r:gz') as archive:
        for chrom in chromosomes:
            captured.clear()
            cm_map = existing_map.loc[existing_map['Chromosome'] == chrom].sort_values('Position')
            try:
                engine.thread_chromosome(chrom, list(combinations(siblings, 2)), siblings,
                    config.FILES_PATH, cm_map['Position'].to_numpy(), cm_map['cM'].to_numpy(),
                    LENGTHS[chrom-1], siblings, params)
            except Captured:
                pass
            if 'args' not in captured:
                raise RuntimeError(f'No RP candidates captured on chromosome {chrom}')
            indices, names, positions, length, tolerance_kb, assign, kits, kinds = captured['args']
            candidates = [(int(positions[index]), name, kind)
                          for index, name, kind in zip(indices, names, kinds)
                          if 0 <= index < len(positions) and 0 < positions[index] < length]
            evidence[str(chrom)] = candidates
            stream = archive.extractfile(f'Refined_genetic_map_b37/sexavg_chr{chrom}.txt')
            if stream is None:
                raise ValueError(f'Missing map for chromosome {chrom}')
            with stream:
                local_map = pd.read_csv(stream, sep='\t')
            map_bp, map_cm = local_map['pos'].to_numpy(), local_map['cM'].to_numpy()
            distance = lambda a, b: mapped_distance(a, b, map_bp, map_cm)
            physical = max(0, tolerance_kb * 1000)
            fixed, _ = select(candidates, length, physical, kits, assign, distance)
            expected_bp, expected_labels = original_select(*captured['args'])
            assert fixed == [(bp, expected_labels.get(bp, 'unassigned')) for bp in expected_bp], chrom
            scenarios = {limit: select(candidates, length, physical, kits, assign, distance, limit)
                         for limit in args.limits}
            # Connected physical neighborhoods include every potentially interacting
            # candidate. A neighborhood may contain several actual selected RP groups.
            neighborhoods = []
            for bp in sorted({bp for bp, _, _ in candidates}):
                if not neighborhoods or bp-neighborhoods[-1][-1] >= max(1, physical):
                    neighborhoods.append([])
                neighborhoods[-1].append(bp)
            for group_id, points in enumerate(neighborhoods, 1):
                lo, hi = points[0], points[-1]
                points_set = set(points)
                members = [(bp, pair, kind) for bp, pair, kind in candidates if bp in points_set]
                fixed_here = [(bp, label) for bp, label in fixed if lo <= bp <= hi]
                for limit, (mapped, fallbacks) in scenarios.items():
                    mapped_here = [(bp, label) for bp, label in mapped if lo <= bp <= hi]
                    delta = distance(lo, hi)
                    row = dict(chromosome=chrom, candidate_neighborhood=group_id,
                        start_bp=lo, end_bp=hi, physical_span_kb=(hi-lo)/1000,
                        mapped_span_cm='' if delta is None else round(delta, 9),
                        limit_cm=limit, map_coverage='in_range' if delta is not None else 'physical_fallback',
                        fixed_rps='; '.join(f'{bp}:{label}' for bp, label in fixed_here),
                        mapped_rps='; '.join(f'{bp}:{label}' for bp, label in mapped_here),
                        decision='CHANGED' if fixed_here != mapped_here else 'unchanged',
                        candidates='; '.join(f'{bp}:{pair}:{kind}' for bp, pair, kind in members),
                        fallback_proximity_checks=sum(lo <= a <= hi or lo <= b <= hi for a, b in fallbacks))
                    all_rows.append(row)
                    if row['decision'] == 'CHANGED':
                        changes.append(row)
                # Exact endpoint-pair distances, rather than only neighborhood spans.
                for a, b in combinations(points, 2):
                    if b-a >= max(1, physical):
                        continue
                    delta = distance(a, b)
                    row = dict(chromosome=chrom, candidate_neighborhood=group_id,
                        endpoint_a_bp=a, endpoint_b_bp=b, physical_separation_kb=(b-a)/1000,
                        mapped_separation_cm='' if delta is None else round(delta, 9),
                        endpoint_a_evidence='; '.join(f'{pair}:{kind}' for bp, pair, kind in members if bp == a),
                        endpoint_b_evidence='; '.join(f'{pair}:{kind}' for bp, pair, kind in members if bp == b),
                        fixed_proximity='pass')
                    for limit in args.limits:
                        row[f'map_proximity_{limit:g}_cm'] = ('physical_fallback' if delta is None else
                                                             'pass' if delta <= limit else 'reject')
                    pair_rows.append(row)
            for limit, (mapped, fallbacks) in scenarios.items():
                chromosome_summary.append(dict(chromosome=chrom, limit_cm=limit,
                    fixed_rp_count=len(fixed), mapped_rp_count=len(mapped),
                    added_positions=len(set(bp for bp, _ in mapped)-set(bp for bp, _ in fixed)),
                    removed_positions=len(set(bp for bp, _ in fixed)-set(bp for bp, _ in mapped)),
                    reassigned_positions=sum(dict(fixed)[bp] != label for bp, label in mapped if bp in dict(fixed)),
                    fallback_proximity_checks=len(fallbacks)))
            print(f'Chr{chrom}: {len(candidates)} candidates; {len(fixed)} fixed RPs', flush=True)
    write_csv(args.output / 'all_groups.csv', all_rows)
    write_csv(args.output / 'changed_groups.csv', changes)
    write_csv(args.output / 'endpoint_pairs.csv', pair_rows)
    write_csv(args.output / 'chromosome_summary.csv', chromosome_summary)
    (args.output / 'candidates.json').write_text(json.dumps(evidence, indent=2)+'\n', encoding='utf-8')
    metadata = dict(config=str(args.config.resolve()), parameters=params, siblings=siblings,
                    limits_cm=args.limits, map_sha256=hashlib.sha256(archive_path.read_bytes()).hexdigest(),
                    engine_sha256=hashlib.sha256((ROOT / 'Visual_Phaser.V1.3.2.py').read_bytes()).hexdigest(),
                    config_sha256=hashlib.sha256(args.config.read_bytes()).hexdigest())
    metadata['input_files'] = [dict(path=str(path.resolve()), bytes=path.stat().st_size,
                                   sha256=hashlib.sha256(path.read_bytes()).hexdigest())
                               for path in sorted(Path(config.FILES_PATH).iterdir())
                               if path.is_file() and any(f'{kit}_raw_dna' in path.name for kit in siblings)]
    (args.output / 'run.json').write_text(json.dumps(metadata, indent=2)+'\n', encoding='utf-8')
    lines = ['# Fixed versus local-map RP comparison', '',
        f'Siblings: {", ".join(siblings)}. Physical tolerance: {config.ARP_TOLERANCE} kb.', '',
        'Exploratory sex-averaged Bhérer 2017 GRCh37 gates; no threshold is recommended by this report.',
        'Sibling-only analysis rerun from raw inputs with saved config parameters; workbook content is not used.',
        'Autosomes only. Missing map coverage falls back to the fixed physical rule.', '',
        'The genetic gate is applied to grouping proximity, FIR absorption and assignment voting windows.',
        'Physical origin suppression and existing FIR/NIR-HIR placement rules are retained.',
        'Assignments use the current vote heuristic; they are not genetically validated by this comparison.', '',
        'These are sensitivity scenarios, not evidence that additional RPs or changed assignments are correct.',
        'A recombination map describes crossover frequency, not endpoint localization error.',
        'Rejecting a merge on genetic distance alone can split two uncertain observations of one real event.', '',
        'A candidate neighborhood joins adjacent candidate coordinates less than the physical tolerance apart.',
        'It can contain several actual RP groups, and its total span can exceed the tolerance.',
        'The full before/after RP positions and assignments are shown for every changed neighborhood.',
        'Individual proximity decisions are in endpoint_pairs.csv; passing proximity alone does not guarantee grouping.', '',
        '| cM limit | Fixed RPs | Map RPs | Added positions | Removed positions | Reassigned retained positions | Changed neighborhoods |',
        '| ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for limit in args.limits:
        rows = [r for r in chromosome_summary if r['limit_cm'] == limit]
        totals = [sum(r[key] for r in rows) for key in ('fixed_rp_count', 'mapped_rp_count', 'added_positions', 'removed_positions', 'reassigned_positions')]
        lines.append('| '+ ' | '.join(map(str, [limit, *totals, sum(r['limit_cm'] == limit for r in changes)]))+' |')
    lines.extend(['', '## Each changed candidate neighborhood', '',
        'Coordinates below are base pairs; span is kb. Blank cM indicates out-of-map coverage.', '',
        '| Chr | Group | Limit cM | Range bp | Span kb | Span cM | Fixed positions:assignment | Map positions:assignment |',
        '| ---: | ---: | ---: | --- | ---: | ---: | --- | --- |'])
    for r in changes:
        lines.append(f"| {r['chromosome']} | {r['candidate_neighborhood']} | {r['limit_cm']} | {r['start_bp']}–{r['end_bp']} | {r['physical_span_kb']:.3f} | {r['mapped_span_cm']} | {r['fixed_rps'] or '(none)'} | {r['mapped_rps'] or '(none)'} |")
    lines.extend(['', '## Files', '',
        '- `changed_groups.csv`: every changed neighborhood, candidate evidence and fallback counts.',
        '- `all_groups.csv`: includes unchanged neighborhoods.',
        '- `endpoint_pairs.csv`: exact physical/cM separations and proximity decisions for candidate pairs inside the physical ceiling.',
        '- `chromosome_summary.csv`: counts by chromosome and threshold.',
        '- `candidates.json`: captured candidate coordinates, pair names and transition types.',
        '- `run.json`: parameters and config/engine/map hashes.', '',
        'These files contain private sibling-derived positions and labels. They belong in ignored local output.',
        'No workbook, config, graphics, or application RP implementation was modified.', ''])
    (args.output / 'REPORT.md').write_text('\n'.join(lines), encoding='utf-8')
    print(f'Report: {args.output / "REPORT.md"}', flush=True)


if __name__ == '__main__':
    main()
