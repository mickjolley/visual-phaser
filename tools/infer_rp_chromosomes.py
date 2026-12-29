"""Run experimental chromosome-wide inference without editing a workbook.

Consumes the observed-interval audit, reloads local sibling genotypes, and writes
a separate inference report. Reference labels are used only after decoding.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vp_rp_pipeline import encode_genotypes, adjusted_intervals, count_conflicts, infer_rp_path
from tools.compare_rp_maps import load_engine
from vp_rp_priors import MODES, transition_prior_from_config




def load_genotype_inputs(config, engine_path):
    engine = load_engine(config, engine_path)
    cfg = engine._cfg
    siblings = list(cfg.SIBLINGS)
    frames, duplicate_loci = [], {}
    for kit in siblings:
        _, dna, error = engine.agnostic_load_individual_dna(kit, cfg.FILES_PATH, cfg.NO_CALL, True)
        if error:
            raise RuntimeError(error)
        dna = dna[['chromosome', 'position', 'allele1', 'allele2']].copy()
        repeated = dna.duplicated(['chromosome', 'position'], keep=False)
        duplicate_loci[kit] = int(dna.loc[repeated, ['chromosome', 'position']].drop_duplicates().shape[0])
        # A repeated probe must not create extra evidence. Mask repeated loci
        # conservatively instead of choosing between potentially different calls.
        dna.loc[repeated, ['allele1', 'allele2']] = '?'
        dna = dna.drop_duplicates(['chromosome', 'position'])
        frames.append(dna.rename(columns={'allele1': kit+'_a', 'allele2': kit+'_b'}))
    merged = frames[0]
    for frame in frames[1:]:
        merged = merged.merge(frame, on=['chromosome', 'position'], how='outer', validate='one_to_one')
    merged = merged.fillna('?').sort_values(['chromosome', 'position'])
    output = {}
    for chrom, frame in merged.groupby('chromosome'):
        if chrom in range(1, 23):
            output[str(chrom)] = (frame.position.to_numpy(dtype=np.int64), encode_genotypes(frame, siblings))
    import pandas as pd
    maps = pd.read_csv(Path(cfg.MAP_PATH)/'min_map.txt', sep='\t')
    return siblings, output, duplicate_loci, float(cfg.MM_DIST), cfg, maps


def load_genotypes(config, engine_path):
    """Compatibility wrapper for diagnostic callers needing only raw genotypes."""
    siblings, output, duplicates, distance, _, _ = load_genotype_inputs(config, engine_path)
    return siblings, output, duplicates, distance






def source_fingerprint(path):
    return dict(path=str(path.resolve()), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def compare_events(expected, actual, chromosome, max_alignment_bp=5_000_000) -> dict[str, Any]:
    """Align ordered events, then enforce localized reference exceptions.

    Physical distance only breaks edit-distance ties and prevents remote events
    being matched. It is not an RP grouping tolerance or genetic error bound.
    Legacy positions are approximate; coordinate shifts are retained separately.
    """
    rows, cols = len(expected), len(actual)
    scores = [[(0, 0)]*(cols+1) for _ in range(rows+1)]
    back = [['']*(cols+1) for _ in range(rows+1)]
    for i in range(1, rows+1):
        scores[i][0], back[i][0] = (i, 0), 'missing'
    for j in range(1, cols+1):
        scores[0][j], back[0][j] = (j, 0), 'extra'
    for i in range(1, rows+1):
        for j in range(1, cols+1):
            options = [((scores[i-1][j][0]+1, scores[i-1][j][1]), 'missing'),
                       ((scores[i][j-1][0]+1, scores[i][j-1][1]), 'extra')]
            a, b = expected[i-1], actual[j-1]
            distance = abs(a['bp']-b['bp'])
            if distance <= max_alignment_bp:
                options.append(((scores[i-1][j-1][0]+int(a['sibling'] != b['sibling']),
                                 scores[i-1][j-1][1]+distance), 'paired'))
            scores[i][j], back[i][j] = min(options, key=lambda item: item[0])
    differences, matched = [], []
    i, j = rows, cols
    regions = {4: (33_000_000, 35_000_000), 8: (141_000_000, 150_000_000),
               19: (53_000_000, 54_000_000)}
    while i or j:
        operation = back[i][j]
        a = expected[i-1] if operation != 'extra' else None
        b = actual[j-1] if operation != 'missing' else None
        if a is not None and b is not None and operation == 'paired' and a['sibling'] == b['sibling']:
            matched.append(dict(expected=a, actual=b, coordinate_delta_bp=b['bp']-a['bp']))
        else:
            region = regions.get(chromosome)
            localized = region is not None and all(region[0] <= item['bp'] <= region[1]
                                                   for item in (a, b) if item is not None)
            differences.append(dict(chromosome=chromosome,
                kind='assignment_change' if operation == 'paired' else operation+'_event',
                expected=a, actual=b, in_documented_exception_region=localized))
        i -= operation != 'extra'
        j -= operation != 'missing'
    differences.reverse()
    matched.reverse()
    allowed = 2 if chromosome in regions else 0
    accepted = len(differences) <= allowed and all(d['in_documented_exception_region'] for d in differences)
    return dict(accepted=accepted, difference_count=len(differences),
                allowed_localized_differences=allowed, differences=differences,
                matched=matched, alignment_limit_bp=max_alignment_bp)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--decisions', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--grid', choices=['groups', 'observed'], default='groups')
    parser.add_argument('--transition-mode', choices=MODES, help='Override config RP_TRANSITION_MODE')
    parser.add_argument('--bherer-map', type=Path, help='Override config archive/directory')
    parser.add_argument('--map-reference-cm', type=float, help='Override reference scale')
    parser.add_argument('--map-strength', type=float, help='Override weighting strength 0–1')
    parser.add_argument('--engine', type=Path, default=ROOT/'Visual_Phaser.V1.3.3.py')
    args = parser.parse_args()
    # Refuse existing directories rather than overwriting an earlier experiment.
    args.output.mkdir(parents=True, exist_ok=False)
    source = json.loads(args.decisions.read_text(encoding='utf-8'))
    siblings, genotypes, duplicates, mismatch_distance_kb, cfg, maps = load_genotype_inputs(
        args.config, args.engine)
    from dataclasses import replace
    prior = transition_prior_from_config(cfg)
    overrides = dict(mode=args.transition_mode, archive_path=str(args.bherer_map) if args.bherer_map else None,
                     reference_cm=args.map_reference_cm, strength=args.map_strength)
    prior = replace(prior, **{key: value for key, value in overrides.items() if value is not None})
    prior.load()
    print('Loaded sibling genotypes; starting chromosome-wide inference with '+prior.mode, flush=True)
    results, summary, corrections = {}, [], []
    for chrom, audit in sorted(source['joint_interval_audits'].items(), key=lambda item: int(item[0])):
        if int(chrom) not in range(1, 23):
            continue
        original = audit['intervals']
        decisions = source['chromosomes'][chrom]
        mapping = maps.loc[maps.Chromosome == int(chrom)].sort_values('Position')
        result = infer_rp_path(original, decisions, siblings, genotypes[chrom],
            mapping.Position.to_numpy(), mapping.cM.to_numpy(), cfg.FIR_SNP_MIN,
            cfg.FIR_CUTOFF, mismatch_distance_kb, args.grid,
            chromosome=int(chrom), transition_prior=prior)
        candidates = result['candidate_positions']
        results[chrom] = result
        row = dict(chromosome=int(chrom), candidate_RPs=len(candidates),
                   inferred_RPs=len(result['events']),
                   inferred_crossovers=sum(len(e['changes']) for e in result['events']),
                   observed_conflicts=result['observed_conflicts'], inferred_conflicts=result['inferred_conflicts'],
                   ambiguous_events=sum(e['assignment_ambiguous'] for e in result['events']))
        summary.append(row)
        corrections.extend(dict(chromosome=int(chrom), **item) for item in result['corrections'])
        print(json.dumps(row), flush=True)
    # Reference access occurs after every inference result is fixed. No target
    # labels, counts or coordinates can influence the recurrence above.
    reference = json.loads(args.reference.read_text(encoding='utf-8')) if args.reference else None
    if reference is not None:
        for row in summary:
            chrom = str(row['chromosome'])
            expected = reference['chromosomes']['Chr'+chrom]['legacy']
            actual = [change['sibling'] for e in results[chrom]['events'] for change in e['changes']]
            row['reference_count'] = len(expected)
            row['ordered_labels_agree'] = actual == [e['sibling'] for e in expected]
            comparison = compare_events(expected,
                [dict(bp=e['position_bp'], sibling=change['sibling'])
                 for e in results[chrom]['events'] for change in e['changes']], int(chrom))
            results[chrom]['reference_comparison'] = comparison
            row['event_differences'] = comparison['difference_count']
            row['acceptance_target_met'] = comparison['accepted']
    metadata: dict[str, Any] = dict(status='experimental_not_accepted',
        sources=[source_fingerprint(args.config), source_fingerprint(args.decisions)],
        siblings=siblings, masked_duplicate_loci=duplicates, summary=summary, chromosomes=results,
        transition_prior_model=prior.metadata())
    if args.reference:
        metadata['sources'].append(source_fingerprint(args.reference))
    (args.output/'inference.json').write_text(json.dumps(metadata, indent=2)+'\n', encoding='utf-8')
    if corrections:
        with (args.output/'evidence-corrections.csv').open('w', newline='', encoding='utf-8') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(corrections[0]))
            writer.writeheader()
            writer.writerows(corrections)
    lines = ['# Experimental chromosome-wide inheritance inference', '',
        'The inferred intervals form a coherent two-parent inheritance path. '
        'That software property does not establish agreement with the curated family history. '
        'The application selector, observed SNP graphics, segment tables and private workbooks were not changed.', '',
        f'Transition objective: {prior.mode}; map scaling is provisional. See BHERER_INFERENCE_README.md.', '',
        f'The search uses the {args.grid} boundary grid and the valid flank pattern covering the most bases per cell, '
        'soft segment disagreement costs and per-kit raw genotype incompatibility costs. '
        'Recorded local quality reviews are applied before the global pass. '
        'Black without a qualifying observed opposite-homozygous cluster remains soft evidence '
        'and cannot impose a hard NIR anchor. This does not automatically promote it to HIR. '
        'FIR provenance distinguishes raw-supported runs from repair-dependent runs. '
        'A sparse repair-dependent island has a density-scaled soft weight only when '
        'complete, consistent returning flanks have positive NIR support; the raw calls '
        'and segment tables remain unchanged. The density cutoff is provisional. '
        'After initial decoding, an unsupported NIR gap between distinct, positively supported '
        'flanks admitting one uniquely assigned sibling crossover can replace its two bounding '
        'RP candidates with one midpoint. Directional segment calls in that gap become UNKNOWN '
        'for a second decode; original SNP genotypes remain in the objective. FIR transitions, '
        'coverage gaps and intervening positive NIR evidence block this association. '
        'Missing calls add no genotype-error cost. Founder phase and the parents remain anonymous. '
        'These are provisional objective weights, not calibrated probabilities. '
        'Exact search covers 2–6 siblings; larger families use an explicitly approximate beam.', '',
        '| Chr | Input RP groups | Inferred crossovers | Observed conflicts | Inferred conflicts | Ambiguous events | Reference count | Ordered labels agree | Event differences | Target met |',
        '|---|---:|---:|---:|---:|---:|---:|---|---:|---|']
    for row in summary:
        lines.append('| '+' | '.join(str(row.get(key, '—')) for key in (
            'chromosome', 'candidate_RPs', 'inferred_crossovers', 'observed_conflicts',
            'inferred_conflicts', 'ambiguous_events', 'reference_count', 'ordered_labels_agree',
            'event_differences', 'acceptance_target_met'))+' |')
    if reference is not None:
        matches = sum(row['ordered_labels_agree'] for row in summary)
        lines += ['', f'**Acceptance: {matches}/{len(summary)} chromosomes match reference counts and ordered labels.** '
            'The curated reference has the previously documented single-event exceptions near chr4 34 Mb, '
            'chr8 141–150 Mb and chr19 53–54 Mb; other differences are not exempt. '
            'The GUI improved workflow uses the same shared pipeline; reference acceptance remains incomplete.']
        total_differences = sum(row['event_differences'] for row in summary)
        failing_chromosomes = [row['chromosome'] for row in summary if not row['acceptance_target_met']]
        lines += ['', f'**Target not met: {total_differences} event differences; '
            f'{len(failing_chromosomes)} chromosomes fail the localized exception policy.**']
        lines += ['', 'The target permits at most two event differences within each documented exception '
            'region, and none elsewhere. The sequence alignment retains approximate coordinate offsets; '
            'its 5 Mb association limit is for comparing legacy worksheet geometry, not a biological tolerance. '
            'Passing event alignment still requires checking the retained coordinate offsets.']
    lines += ['', '`inference.json` preserves original calls, the decoded path, every RP-grid decision '
        '(including eliminated candidates), equally optimal assignment alternatives and applied quality reviews. '
        '`evidence-corrections.csv` records the inferred changes to the adjusted evidence. '
        'The input grid limits which crossovers can be recovered. '
        'An unambiguous minimum-cost path is not proof of a true crossover.', '']
    bridges = [(chrom, review) for chrom, result in results.items()
               for review in result['uncertain_transition_reviews']]
    if bridges:
        lines += ['## Centered uncertain transitions', '',
                  '| Chr | Uncertainty start (bp) | End (bp) | Midpoint (bp) | Sibling | Decoded single crossover |',
                  '|---|---:|---:|---:|---|---|']
        for chrom, review in bridges:
            lines.append('| '+' | '.join(map(str, (chrom, review['start_bp'], review['end_bp'],
                review['position_bp'], ', '.join(review['possible_siblings']),
                review['decoded_single_crossover'])))+' |')
    softened = [(chrom, review) for chrom, result in results.items()
                for review in result['fir_evidence_reviews'] if not review['hard_anchor']]
    if softened:
        lines += ['', '## Sparse repair-dependent FIR evidence', '',
                  '| Chr | Pair | Start bp | End bp | Equal / called SNPs | Relative density |',
                  '|---|---|---:|---:|---|---:|']
        for chrom, review in softened:
            lines.append(f"| {chrom} | {review['pair']} | {review['start_bp']} | {review['end_bp']} | "
                         f"{review['raw_equal_snps']} / {review['called_snps']} | {review['relative_density']:.3f} |")
    (args.output/'REPORT.md').write_text('\n'.join(lines), encoding='utf-8')


if __name__ == '__main__':
    main()
