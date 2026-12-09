"""Continuous chromosome tracks and ruler using the same RP column transform."""
import bisect
from itertools import accumulate
import math
from typing import Generic, Sequence, TypeVar, Union
from PIL import Image, ImageDraw, ImageFont
from .coordinates import piecewise_x, interpolate
from .packed import PackedRows, CompressedRows
import numpy as np


def state_intervals(frame, max_gap_bp=1000000):
    rows = []
    positions, states = frame.position.to_numpy(), frame["match"].to_numpy()
    for a, b, state, next_state in zip(positions[:-1], positions[1:], states[:-1], states[1:]):
        # Never interpolate through unknown calls or an unobserved long gap.
        if state != "grey" and next_state != "grey" and b-a <= max_gap_bp:
            if rows and rows[-1][1] == a and rows[-1][2] == state:
                rows[-1][1] = int(b)
            else:
                rows.append([int(a), int(b), state])
    return rows


Interval = TypeVar("Interval", bound=Sequence)


class IntervalIndex(Generic[Interval]):
    """Find overlapping intervals without rescanning a whole chromosome per tile."""
    def __init__(self, rows: Union[Sequence[Interval], PackedRows, CompressedRows]):
        self.rows: Union[Sequence[Interval], PackedRows]
        if isinstance(rows, CompressedRows):
            rows = rows.unpack()
        if isinstance(rows, PackedRows):
            self.rows = rows
            self.starts = rows.coordinates[:, 0]
            self.prefix_ends = np.maximum.accumulate(rows.coordinates[:, 1])
            return
        self.rows = sorted(rows, key=lambda r: r[0])
        self.starts = [r[0] for r in self.rows]
        self.prefix_ends = list(accumulate((r[1] for r in self.rows), max))

    def overlapping(self, start, end):
        left = bisect.bisect_right(self.prefix_ends, start)
        right = bisect.bisect_left(self.starts, end)
        return [r for r in self.rows[left:right] if r[1] > start]


class TrackIndex:
    def __init__(self, track):
        self.states = IntervalIndex(track["states"])
        self.bands = {kind: IntervalIndex([(s["start"], s["end"], kind) for s in track["segments"]
                                          if s["type"] == kind and s.get("reported", False)])
                      for kind in ("HIR", "FIR")}


def tile(track, start, end, path, pixels=512, index=None, boundaries=None, points=None,
         map_bp=(), map_cm=(), height=24, split=12):
    image = Image.new("RGB", (pixels, height), "white")
    draw = ImageDraw.Draw(image)
    def x(bp):
        return (piecewise_x(bp, boundaries, points, map_bp, map_cm) if boundaries is not None
                else (bp-start)/(end-start)*pixels)
    def interval(a, b, color, top, bottom):
        a, b = max(a, start), min(b, end)
        if b <= a:
            return
        # A terminal cM plateau can map both endpoints to x == pixels.
        # Clip BOTH edges before enforcing the minimum one-pixel interval.
        x0 = max(0, min(pixels-1, int(x(a))))
        x1 = max(x0, min(pixels-1, int(x(b))-1))
        draw.rectangle((x0, top, x1, bottom), fill=color)
    states = track["states"] if index is None else index.states.overlapping(start, end)
    for a, b, state in states:
        if state != "grey":
            interval(a, b, state, 0, split-1)
            interval(a, b, "black", split, height-1)
    # Segment gaps and inferred bridges are stored separately in metadata.
    for kind, color in (("HIR", "blue"), ("FIR", "orange")):
        bands = ([(s["start"], s["end"], kind) for s in track["segments"]
                  if s["type"] == kind and s.get("reported", False)]
                 if index is None else index.bands[kind].overlapping(start, end))
        for a, b, _ in bands:
            interval(a, b, color, split, height-1)
    # Grey masks missing coverage only in the lower evidence band.
    coverage = sorted((max(a, start), min(b, end)) for a, b, state in states
                      if state != "grey" and b > start and a < end)
    cursor = start
    for a, b in coverage:
        if a > cursor:
            interval(cursor, a, "grey", split, height-1)
        cursor = max(cursor, b)
    if cursor < end:
        interval(cursor, end, "grey", split, height-1)
    image.save(path)


def image_geometry(boundaries, column_points):
    if len(boundaries) != len(column_points) or any(b <= a for a, b in zip(column_points, column_points[1:])):
        raise ValueError("Continuous graphics require increasing column geometry")
    pixels = max(1, round((column_points[-1]-column_points[0])*96/72))
    points = [(p-column_points[0])/(column_points[-1]-column_points[0])*pixels for p in column_points]
    return pixels, points


def chromosome_image(track, boundaries, column_points, path, map_bp=(), map_cm=()):
    pixels, points = image_geometry(boundaries, column_points)
    tile(track, boundaries[0], boundaries[-1], path, pixels=pixels,
         index=TrackIndex(track), boundaries=boundaries, points=points,
         map_bp=map_bp, map_cm=map_cm, height=35, split=20)


def scale_image(boundaries, column_points, path, map_bp=(), map_cm=()):
    """A ruler aligned to the same BP/cM piecewise transform as pair images."""
    pixels, points = image_geometry(boundaries, column_points)
    image = Image.new("RGB", (pixels, 35), "white")
    draw, font = ImageDraw.Draw(image), ImageFont.load_default(size=12)
    end = boundaries[-1]
    draw.line((0, 32, pixels-1, 32), fill="black")
    if len(map_bp) == len(map_cm) and len(map_bp) >= 2:
        start_cm = interpolate(boundaries[0], map_bp, map_cm)
        end_cm = interpolate(end, map_bp, map_cm)
        target = (end_cm-start_cm)/max(2, pixels//100)
        power = 10**math.floor(math.log10(target))
        major = next(n*power for n in (1, 2, 5, 10) if n*power >= target)
        minor = major/5
        tick_count = int(math.ceil((end_cm-start_cm)/minor))
        major_origin = math.ceil(start_cm/major)*major
        for i in range(tick_count+1):
            cm = start_cm+i*minor
            if cm > end_cm:
                break
            bp = interpolate(cm, map_cm, map_bp)
            x = min(pixels-1, round(piecewise_x(bp, boundaries, points, map_bp, map_cm)))
            is_major = abs(((cm-major_origin)/major)-round((cm-major_origin)/major)) < .001
            draw.line((x, 24 if is_major else 29, x, 34), fill="black")
            if is_major:
                label = "%g cM" % cm
                width = draw.textbbox((0, 0), label, font=font)[2]
                draw.text((max(0, min(pixels-width, x-width/2)), 4), label, fill="black", font=font)
    else:
        target = end/max(2, pixels//100)
        power = 10**math.floor(math.log10(target))
        major = next(n*power for n in (1, 2, 5, 10) if n*power >= target)
        minor = max(1, int(major/5))
        for bp in range(0, end+1, minor):
            x = min(pixels-1, round(piecewise_x(bp, boundaries, points)))
            draw.line((x, 24 if bp % major == 0 else 29, x, 34), fill="black")
            if bp % major == 0:
                label = "%g" % (bp/1000000)
                width = draw.textbbox((0, 0), label, font=font)[2]
                draw.text((max(0, min(pixels-width, x-width/2)), 4), label, fill="black", font=font)
    image.save(path)


def intersecting_tiles(track, boundaries):
    """Avoid thousands of empty images while retaining full track background."""
    found = set()
    for a, b, _ in track["states"]:
        lo = max(0, bisect.bisect_right(boundaries, a)-1)
        hi = min(len(boundaries)-2, bisect.bisect_left(boundaries, b))
        found.update(range(lo, hi+1))
    return sorted(found)
