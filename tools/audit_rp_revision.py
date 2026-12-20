"""Evaluate an engine revision against a local curated-workbook extraction.

No workbook is created or modified. Raw DNA stays local; output is written only
to --output. The reference extraction is produced by the curated comparison.
"""
import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import sys

import pandas as pd

from compare_rp_maps import load_engine, LENGTHS

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--engine', type=Path, default=ROOT/'Visual_Phaser.V1.3.3.py')
    parser.add_argument('--chromosomes', type=int, nargs='+', default=list(range(1, 23)))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    reference = json.loads(args.reference.read_text(encoding='utf-8'))
    engine = load_engine(args.config, args.engine)
    cfg = engine._cfg
    params = dict(vars(cfg))
    params.update(WORKING_DIRECTORY=str(args.output), RP_SET_RULES='improved',
                  COUSINS=[], SAVED_LAYOUTS={})
    for kit in cfg.SIBLINGS:
        _, dna, error = engine.agnostic_load_individual_dna(kit, cfg.FILES_PATH, cfg.NO_CALL, True)
        if error:
            raise RuntimeError(error)
        engine.worker_dna_cache[kit] = dna
    maps = pd.read_csv(Path(cfg.MAP_PATH)/'min_map.txt', sep='\t')
    chr1 = maps.loc[maps.Chromosome == 1, 'cM']
    params['REFERENCE_CM'] = float(chr1.max()-chr1.min())
    setattr(engine, 'chromosome_image', lambda *args, **kwargs: None)
    setattr(engine, 'scale_image', lambda *args, **kwargs: None)
    results, summary = {}, []
    for chrom in args.chromosomes:
        mapping = maps.loc[maps.Chromosome == chrom].sort_values('Position')
        result = engine.thread_chromosome(chrom, list(combinations(cfg.SIBLINGS, 2)),
            cfg.SIBLINGS, cfg.FILES_PATH, mapping.Position.to_numpy(), mapping.cM.to_numpy(),
            LENGTHS[chrom-1], cfg.SIBLINGS, params)
        if result is None:
            raise RuntimeError(f'No result for chromosome {chrom}')
        current = [dict(bp=point, sibling=result['rp_labels'].get(point)) for point in result['layout']['rps']]
        expected = reference['chromosomes'][f'Chr{chrom}']['legacy']
        # Ordinal equality is an intentionally strict first acceptance check.
        # It does not certify coordinate alignment when counts differ.
        same = ([event['sibling'] for event in expected] == [event['sibling'] for event in current])
        decisions = result['rp_decisions']
        counts = Counter(item['assignment_basis'] for item in decisions if item['status'] == 'retained')
        row = dict(chromosome=chrom, reference_count=len(expected), revision_count=len(current),
                   count_delta=len(current)-len(expected), same_ordered_assignments=same,
                   known_reference_exception=chrom in (4, 8, 19),
                   retained_uncertain=sum(bool(item['unresolved']) for item in decisions if item['status'] == 'retained'),
                   inconsistent_observed_intervals=(result.get('joint_interval_audit') or {}).get('inconsistent_intervals'),
                   assignment_bases=dict(counts))
        summary.append(row)
        results[str(chrom)] = dict(current=current, decisions=decisions,
                                   mismatch_intervals=result.get('mismatch_interval_reviews', []),
                                   joint_interval_audit=result.get('joint_interval_audit'))
        (args.output/'results.json').write_text(json.dumps(dict(engine=str(args.engine),
            summary=summary, chromosomes=results, reference_sources=reference['sources']), indent=2), encoding='utf-8')
        print(json.dumps(row), flush=True)
    lines = ['# RP revision acceptance audit', '',
             'This is an experimental revision. A new version number does not establish acceptance against the curated reference.', '',
             '| Chr | Reference count | Revision count | Delta | Ordered labels agree | Known reference exception |',
             '|---|---:|---:|---:|---|---|']
    for row in summary:
        lines.append('| ' + ' | '.join(str(row[key]) for key in ('chromosome', 'reference_count',
            'revision_count', 'count_delta', 'same_ordered_assignments', 'known_reference_exception')) + ' |')
    lines += ['', 'The three reference exceptions apply to specific events near chr4 34 Mb, chr8 141–150 Mb, and chr19 53–54 Mb. Their presence does not exempt the rest of those chromosomes. Count/label agreement is only an initial check; unchanged counts can conceal moved, missing or extra events.', '',
              'No source workbook, private configuration or raw DNA file was written. `results.json` contains per-event decisions, mismatch evidence and reference source fingerprints. No comparison outcome is used by the selector to choose events.', '']
    (args.output/'REPORT.md').write_text('\n'.join(lines), encoding='utf-8')


if __name__ == '__main__':
    main()
