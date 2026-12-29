"""Shared chromosome-wide RP workflow for the application and diagnostic CLI."""
from copy import deepcopy

import numpy as np
import pandas as pd

from vp_fir_quality import annotate_fir_quality
from vp_joint_inference import InferenceCosts, annotate_nir_support, infer_chromosome
from vp_recombination import inheritance_consistent
from vp_rp_uncertainty import center_unsupported_nir_bridges
from vp_rp_priors import TransitionPrior, build_transition_priors


def encode_genotypes(frame, siblings):
    """Encode biallelic raw calls; partial calls and multiallelic loci are missing."""
    alleles = np.stack([frame[[kit+'_a', kit+'_b']].to_numpy() for kit in siblings], axis=1)
    bases = np.full(alleles.shape, 4, dtype=np.int8)
    for i, base in enumerate('ACGT'):
        bases[alleles == base] = i
    counts = np.stack([np.any(bases == value, axis=(1, 2)) for value in range(4)]).sum(axis=0)
    high = np.where(bases == 4, -1, bases).max(axis=(1, 2))
    calls = (bases == high[:, None, None]).sum(axis=2).astype(np.int8)
    calls[np.any(bases == 4, axis=2) | (counts > 2)[:, None]] = 3
    return calls


def chromosome_genotypes(dna_by_kit, siblings, chromosome):
    """Use cached unrepaired kit calls; mask repeated loci, then join by position."""
    frames, duplicates = [], {}
    for kit in siblings:
        dna = dna_by_kit[kit]
        dna = dna.loc[dna.chromosome == chromosome,
                      ['position', 'allele1', 'allele2']].copy()
        repeated = dna.duplicated('position', keep=False)
        duplicates[kit] = int(dna.loc[repeated, 'position'].nunique())
        dna.loc[repeated, ['allele1', 'allele2']] = '?'
        dna = dna.drop_duplicates('position')
        frames.append(dna.rename(columns={'allele1': kit+'_a', 'allele2': kit+'_b'}))
    merged = frames[0]
    for frame in frames[1:]:
        merged = merged.merge(frame, on='position', how='outer', validate='one_to_one')
    merged = merged.fillna('?').sort_values('position')
    return (merged.position.to_numpy(dtype=np.int64), encode_genotypes(merged, siblings)), duplicates


def adjusted_intervals(intervals, decisions):
    """Apply recorded candidate quality reviews without changing the source audit."""
    output, applied, seen = deepcopy(intervals), [], []
    for decision in decisions:
        review = decision.get('joint_quality_review')
        if not review or review in seen:
            continue
        seen.append(review)
        if review['rule'] == 'sparse_two_locus_returning_NIR_excursion':
            for evidence in review['support']:
                for row in output:
                    if evidence['start_bp'] <= row['start_bp'] < evidence['end_bp']:
                        row['pair_states'][evidence['pair']] = 'HIR'
            applied.append(review)
        elif review['rule'] == 'marginal_FIR_then_invalid_joint_interval':
            retained = next((d for d in decisions if d.get('joint_quality_review') == review
                             and d['status'] == 'retained'), None)
            if retained is None:
                raise ValueError('Quality review has no retained net event')
            for row in output:
                if review['start_bp'] <= row['start_bp'] < review['end_bp']:
                    side = 'before' if row['start_bp'] < review['retained_position_bp'] else 'after'
                    row['pair_states'] = dict(retained['observed_'+side])
            applied.append(review)
    return output, applied


def count_conflicts(intervals, siblings):
    values = {'NIR': 0, 'HIR': 1, 'FIR': 2, 'UNKNOWN': None}
    return sum(not inheritance_consistent({tuple(pair.split('-')): values[state]
               for pair, state in row['pair_states'].items()}, siblings) for row in intervals)


def infer_rp_path(original, decisions, siblings, genotypes, map_bp, map_cm,
                  fir_snp_min, fir_cutoff, mismatch_distance_kb, grid='groups', *,
                  chromosome=None, transition_prior=None):
    """Candidate construction precedes this pass; only this pass chooses final RPs."""
    if grid not in ('groups', 'observed'):
        raise ValueError('Expected groups or observed candidate grid')
    intervals, applied = adjusted_intervals(original, decisions)
    intervals, fir_quality = annotate_fir_quality(intervals, siblings, genotypes,
        map_bp, map_cm, fir_snp_min, fir_cutoff)
    intervals, nir_support = annotate_nir_support(intervals, siblings, genotypes,
                                                 mismatch_distance_kb)
    candidates = sorted({d['position_bp'] for d in decisions if d['status'] == 'retained'
                         and original[0]['start_bp'] < d['position_bp'] < original[-1]['end_bp']})
    if grid == 'observed':
        candidates = sorted({r['start_bp'] for r in intervals[1:]})
    transition_prior = transition_prior or TransitionPrior()
    def decode(rows, grid_positions, bridges=()):
        priors = build_transition_priors(chromosome, grid_positions, genotypes,
            (original[0]['start_bp'], original[-1]['end_bp']), transition_prior, bridges)
        return infer_chromosome(rows, siblings, grid_positions, genotypes, InferenceCosts(),
                                transition_priors=priors)
    result = decode(intervals, candidates)
    prepared, centered_candidates, bridges = center_unsupported_nir_bridges(
        intervals, siblings, candidates, nir_support, decoded=result['intervals'])
    if bridges:
        result = decode(prepared, centered_candidates, bridges)
        candidates = centered_candidates
    for review in bridges:
        events = [e for e in result['events'] if e['position_bp'] == review['position_bp']]
        review['decoded_changes'] = [change for e in events for change in e['changes']]
        review['decoded_single_crossover'] = (len(review['decoded_changes']) == 1
            and review['decoded_changes'][0]['sibling'] in review['possible_siblings'])
    result.update(transition_prior_model=transition_prior.metadata(),
        uncertain_transition_reviews=bridges, fir_evidence_reviews=fir_quality,
        candidate_grid='supplied_RP_groups' if grid == 'groups' else 'observed_boundaries_with_centered_uncertainty',
        candidate_positions=candidates, applied_quality_reviews=applied,
        nir_support_intervals=nir_support,
        nir_anchor_policy='Only observed opposite-homozygous clusters support hard NIR anchors; missing accepted HIR remains soft evidence',
        original_observations=original, observed_conflicts=count_conflicts(original, siblings),
        inferred_conflicts=count_conflicts(result['intervals'], siblings))
    if result['inferred_conflicts']:
        raise ValueError('Decoded inheritance path violates the joint model')
    return result


def inferred_rp_labels(result, assign):
    """Retain selected and alternative explanations in workbook label comments."""
    labels, notes = {}, []
    for event in result['events']:
        names = list(dict.fromkeys(change['sibling'] for change in event['changes']))
        if assign:
            labels[event['position_bp']] = '/'.join(names)
        uncertainty = [f"Assignment ambiguous: {event['assignment_ambiguous']}",
                       'Possible siblings: '+', '.join(event['possible_siblings']),
                       'Possible crossover counts: '+str(event['possible_event_counts'])]
        prior = event.get('transition_prior')
        if prior is not None:
            uncertainty.append(f"RP map status: {prior['map_status']}; bracket: {prior['bracket']}; "
                f"parent1 / parent2 cM: {prior['parent1_cm']} / {prior['parent2_cm']}")
        for review in result['uncertain_transition_reviews']:
            if review['position_bp'] == event['position_bp']:
                uncertainty.append(f"Midpoint placement within {review['start_bp']}–{review['end_bp']} bp; exact crossover unresolved")
        notes.append(dict(status='retained', position_bp=event['position_bp'],
            assignment_basis='chromosome_wide_inference', unresolved=uncertainty))
    return labels, notes
