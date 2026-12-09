"""Versioned physical coordinates, independent of marker density and graphics."""
from dataclasses import dataclass
import math

GRCH37_LENGTHS = (
    249250621, 243199373, 198022430, 191154276, 180915260, 171115067,
    159138663, 146364022, 141213431, 135534747, 135006516, 133851895,
    115169878, 107349540, 102531392, 90354753, 81195210, 78077248,
    59128983, 63025520, 48129895, 51304566, 155270560,
)


@dataclass(frozen=True)
class Axis:
    chromosome: int
    end: int
    start: int = 0
    assembly: str = "GRCh37"
    transform: str = "linear-bp"
    version: int = 1
    map_bp: tuple = ()
    map_cm: tuple = ()

    def __post_init__(self):
        if (self.assembly != "GRCh37" or self.transform not in ("linear-bp", "linear-cm")
                or self.version != 1 or not 1 <= self.chromosome <= 23
                or self.start != 0 or self.end != GRCH37_LENGTHS[self.chromosome - 1]):
            raise ValueError("Unsupported or invalid axis; never guess a legacy transform")
        if self.transform == "linear-cm":
            if len(self.map_bp) != len(self.map_cm) or len(self.map_bp) < 2:
                raise ValueError("linear-cm axis requires paired bp/cM map points")

    def fraction(self, bp):
        if not self.start <= bp <= self.end:
            raise ValueError("Coordinate outside chromosome axis")
        if self.transform == "linear-bp":
            return (bp - self.start) / (self.end - self.start)
        cm = interpolate(bp, self.map_bp, self.map_cm)
        start_cm = interpolate(self.start, self.map_bp, self.map_cm)
        end_cm = interpolate(self.end, self.map_bp, self.map_cm)
        if end_cm <= start_cm:
            raise ValueError("Genetic map has no chromosome length")
        return (cm - start_cm) / (end_cm - start_cm)


def interpolate(value, positions, values):
    """Linear interpolation between paired bp/cM map points."""
    import bisect
    if value <= positions[0]:
        return values[0]
    if value >= positions[-1]:
        return values[-1]
    i = bisect.bisect_right(positions, value) - 1
    lo_p, hi_p = positions[i], positions[i + 1]
    lo_v, hi_v = values[i], values[i + 1]
    if hi_p == lo_p:
        return lo_v
    return lo_v + (value - lo_p) / (hi_p - lo_p) * (hi_v - lo_v)


def validate_boundaries(axis, boundaries):
    values = [int(b) for b in boundaries]
    if (len(values) < 2 or values[0] != axis.start or values[-1] != axis.end
            or any(a >= b for a, b in zip(values, values[1:]))):
        raise ValueError("Boundaries must increase strictly and retain chromosome terminals")
    return values


def piecewise_x(bp, boundaries, points, map_bp=(), map_cm=()):
    """Map a BP endpoint through measured RP column geometry."""
    import bisect
    if len(boundaries) != len(points) or not boundaries[0] <= bp <= boundaries[-1]:
        raise ValueError("Invalid piecewise transform")
    i = min(bisect.bisect_right(boundaries, bp) - 1, len(boundaries) - 2)
    if len(map_bp) == len(map_cm) and len(map_bp) >= 2:
        lo_bp, hi_bp = boundaries[i], boundaries[i + 1]
        lo_cm = interpolate(lo_bp, map_bp, map_cm)
        hi_cm = interpolate(hi_bp, map_bp, map_cm)
        cm = interpolate(bp, map_bp, map_cm)
        fraction = (cm - lo_cm) / (hi_cm - lo_cm) if hi_cm > lo_cm else 0.0
    else:
        lo_bp, hi_bp = boundaries[i], boundaries[i + 1]
        fraction = (bp - lo_bp) / (hi_bp - lo_bp)
    return points[i] + fraction * (points[i + 1] - points[i])


def solve_columns(boundaries, axis, origin, width, set_width, measure_end, tolerance=.75):
    """Bounded search using real Excel points, compensating cumulative rounding.

    Callbacks use zero-based column indices. No DPI or character conversion is
    used. Infeasible targets raise, so callers can abort the staged transaction.
    """
    validate_boundaries(axis, boundaries)
    if not math.isfinite(width) or width <= 0:
        raise ValueError("Track width must be positive finite points")
    residuals, points = [], [origin]
    for i, bp in enumerate(boundaries[1:]):
        target = origin + axis.fraction(bp) * width
        lo, hi = .1, 255.
        candidates = []
        for cw in (lo, hi):
            set_width(i, cw)
            candidates.append((abs(measure_end(i) - target), cw))
        for _ in range(32):
            mid = (lo + hi) / 2
            set_width(i, mid)
            actual = measure_end(i)
            candidates.append((abs(actual - target), mid))
            if actual < target:
                lo = mid
            else:
                hi = mid
        _, best = min(candidates)
        set_width(i, best)
        actual = measure_end(i)
        error = actual - target
        if abs(error) > tolerance or actual <= points[-1]:
            raise ValueError("Boundary %s cannot fit within %.2f pt; widen TRACK_WIDTH_PT" % (bp, tolerance))
        points.append(actual)
        residuals.append(error)
    return points, {"residuals_pt": residuals, "max_pt": max(map(abs, residuals), default=0),
                    "rms_pt": math.sqrt(sum(e * e for e in residuals) / len(residuals))}
