"""Optional Bhérer map-derived crossover costs for the joint RP decoder.

This module changes only the transition prior. The scanner and the
chromosome-wide evidence/anchor policy are deliberately unchanged.
"""
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional
import tarfile

import numpy as np

from vp_recombination import DEFAULT_ARCHIVE, load_map_series


MODES = ('fixed', 'bherer_sex_specific', 'bherer_sex_average')


@dataclass(frozen=True)
class TransitionPrior:
    mode: str = 'fixed'
    archive_path: str = ''
    reference_cm: float = 0.01
    minimum_cm: float = 1e-6
    strength: float = 1.0

    def validate(self):
        if self.mode not in MODES:
            raise ValueError('RP_TRANSITION_MODE must be one of ' + ', '.join(MODES))
        if (not np.isfinite(self.reference_cm) or not np.isfinite(self.minimum_cm)
                or not 0 < self.minimum_cm <= self.reference_cm <= 100):
            raise ValueError('Require 0 < RP_MAP_MIN_CM <= RP_MAP_REFERENCE_CM <= 100')
        if not np.isfinite(self.strength) or not 0 <= self.strength <= 1:
            raise ValueError('RP_MAP_STRENGTH must be between 0 and 1')

    @property
    def path(self):
        return str(Path(self.archive_path or DEFAULT_ARCHIVE).expanduser().resolve())

    @property
    def series(self):
        if self.mode == 'bherer_sex_specific':
            return ('female', 'male')
        return ('sexavg', 'sexavg')

    def metadata(self):
        return dict(mode=self.mode, archive_path=self.path if self.mode != 'fixed' else None,
                    build=37, reference_cm=self.reference_cm,
                    minimum_cm=self.minimum_cm, strength=self.strength,
                    parent1_map=self.series[0] if self.mode != 'fixed' else None,
                    parent2_map=self.series[1] if self.mode != 'fixed' else None,
                    score_policy='relative_log_odds_scaled_to_reference_cm',
                    uncovered_policy='fixed_cost_both_axes',
                    parent_identity='anonymous; map-oriented axes are hypotheses')

    def load(self):
        """Preflight map files; missing/corrupt files fail, not silent fallback."""
        self.validate()
        if self.mode == 'fixed':
            return {}
        try:
            return {series: load_map_series(self.path, series) for series in set(self.series)}
        except (tarfile.TarError, KeyError) as error:
            raise ValueError('Invalid Bhérer map: '+str(error)) from error


def transition_prior_from_config(config):
    """Both the app and diagnostic CLI use this same configuration adapter."""
    def get(key, default):
        return config.get(key, default) if isinstance(config, dict) else getattr(config, key, default)
    prior = TransitionPrior(
        mode=get('RP_TRANSITION_MODE', 'fixed'),
        archive_path=get('RP_BHERER_MAP_PATH', '') or '',
        reference_cm=float(get('RP_MAP_REFERENCE_CM', 0.01)),
        minimum_cm=float(get('RP_MAP_MIN_CM', 1e-6)),
        strength=float(get('RP_MAP_STRENGTH', 1.0)))
    prior.validate()
    return prior


def recombination_fraction(distance_cm):
    """Odd-switch probability per meiosis under Haldane's map function."""
    d = np.asarray(distance_cm, dtype=float)
    if not np.isfinite(d).all() or np.any(d < 0):
        raise ValueError('Genetic distance must be finite and nonnegative')
    return -0.5*np.expm1(-2*d/100.0)


def relative_switch_cost(distance_cm, prior):
    """Log odds normalized so a switch over reference_cm costs 1 legacy unit.

    P(specific flip pattern)/P(no flips) = (r/(1-r))**k.
    The omitted no-flip term cancels within one candidate grid.
    The scale is experimental, NOT a calibrated likelihood of genotype calls.
    """
    if not np.isfinite(distance_cm) or distance_cm < 0:
        raise ValueError('Genetic distance must be finite and nonnegative')
    effective = max(float(distance_cm), prior.minimum_cm)
    r = float(recombination_fraction(effective))
    ref = float(recombination_fraction(prior.reference_cm))
    odds = np.log1p(-r)-np.log(r)
    ref_odds = np.log1p(-ref)-np.log(ref)
    # Very long intervals can round to r=.5, a nonnegative zero cost.
    return float((1-prior.strength)+prior.strength*odds/ref_odds), r, effective


def candidate_brackets(candidates, genotypes, domain, bridges=()):
    """Conditional localization windows for the current candidate grid.

    Ordinary boundary p uses the last pair-callable locus < p and first
    >= p. A midpoint review uses its explicit uncertainty interval instead.
    Split overlapping windows at the midpoint between candidate positions.
    This never presents a raw-marker bracket as a confidence interval.
    """
    candidates = sorted(set(map(int, candidates)))
    first, last = map(int, domain)
    positions = np.array([], dtype=np.int64)
    if genotypes is not None:
        raw_positions, calls = map(np.asarray, genotypes)
        # Sites with at least two called siblings bound a pair observation.
        positions = raw_positions[np.count_nonzero(calls != 3, axis=1) >= 2]
    bridge_by_position = {int(row['position_bp']): row for row in bridges}
    output = []
    for p in candidates:
        bridge = bridge_by_position.get(p)
        if bridge is not None:
            a, b = int(bridge['start_bp']), int(bridge['end_bp'])
            source = 'centered_uncertainty_window'
        else:
            j = int(np.searchsorted(positions, p, side='left'))
            if j == 0 or j == len(positions):
                output.append(dict(position_bp=p, bracket=None, bracket_source='missing_called_flank'))
                continue
            a, b = int(positions[j-1]), int(positions[j])
            source = 'adjacent_pair_callable_SNPs'
        bounds = [max(a, first), min(b, last)]
        output.append(dict(position_bp=p, bracket=bounds if bounds[0]<bounds[1] else None,
                           bracket_source=source, bracket_partitioned=bounds != [a,b]))
    # Do not truncate ordinary adjoining SNP gaps. Partition only actual
    # overlaps, including two candidates inside a single raw SNP gap.
    valid = [row for row in output if row['bracket'] is not None]
    for left, right in zip(valid, valid[1:]):
        if left['bracket'][1] > right['bracket'][0]:
            midpoint = (left['position_bp']+right['position_bp'])//2
            cut = max(right['bracket'][0], min(left['bracket'][1], midpoint))
            left['bracket'][1] = cut
            right['bracket'][0] = cut
            left['bracket_partitioned'] = right['bracket_partitioned'] = True
    for row in valid:
        if row['bracket'][0] >= row['bracket'][1]:
            row.update(bracket=None, bracket_source='empty_bracket')
    return output


def build_transition_priors(chromosome, candidates, genotypes, domain, prior, bridges=()):
    """Return per-boundary switch multipliers and complete JSON audit records."""
    if not isinstance(prior, TransitionPrior):
        raise TypeError('Expected TransitionPrior')
    prior.validate()
    if prior.mode == 'fixed':
        return None
    if chromosome not in range(1, 23):
        raise ValueError('Bhérer transition priors require autosomes 1–22')
    maps = prior.load()
    output = {}
    for record in candidate_brackets(candidates, genotypes, domain, bridges):
        weights = [1.0, 1.0]
        distances: List[Optional[float]] = [None, None]
        probabilities: List[Optional[float]] = [None, None]
        effective: List[Optional[float]] = [None, None]
        status = 'missing_bracket'
        if record['bracket'] is not None:
            a, b = record['bracket']
            status = 'available'
            for i, series in enumerate(prior.series):
                bp, cm = maps[series][chromosome]
                if a < bp[0] or b > bp[-1]:
                    status = 'outside_map_range'
                    continue
                distances[i] = float(np.interp(b, bp, cm)-np.interp(a, bp, cm))
            # If either axis is unavailable, do not infer parental sex from
            # coverage differences or extrapolate unobserved map positions.
            if status == 'available':
                for i, distance in enumerate(distances):
                    weights[i], probabilities[i], effective[i] = relative_switch_cost(distance, prior)
        record.update(map_status=status, parent1_cm=distances[0], parent2_cm=distances[1],
                      parent1_r=probabilities[0], parent2_r=probabilities[1],
                      effective_cm=effective, weights=weights,
                      floor_applied=[d is not None and e is not None and d < e
                                     for d,e in zip(distances,effective)])
        output[record['position_bp']] = record
    return output
