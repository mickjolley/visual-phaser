#!/usr/bin/env python3
"""Read-only Visual Phaser XLSX consistency checker (Python 3.8+).

Usage:
    python visual_phasing_checker.py --input "siblings 6(1).xlsx"
    python visual_phasing_checker.py --input workbook.xlsx --log check_result.log
    python visual_phasing_checker.py --input workbook.xlsx --no-images
    python visual_phasing_checker.py --input workbook.xlsx --raw-snps drt.xlsx --snp-map cores.csv

Dependencies: openpyxl, Pillow (Pillow is needed for the optional raster check).
    python -m pip install openpyxl pillow

The conventional layout has one column per phase block, one RP row just
above the assignments, and two haplotypes per sibling (maternal, paternal),
with one spacer row. An RP belongs to the RIGHT edge of its cell. The name
column and number of siblings are inferred, not fixed at three. Use the
layout options if a hand-edited workbook cannot be auto-detected.

Optional raw SNP triplet mode uses a separate genotype XLSX and a physical
coordinate-map CSV. It compares all three genotypes simultaneously.
The checker
does not repair, save, or otherwise modify the workbook. Chromosome X is
not tested using autosomal rules. See --help for options and exit codes.
"""
from __future__ import annotations

import argparse
from collections import Counter
from bisect import bisect_left, bisect_right
import csv
from functools import lru_cache
from dataclasses import dataclass, field
from itertools import combinations, product
from pathlib import Path
import colorsys
import io
import math
import re
import sys
import warnings
import xml.etree.ElementTree as ET
from typing import Dict, List, Optional, Tuple, cast

from openpyxl import load_workbook
from openpyxl.styles.colors import COLOR_INDEX
from openpyxl.utils import column_index_from_string, get_column_letter


SIDES = ("maternal", "paternal")
IBD_NAMES = {0: "NIR/no accepted segment", 1: "HIR", 2: "FIR"}
BAR_COLORS = {(0, 0, 0): 0, (0, 0, 255): 1, (255, 165, 0): 2}
IGNORE = re.compile(r"^ignore\s*>?$", re.I)
CHROMOSOME = re.compile(r"^(?:chr(?:omosome)?\s*)?(\d+|x|y|mt)$", re.I)


def clean(value):
    return "" if value is None else str(value).strip()


def gp_name(value):
    """Ignore trailing parenthetical annotations, including nested ones."""
    value = clean(value)
    if "(" in value:
        value = value.split("(", 1)[0]
    return " ".join(value.split()).casefold()


def sibling_key(value):
    return " ".join(clean(value).split()).casefold()


def colnum(value):
    try:
        n = int(value) if str(value).isdigit() else column_index_from_string(str(value).upper())
        if n < 1 or n > 16384:
            raise ValueError()
        return n
    except ValueError:
        raise argparse.ArgumentTypeError("Expected an Excel column letter or number")


def cell_address(col, row):
    return "{}{}".format(get_column_letter(col), row)


@dataclass(frozen=True)
class Issue:
    level: str
    code: str
    sheet: str
    location: str
    message: str

    def line(self):
        location = " ".join(s for s in (self.sheet, self.location) if s)
        return "{:<7} {:<24} {}: {}".format(
            self.level, self.code, location or "workbook", self.message
        )


@dataclass
class SheetStats:
    name: str
    blocks: int = 0
    boundaries: int = 0
    ignored: int = 0
    incomplete: int = 0
    pair_tests: int = 0
    mixed: int = 0
    snp_tests: int = 0
    snp_incompatible: int = 0
    snp_call_changes: int = 0
    snp_partial: int = 0


@dataclass
class CheckResult:
    issues: List[Issue] = field(default_factory=list)
    stats: List[SheetStats] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)

    def add(self, level, code, sheet, location, message):
        self.issues.append(Issue(level, code, sheet, location, message))

    @property
    def errors(self):
        return sum(i.level == "ERROR" for i in self.issues)

    @property
    def warnings(self):
        return sum(i.level == "WARNING" for i in self.issues)

    def lines(self):
        yield from self.notes
        yield ""
        yield "CHROMOSOME CHECKS"
        yield "-" * 78
        for stats in self.stats:
            issues = [i for i in self.issues if i.sheet == stats.name]
            yield ("{}: blocks={}, boundaries={}, ignored={}, incomplete={}, "
                   "pairwise image checks={}, mixed={}, errors={}, warnings={}").format(
                stats.name, stats.blocks, stats.boundaries, stats.ignored,
                stats.incomplete, stats.pair_tests, stats.mixed,
                sum(i.level == "ERROR" for i in issues),
                sum(i.level == "WARNING" for i in issues))
        yield ""
        yield "FINDINGS"
        yield "-" * 78
        for issue in self.issues:
            yield issue.line()
        if not self.issues:
            yield "No inconsistencies found in the checks performed."
        yield ""
        yield "TOTAL: {} chromosomes checked; {} errors; {} warnings.".format(
            len(self.stats), self.errors, self.warnings)
        yield ("RESULT: " + ("inconsistencies found" if self.errors else
                              "review warnings" if self.warnings else "no findings"))


@dataclass
class Layout:
    name_col: int
    first_col: int
    rp_row: int
    names: List[str]
    first_row: int
    stride: int = 3

    @property
    def tracks(self):
        return [(name, side, self.first_row + n * self.stride + s)
                for n, name in enumerate(self.names)
                for s, side in enumerate(SIDES)]


class SheetView:
    """Resolve horizontally merged phase cells without modifying the sheet."""

    def __init__(self, sheet, theme):
        self.ws = sheet
        self.theme = theme
        self.merged = {}
        # Index only cells in the upper chart area on demand.
        self.ranges = list(sheet.merged_cells.ranges)
        self.cache = {}

    def cell(self, row, col):
        key = (row, col)
        if key not in self.cache:
            actual = self.ws.cell(row, col)
            if actual.__class__.__name__ == "MergedCell":
                for rng in self.ranges:
                    if (rng.min_row <= row <= rng.max_row and
                            rng.min_col <= col <= rng.max_col):
                        actual = self.ws.cell(rng.min_row, rng.min_col)
                        break
            self.cache[key] = actual
        return self.cache[key]

    def color(self, row, col):
        return fill_rgb(self.cell(row, col), self.theme)


def theme_colors(workbook):
    """Excel theme order (not necessarily XML order)."""
    if not workbook.loaded_theme:
        return []
    ns = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
    root = ET.fromstring(workbook.loaded_theme)
    scheme = root.find(".//a:clrScheme", ns)
    if scheme is None:
        return []
    order = ["lt1", "dk1", "lt2", "dk2"] + [
        "accent" + str(i) for i in range(1, 7)] + ["hlink", "folHlink"]
    result = []
    for name in order:
        element = scheme.find("a:" + name, ns)
        child = next(iter(element), None) if element is not None else None
        result.append((child.get("lastClr") or child.get("val"))
                      if child is not None else None)
    return result


def fill_rgb(cell, theme):
    """Normalize solid colors by displayed RGB, including theme/indexed fills."""
    if cell.fill.patternType != "solid":
        return None
    fg = cell.fill.fgColor
    rgb = None
    if fg.type == "rgb":
        rgb = fg.rgb
    elif fg.type == "indexed" and 0 <= fg.indexed < len(COLOR_INDEX):
        rgb = COLOR_INDEX[fg.indexed]
    elif fg.type == "theme" and 0 <= fg.theme < len(theme):
        rgb = theme[fg.theme]
    if not isinstance(rgb, str) or not re.fullmatch(r"[0-9a-fA-F]{6,8}", rgb):
        return None
    rgb = rgb[-6:].upper()
    if fg.tint:
        r, g, b = (int(rgb[x:x + 2], 16) / 255.0 for x in (0, 2, 4))
        h, l, s = colorsys.rgb_to_hls(r, g, b)
        l = l * (1 + fg.tint) if fg.tint < 0 else l + (1 - l) * fg.tint
        rgb = "".join("{:02X}".format(round(v * 255))
                      for v in colorsys.hls_to_rgb(h, l, s))
    return rgb


def is_label(value):
    value = clean(value)
    return bool(value and len(value) <= 100 and
                any(ch.isalpha() for ch in value) and
                not IGNORE.fullmatch(value))


def find_pairs(view, name_col, before_row):
    """Collect pair labels above the RP row."""
    pairs = {}
    for row in range(1, before_row):
        value = clean(view.ws.cell(row, name_col).value)
        if "-" in value:
            parts = [p.strip() for p in value.split("-")]
            if len(parts) == 2 and all(is_label(p) for p in parts):
                pairs[row] = tuple(parts)
    return pairs


def infer_layout(view, name_col=None, first_col=None, rp_row=None,
                 first_sibling_row=None, siblings=None, stride=3):
    """Find names above dense two-row color blocks; confirm pair headings."""
    ws = view.ws
    choices = []
    names_cols = [name_col] if name_col else list(range(1, min(12, ws.max_column) + 1))
    start_rows = ([first_sibling_row] if first_sibling_row else
                  [rp_row + 2] if rp_row else range(8, min(220, ws.max_row) + 1))
    for nc in names_cols:
        fc = first_col or nc + 1
        if fc <= nc or fc > ws.max_column:
            continue
        for fr in start_rows:
            rr = rp_row or fr - 2
            if rr < 1:
                continue
            pair_names = {sibling_key(p) for pair in find_pairs(view, nc, rr).values()
                          for p in pair}
            names = []
            row = fr
            while row + 1 <= ws.max_row:
                name = clean(view.cell(row, nc).value)
                if (not is_label(name) or view.color(row, nc) is not None or
                        sibling_key(name) in {sibling_key(n) for n in names}):
                    break
                if pair_names and sibling_key(name) not in pair_names:
                    break
                # A name should be followed by two assignment rows.
                filled = sum(view.color(r, c) is not None
                             for r in (row, row + 1)
                             for c in range(fc, min(ws.max_column, fc + 9) + 1))
                if filled < 2 and not (siblings and pair_names):
                    break
                names.append(name)
                if siblings is not None and len(names) == siblings:
                    break
                row += stride
            if len(names) < 2 or (siblings is not None and len(names) != siblings):
                continue
            keys = {sibling_key(n) for n in names}
            if pair_names and keys != pair_names and not siblings:
                continue
            matches = sum(sibling_key(p) in keys for pair in find_pairs(view, nc, rr).values()
                          for p in pair)
            # Favor corroborated pair labels, not unrelated colored tables.
            score = (matches > 0, matches, len(names), nc in (7, 9), -fr)
            choices.append((score, Layout(nc, fc, rr, names, fr, stride)))
    if not choices:
        return None
    choices.sort(key=lambda item: item[0], reverse=True)
    return choices[0][1]


def block_end(view, layout):
    """Exclude uncolored notes and isolated decorative cells to the right."""
    ws = view.ws
    rows = [r for _, _, r in layout.tracks]
    required = max(2, math.ceil(len(rows) / 2))
    dense = []
    for c in range(layout.first_col, ws.max_column + 1):
        if sum(view.color(r, c) is not None for r in rows) >= required:
            dense.append(c)
    if not dense:
        return None
    end = dense[-1]
    # Preserve a partially deleted final block immediately after an RP.
    while end < ws.max_column and clean(ws.cell(layout.rp_row, end).value):
        if any(view.color(r, end + 1) or clean(view.cell(r, end + 1).value)
               for r in rows):
            end += 1
        else:
            break
    return end


@dataclass
class Palette:
    sides: Dict[str, set]
    labels: Dict[str, str]
    originals: Dict[str, str]


def infer_palette(views, result):
    """Learn four workbook-wide colors and their dominant base names."""
    counts = {s: Counter() for s in SIDES}
    texts = {}
    originals = {}
    for view, layout, end in views:
        for name, side, row in layout.tracks:
            for col in range(layout.first_col, end + 1):
                color = view.color(row, col)
                if not color:
                    continue
                counts[side][color] += 1
                raw = clean(view.cell(row, col).value)
                label = gp_name(raw)
                if label:
                    texts.setdefault(color, Counter())[label] += 1
                    originals.setdefault(label, raw.split("(", 1)[0].strip())
    sides = {s: {color for color, _ in counts[s].most_common(2)} for s in SIDES}
    colors = sides["maternal"] | sides["paternal"]
    if len(colors) != 4 or any(len(sides[s]) != 2 for s in SIDES):
        result.add("ERROR", "PALETTE_AMBIGUOUS", "", "",
                   "Cannot infer two distinct grandparent colors for each side: {}".format(
                        {s: dict(counts[s]) for s in SIDES}))
        return None
    labels = {color: texts.get(color, Counter()).most_common(1)[0][0]
              for color in colors if texts.get(color)}
    if len(labels) != 4 or len(set(labels.values())) != 4:
        result.add("ERROR", "PALETTE_AMBIGUOUS", "", "",
                   "Cannot infer four unique grandparent names: {}".format(labels))
        return None
    result.notes.append("Inferred grandparent palette (maternal row precedes paternal):")
    for side in SIDES:
        for color in sorted(sides[side]):
            label = labels[color]
            result.notes.append("  {:8} #{} {}".format(side, color, originals[label]))
            choices = texts[color]
            if choices[label] <= sum(choices.values()) / 2:
                result.add("WARNING", "PALETTE_LOW_CONFIDENCE", "", "",
                           "#{} has no majority name: {}".format(color, dict(choices)))
    return Palette(sides, labels, originals)


def parse_rp(value, names):
    raw = clean(value)
    if not raw:
        return set(), None
    aliases = {}
    for name in names:
        key = sibling_key(name)
        for alias in (key, key[:1], key.split()[0]):
            aliases.setdefault(alias, set()).add(name)
    if sibling_key(raw) in aliases:
        tokens = [sibling_key(raw)]
    else:
        tokens = [sibling_key(t) for t in re.split(r"[,/;&+\s]+", raw) if t.strip()]
    resolved = set()
    for token in tokens:
        possible = aliases.get(token, set())
        if len(possible) != 1:
            return set(), "unrecognized/ambiguous RP label {!r}".format(raw)
        resolved.update(possible)
    return resolved, None


def validate_assignments(view, layout, end, palette, result):
    """Return valid color states; use None for ambiguous/unassigned cells."""
    ws = view.ws
    known_colors = set(palette.labels)
    by_label = {v: k for k, v in palette.labels.items()}
    states = {}
    reported = set()
    phase_rows = {r for _, _, r in layout.tracks}
    invalid_merge = set()
    for rng in view.ranges:
        rows = phase_rows.intersection(range(rng.min_row, rng.max_row + 1))
        if rows and rng.min_row != rng.max_row and (
                rng.max_col >= layout.first_col and rng.min_col <= end):
            result.add("ERROR", "VERTICAL_PHASE_MERGE", ws.title, str(rng),
                       "A merge spans more than one row; independent haplotypes cannot be inferred.")
            invalid_merge.update((r, c) for r in rows
                                 for c in range(max(rng.min_col, layout.first_col),
                                                min(rng.max_col, end) + 1))
    for col in range(layout.first_col, end + 1):
        for name, side, row in layout.tracks:
            cell = view.cell(row, col)
            color = view.color(row, col)
            label = gp_name(cell.value)
            location = cell.coordinate
            state = None
            key = (row, cell.coordinate)
            if (row, col) in invalid_merge:
                states[(name, side, col)] = None
                continue

            def finding(level, code, message):
                marker = key + (code,)
                if marker not in reported:
                    reported.add(marker)
                    result.add(level, code, ws.title, location,
                               "{} {}: {}".format(name, side, message))

            if color not in known_colors:
                finding("ERROR" if label in by_label else "WARNING",
                        "UNKNOWN_FILL" if color else "MISSING_FILL",
                        "fill {} is not a recognized grandparent color; text={!r}".format(
                            "#" + color if color else "(none)", clean(cell.value)))
            elif color not in palette.sides[side]:
                finding("ERROR", "WRONG_PARENTAL_SIDE",
                        "#{} belongs to {}, not {}.".format(
                            color, "paternal" if side == "maternal" else "maternal", side))
            else:
                expected = palette.labels[color]
                if label in by_label and label != expected:
                    finding("ERROR", "COLOR_TEXT_MISMATCH",
                            "#{} means {!r}, but text is {!r}.".format(
                                color, palette.originals[expected], clean(cell.value)))
                    # Conflicting evidence: do not infer a definite crossover.
                else:
                    state = color
                    if not label:
                        finding("WARNING", "MISSING_GP_TEXT",
                                "#{} has no grandparent name; color used for phase.".format(color))
                    elif label != expected:
                        finding("WARNING", "UNRECOGNIZED_GP_TEXT",
                                "#{} means {!r}; text {!r} treated as an annotation, "
                                "color used for phase.".format(
                                    color, palette.originals[expected], clean(cell.value)))
            states[(name, side, col)] = state
    return states


def check_boundaries(view, layout, end, states, result, stats):
    ws = view.ws
    for col in range(layout.first_col, end):
        mark = ws.cell(layout.rp_row, col)
        raw = clean(mark.value)
        location = "{} -> {}".format(mark.coordinate, cell_address(col + 1, layout.rp_row))
        if IGNORE.fullmatch(raw) or IGNORE.fullmatch(clean(ws.cell(layout.rp_row + 1, col).value)):
            stats.ignored += 1
            continue
        stats.boundaries += 1
        expected, problem = parse_rp(raw, layout.names)
        changed = []
        unknown = []
        for name, side, row in layout.tracks:
            a, b = states[(name, side, col)], states[(name, side, col + 1)]
            if a is None or b is None:
                unknown.append((name, side))
            elif a != b:
                changed.append((name, side))
        if unknown:
            stats.incomplete += 1
        desc = ", ".join("{} {} ({} -> {})".format(
            n, s, cell_address(col, next(r for nn, ss, r in layout.tracks if nn == n and ss == s)),
            cell_address(col + 1, next(r for nn, ss, r in layout.tracks if nn == n and ss == s)))
            for n, s in changed)
        if problem:
            result.add("ERROR", "INVALID_RP", ws.title, location, problem)
            continue
        actual = {name for name, _ in changed}
        if actual - expected:
            result.add("ERROR", "UNMARKED_SWITCH" if not expected else "RP_WRONG_SIBLING",
                       ws.title, location,
                       "RP={!r}; observed switch(es): {}.".format(raw, desc))
        for name in sorted(expected - actual):
            if not any(n == name for n, _ in unknown):
                result.add("WARNING", "RP_WITHOUT_SWITCH", ws.title, location,
                           "RP names {}, but neither assigned haplotype changes.".format(name))
        if len(changed) > 1:
            result.add("WARNING", "MULTIPLE_SWITCHES", ws.title, location,
                       "{} switches at one boundary: {}. Review close/coincident crossovers "
                       "or a phase error.".format(len(changed), desc))
        if len(expected) > 1:
            result.add("WARNING", "MULTIPLE_RP_NAMES", ws.title, location,
                       "Explicit multiple-sibling RP {}; review as separate/coincident events.".format(raw))
    last = ws.cell(layout.rp_row, end)
    if clean(last.value) and not IGNORE.fullmatch(clean(last.value)):
        result.add("WARNING", "TERMINAL_RP", ws.title, last.coordinate,
                   "RP {!r} has no following phase block.".format(clean(last.value)))
    for col in range(end + 1, ws.max_column + 1):
        cell = ws.cell(layout.rp_row, col)
        expected, problem = parse_rp(cell.value, layout.names)
        if expected and problem is None:
            result.add("WARNING", "RP_OUTSIDE_BLOCKS", ws.title, cell.coordinate,
                       "RP {!r} occurs beyond the detected phase blocks.".format(clean(cell.value)))


def expected_ibd(states, a, b, col):
    """0/1/2 identical grandparent haplotypes (NIR/HIR/FIR)."""
    values = [(states[(a, s, col)], states[(b, s, col)]) for s in SIDES]
    if any(x is None or y is None for x, y in values):
        return None
    return sum(x == y for x, y in values)


def column_pixels(ws, col, digit_width):
    dim = ws.column_dimensions.get(get_column_letter(col))
    if dim is None:
        # Excel groups columns sharing a width under the first column's key.
        for d in ws.column_dimensions.values():
            if d.min is not None and d.max is not None and d.min <= col <= d.max:
                dim = d
                break
    if dim is not None:
        if dim.hidden:
            return 0.0
        return float(dim.width) * digit_width
    return float(ws.sheet_format.defaultColWidth or 8.43) * digit_width


def check_pair_images(view, layout, end, states, result, stats, digit_width):
    """Compare phased IBD to independent lower bars in embedded VP charts.

    The workbook's pixel/column alignment must agree before using the bars.
    Black means no accepted plotted segment, not proof of non-IBD.
    """
    from PIL import Image
    ws = view.ws
    pairs = find_pairs(view, layout.name_col, layout.rp_row)
    name_lookup = {sibling_key(n): n for n in layout.names}
    expected_pairs = {frozenset(p) for p in combinations(layout.names, 2)}
    tested = set()
    edges = [0.0]
    for c in range(layout.first_col, end + 1):
        edges.append(edges[-1] + column_pixels(ws, c, digit_width))
    total = edges[-1]
    if not total:
        return
    for im in ws._images:
        anchor = im.anchor
        start = getattr(anchor, "_from", None)
        if start is None or start.row + 1 not in pairs:
            continue
        pair = pairs[start.row + 1]
        try:
            a, b = (name_lookup[sibling_key(p)] for p in pair)
        except KeyError:
            continue
        pair_id = frozenset((a, b))
        if pair_id not in expected_pairs or pair_id in tested:
            continue
        # Position of anchor left edge relative to first phase column.
        ac = start.col + 1
        if ac >= layout.first_col:
            origin = sum(column_pixels(ws, c, digit_width)
                         for c in range(layout.first_col, ac))
        else:
            origin = -sum(column_pixels(ws, c, digit_width)
                          for c in range(ac, layout.first_col))
        origin += start.colOff / 9525.0
        if hasattr(anchor, "ext"):
            displayed = anchor.ext.cx / 9525.0
        elif hasattr(anchor, "to"):
            displayed = (sum(column_pixels(ws, c, digit_width)
                             for c in range(ac, anchor.to.col + 1))
                         + (anchor.to.colOff - start.colOff) / 9525.0)
        else:
            continue
        location = cell_address(ac, start.row + 1)
        if (displayed <= 0 or abs(origin) > max(10, total * .02) or
                abs(origin + displayed - total) > max(10, total * .05)):
            result.add("WARNING", "IMAGE_ALIGNMENT", ws.title, location,
                       "{} / {}: graphic width/offset does not align with phase columns "
                       "({:.0f} vs {:.0f} pixels); image not scored.".format(a, b, displayed, total))
            continue
        try:
            with Image.open(io.BytesIO(im._data())) as original:
                picture = original.convert("RGB")
        except Exception as exc:
            result.add("WARNING", "IMAGE_UNREADABLE", ws.title, location,
                       "{} / {}: {}".format(a, b, exc))
            continue
        width, height = picture.size
        if height < 10 or width < 30:
            continue
        # VP's lower bar, away from the top SNP-level plot.
        y = min(height - 1, int(height * .85))
        line = [cast(Tuple[int, int, int], picture.getpixel((x, y))) for x in range(width)]
        if sum(pixel in BAR_COLORS for pixel in line) < width * .5:
            result.add("WARNING", "IMAGE_PALETTE", ws.title, location,
                       "{} / {}: no recognizable VP lower bar; not scored.".format(a, b))
            continue
        tested.add(pair_id)
        for idx, col in enumerate(range(layout.first_col, end + 1)):
            expected = expected_ibd(states, a, b, col)
            if expected is None:
                continue
            x0 = (edges[idx] - origin) * width / displayed
            x1 = (edges[idx + 1] - origin) * width / displayed
            margin = max(2, (x1 - x0) * .08)
            left = max(0, math.ceil(x0 + margin))
            right = min(width, math.floor(x1 - margin))
            if right - left < 8:
                continue
            count = Counter(BAR_COLORS[p] for p in line[left:right] if p in BAR_COLORS)
            n = right - left
            if not count or sum(count.values()) < .85 * n:
                continue
            observed, pixels = count.most_common(1)[0]
            region = "{}{}:{}{}".format(get_column_letter(col), layout.first_row,
                                        get_column_letter(col), layout.tracks[-1][2])
            if pixels >= .85 * n:
                stats.pair_tests += 1
                if expected != observed:
                    result.add("WARNING", "PAIRWISE_IBD_MISMATCH", ws.title, region,
                               "{} / {}: assigned {}; graphic {} ({:.0%} of interior). "
                               "Review phase or segment thresholds.".format(
                                   a, b, IBD_NAMES[expected], IBD_NAMES[observed], pixels / n))
            elif len(count) > 1 and count.most_common(2)[1][1] >= .20 * n:
                stats.mixed += 1
                # Require a contiguous run, not scattered pixel noise.
                runs = []
                last, size = None, 0
                for pixel in line[left:right]:
                    new = BAR_COLORS.get(pixel)
                    if new == last:
                        size += 1
                    else:
                        runs.append((last, size))
                        last, size = new, 1
                runs.append((last, size))
                substantial = {s for s, size in runs if s is not None and size >= max(5, .15*n)}
                if len(substantial) >= 2:
                    result.add("WARNING", "MIXED_PAIRWISE_BLOCK", ws.title, region,
                               "{} / {}: lower bar contains substantial {} within one phase "
                               "block; possible hidden RP or cutoff artifact.".format(
                                   a, b, " / ".join(IBD_NAMES[s] for s in sorted(substantial))))
    if tested != expected_pairs:
        missing = [" / ".join(sorted(p)) for p in expected_pairs - tested]
        result.add("INFO", "IMAGE_NOT_CHECKED", ws.title, "",
                   "Pairwise chart unavailable or unscorable for: {}.".format("; ".join(sorted(missing))))



@dataclass(frozen=True)
class SNPMarker:
    rsid: str
    position: int
    calls: Tuple[str, str, str]


@dataclass(frozen=True)
class SNPCore:
    chromosome: int
    column: int
    start: int
    end: int


def chromosome_number(value):
    match = CHROMOSOME.fullmatch(clean(value))
    if not match or not match.group(1).isdigit():
        return None
    n = int(match.group(1))
    return n if 1 <= n <= 22 else None


def positive_integer(value):
    # Reject fractional positions, rather than rounding them.
    if isinstance(value, bool):
        raise ValueError("expected a positive integer")
    n = int(value)
    if n < 1 or (isinstance(value, float) and value != n):
        raise ValueError("expected a positive integer")
    return n


def load_snp_map(path):
    """Inclusive, physically mapped block cores; gaps are uncertain RPs."""
    grouped = {}
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        required = {"chromosome", "column", "start_bp", "end_bp"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("SNP map requires columns: " + ", ".join(sorted(required)))
        for line, row in enumerate(reader, 2):
            try:
                chrom = chromosome_number(row["chromosome"])
                if chrom is None:
                    raise ValueError("expected autosomal chromosome 1-22")
                c = colnum(row["column"].strip())
                start = positive_integer(row["start_bp"].strip())
                end = positive_integer(row["end_bp"].strip())
                if end < start:
                    raise ValueError("end_bp precedes start_bp")
            except (ValueError, TypeError, AttributeError, argparse.ArgumentTypeError) as exc:
                raise ValueError("SNP map line {}: {}".format(line, exc)) from exc
            grouped.setdefault(chrom, []).append(SNPCore(chrom, c, start, end))
    if not grouped:
        raise ValueError("SNP map has no data rows")
    for chrom, cores in grouped.items():
        cores.sort(key=lambda x: x.column)
        for a, b in zip(cores, cores[1:]):
            if a.column == b.column or a.end >= b.start:
                raise ValueError("SNP map chromosome {}: duplicate column, overlapping "
                                 "or out-of-order physical cores.".format(chrom))
    return grouped


def genotype(value):
    """Unordered diploid A/C/G/T call; missing or other symbols are None."""
    call = re.sub(r"[\s/|]", "", clean(value).upper())
    return "".join(sorted(call)) if len(call) == 2 and set(call) <= set("ACGT") else None


def load_raw_snp_triplets(path, names, chromosomes):
    """One worksheet per sibling, matching names case-insensitively.

    Match strictly on chromosome, bp AND rsid. Identical duplicate calls
    collapse; contradictory duplicate calls are treated as missing.
    """
    if len(names) != 3:
        raise ValueError("raw SNP triplet mode requires exactly three siblings")
    wb = load_workbook(str(path), read_only=True, data_only=True)
    try:
        tabs = {}
        for sheet in wb.worksheets:
            tabs.setdefault(sibling_key(sheet.title), []).append(sheet)
        tables = []
        duplicate_count = 0
        for name in names:
            sheets = tabs.get(sibling_key(name), [])
            if len(sheets) != 1:
                raise ValueError("Raw SNP workbook needs exactly one sheet named {!r}".format(name))
            rows = sheets[0].iter_rows(values_only=True)
            header = [clean(v).casefold() for v in next(rows, ())]
            cols = {}
            for field, aliases in (
                    ("rsid", ("rsid", "rs_id", "snp")),
                    ("chromosome", ("chromosome", "chrom", "chr")),
                    ("position", ("position", "position_bp", "bp")),
                    ("result", ("result", "genotype", "call"))):
                found = [i for i, value in enumerate(header) if value in aliases]
                if len(found) != 1:
                    raise ValueError("SNP sheet {!r}: need one {} header".format(name, field))
                cols[field] = found[0]
            table = {}
            for lineno, row in enumerate(rows, 2):
                if not any(v is not None for v in row):
                    continue
                def get(field):
                    i = cols[field]
                    return row[i] if i < len(row) else None
                chrom = chromosome_number(get("chromosome"))
                if chrom not in chromosomes:
                    continue
                try:
                    pos = positive_integer(get("position"))
                except (ValueError, TypeError, OverflowError) as exc:
                    raise ValueError("SNP sheet {!r}, row {}: invalid position".format(
                        name, lineno)) from exc
                rsid = clean(get("rsid")).casefold()
                if not rsid:
                    raise ValueError("SNP sheet {!r}, row {}: missing rsid".format(name, lineno))
                key = (chrom, pos, rsid)
                call = genotype(get("result"))
                if key in table:
                    duplicate_count += 1
                    if table[key] != call:
                        table[key] = None
                else:
                    table[key] = call
            tables.append(table)
        common = set.intersection(*(set(t) for t in tables))
        union = set.union(*(set(t) for t in tables))
        results = {chrom: [] for chrom in chromosomes}
        counts = {chrom: Counter() for chrom in chromosomes}
        for chrom, pos, rsid in sorted(union):
            stats = counts[chrom]
            stats["union"] += 1
            key = (chrom, pos, rsid)
            if key not in common:
                stats["unmatched"] += 1
                continue
            stats["common"] += 1
            calls = tuple(t[key] for t in tables)
            if any(c is None for c in calls):
                stats["missing"] += 1
                continue
            # Four biallelic ancestral haplotypes; do not assume validity of
            # observed multi-allelic rows. Report them separately.
            if len(set("".join(calls))) > 2:
                stats["multiallelic"] += 1
                continue
            results[chrom].append(SNPMarker(rsid, pos, calls))
        return results, counts, duplicate_count
    finally:
        wb.close()


def raw_state(states, layout, col):
    return tuple(states.get((name, side, col))
                 for name in layout.names for side in SIDES)


def state_pattern(state):
    """Normalize grandparent identities to a compact, equality-only pattern."""
    labels = {}
    return tuple(labels.setdefault(color, len(labels)) for color in state)


@lru_cache(maxsize=32768)
def snp_genotype_cost(pattern, calls):
    """Minimum number of diploid calls incompatible with any allele assignment.

    The four ancestral homologs may carry the same allele. No allele-frequency,
    independence, HIR/FIR/NIR threshold, or phase-order assumption is used.
    Only fully called biallelic/monomorphic loci are passed here.
    """
    alleles = sorted(set("".join(calls)))
    best = len(calls)
    for assignment in product(alleles, repeat=max(pattern) + 1):
        errors = sum("".join(sorted((assignment[pattern[2*i]],
                                    assignment[pattern[2*i+1]]))) != call
                     for i, call in enumerate(calls))
        if errors < best:
            best = errors
            if not best:
                break
    return best


def snp_costs(state, markers):
    pattern = state_pattern(state)
    return [snp_genotype_cost(pattern, m.calls) for m in markers]


def cumulative(values):
    result = [0]
    for value in values:
        result.append(result[-1] + value)
    return result


@dataclass
class SNPFit:
    cost: int
    cuts: List[int]
    # Min/max marker-count index of each cut among all optimal fits.
    cut_ranges: List[Tuple[int, int]]
    marker_costs: List[int]


def fit_snp_path(path_states, markers):
    """Optimal ordered 0-, 1- or 2-crossovers over N complete SNPs, O(N).

    Each cut is between markers; equal cuts represent unresolved/coincident
    events. Cut ranges are marginal ranges, not independently selectable.
    """
    costs = [snp_costs(s, markers) for s in path_states]
    pref = [cumulative(row) for row in costs]
    n = len(markers)
    # A physical breakpoint cannot split SNP records at the same bp.
    allowed = {0, n} | {i for i in range(1, n)
                        if markers[i-1].position != markers[i].position}
    if len(costs) == 1:
        return SNPFit(pref[0][-1], [], [], costs[0])
    if len(costs) == 2:
        scores = [pref[0][i] + pref[1][-1] - pref[1][i] for i in range(n+1)]
        best = min(scores[i] for i in allowed)
        possible = [i for i, score in enumerate(scores) if i in allowed and score == best]
        i = possible[0]
        return SNPFit(best, [i], [(possible[0], possible[-1])],
                      costs[0][:i] + costs[1][i:])
    if len(costs) != 3:
        raise ValueError("SNP gap fit supports at most two crossovers")
    left = [float(pref[0][i] - pref[1][i]) for i in range(n+1)]
    right = [float(pref[1][i] + pref[2][-1] - pref[2][i]) for i in range(n+1)]
    for i in range(n+1):
        if i not in allowed:
            left[i] = right[i] = float("inf")
    premin, sufmin = [], [0.0]*(n+1)
    for value in left:
        premin.append(min(value, premin[-1]) if premin else value)
    for i in range(n, -1, -1):
        sufmin[i] = min(right[i], sufmin[i+1]) if i < n else right[i]
    best = min(premin[j] + right[j] for j in range(n+1))
    possible_i = [i for i in range(n+1) if left[i] + sufmin[i] == best]
    possible_j = [j for j in range(n+1) if premin[j] + right[j] == best]
    j = possible_j[0]
    i = next(i for i in range(j+1) if left[i] + right[j] == best)
    return SNPFit(int(best), [i, j],
                  [(possible_i[0], possible_i[-1]), (possible_j[0], possible_j[-1])],
                  costs[0][:i] + costs[1][i:j] + costs[2][j:])


def raw_state_text(state, palette, names):
    def label(color):
        return palette.originals[palette.labels[color]]
    return "; ".join("{}={}/{}".format(name, label(state[2*i]), label(state[2*i+1]))
                     for i, name in enumerate(names))


def report_snp_conflicts(result, sheet, location, markers, costs, names,
                         cluster_bp, min_cluster):
    """Distinguish isolated incompatibilities from spatial clusters."""
    bad = [(m, cost) for m, cost in zip(markers, costs) if cost]
    if not bad:
        return
    clusters = []
    for item in bad:
        if not clusters or item[0].position - clusters[-1][-1][0].position > cluster_bp:
            clusters.append([])
        clusters[-1].append(item)
    for cluster in clusters:
        is_cluster = len(cluster) >= min_cluster
        if is_cluster:
            result.add("ERROR", "SNP_CONFLICT_CLUSTER", sheet, location,
                       "{} incompatible SNPs at {:,}-{:,} bp (minimum {} call "
                       "changes). Review phase, missing RP, coordinates and raw calls.".format(
                           len(cluster), cluster[0][0].position, cluster[-1][0].position,
                           sum(c for _, c in cluster)))
        for marker, cost in cluster:
            result.add("INFO" if is_cluster else "WARNING", "SNP_INCOMPATIBLE", sheet,
                       location, "{} {:,} bp: {}; minimum {} incompatible call(s).{}".format(
                           marker.rsid, marker.position,
                           ", ".join("{}={}".format(n, c)
                                     for n, c in zip(names, marker.calls)),
                           cost, "" if is_cluster else " Possible isolated call or phase error."))


def check_raw_snp_sheet(view, layout, end, states, palette, cores, markers,
                        counts, result, stats, cluster_bp, min_cluster):
    """Check assigned cores, then optimize uncertain gaps between full cores."""
    ws = view.ws
    sheet = ws.title
    names = layout.names
    positions = [m.position for m in markers]

    def region(lo, hi):
        return markers[bisect_left(positions, lo):bisect_right(positions, hi)]

    def track(i):
        return "{} {}".format(names[i//2], SIDES[i%2])

    def emit(message):
        result.notes.append("  {} {}".format(sheet, message))

    for core in cores:
        if not layout.first_col <= core.column <= end:
            raise ValueError("SNP map {} column {} is not a detected phase column".format(
                sheet, get_column_letter(core.column)))
    emit("raw SNPs: common={}, complete={}, missing/invalid={}, unmatched={}, "
         "multiallelic={}; tested only mapped regions.".format(
             counts["common"], len(markers), counts["missing"], counts["unmatched"],
             counts["multiallelic"]))
    if not markers:
        result.add("WARNING", "SNP_NO_DATA", sheet, "", "No complete common SNP calls.")
        return
    for core in cores:
        col = get_column_letter(core.column)
        state = raw_state(states, layout, core.column)
        rows = region(core.start, core.end)
        if not rows:
            result.add("WARNING", "SNP_NO_CORE_DATA", sheet, col,
                       "No complete SNPs at {:,}-{:,} bp.".format(core.start, core.end))
            continue
        if None in state:
            # A completion is fixed throughout the core, not chosen per SNP.
            choices = [(c,) if c is not None else tuple(sorted(palette.sides[SIDES[i%2]]))
                       for i, c in enumerate(state)]
            evaluated = []
            best = None
            for completion in product(*choices):
                costs = snp_costs(completion, rows)
                score = sum(costs)
                if best is None or score < best:
                    best, evaluated = score, [(completion, costs)]
                elif score == best:
                    evaluated.append((completion, costs))
            emit("{} core {:,}-{:,}: {} SNPs; incomplete assignment; {}/{} "
                 "best constant completions, minimum {} call changes (not confirmed).".format(
                     col, core.start, core.end, len(rows), len(evaluated),
                     2**state.count(None), best))
            for completion, _ in evaluated[:3]:
                emit("  possible: " + raw_state_text(completion, palette, names))
            stats.snp_partial += len(rows)
            if best:
                result.add("WARNING", "SNP_PARTIAL_CONFLICT", sheet, col,
                           "Even the best constant completion conflicts with {} or more "
                           "genotype calls; no particular completion or call is confirmed.".format(best))
            continue
        costs = snp_costs(state, rows)
        stats.snp_tests += len(rows)
        stats.snp_incompatible += sum(c > 0 for c in costs)
        stats.snp_call_changes += sum(costs)
        emit("{} core {:,}-{:,}: {} SNPs; {} incompatible; minimum {} call changes.".format(
            col, core.start, core.end, len(rows), sum(c > 0 for c in costs), sum(costs)))
        report_snp_conflicts(result, sheet, col, rows, costs, names, cluster_bp, min_cluster)

    for a, b in zip(cores, cores[1:]):
        loc = "{}->{}".format(get_column_letter(a.column), get_column_letter(b.column))
        if b.column != a.column + 1:
            emit("{} gap not tested: intervening unmapped columns.".format(loc))
            continue
        # Follow the ordinary checker convention for a deliberately ignored RP.
        if (IGNORE.fullmatch(clean(ws.cell(layout.rp_row, a.column).value)) or
                IGNORE.fullmatch(clean(ws.cell(layout.rp_row+1, a.column).value))):
            emit("{} gap not tested: ignored RP.".format(loc))
            continue
        x, y = raw_state(states, layout, a.column), raw_state(states, layout, b.column)
        if None in x or None in y:
            emit("{} gap not tested: both endpoint phases must be complete.".format(loc))
            continue
        changes = [i for i, (u, v) in enumerate(zip(x, y)) if u != v]
        if len(changes) > 2:
            emit("{} gap not tested: more than two changed haplotypes.".format(loc))
            continue
        rows = region(a.end+1, b.start-1)
        if not rows:
            emit("{} gap: no complete internal SNPs; crossover order unresolved.".format(loc))
            continue

        def interval(low, high):
            # Outer core coordinates bound the gap; not necessarily SNP calls.
            left = rows[low-1].position if low else a.end
            right = rows[high].position if high < len(rows) else b.start
            return "{:,}-{:,} bp".format(left, right)

        if len(changes) < 2:
            path = [x, y] if changes else [x]
            best_fit = fit_snp_path(path, rows)
            emit("{} gap: {} SNPs, minimum {} call changes.".format(
                loc, len(rows), best_fit.cost))
            if changes:
                emit("  {} RP range: {}".format(track(changes[0]),
                                                interval(*best_fit.cut_ranges[0])))
        else:
            # Direct transition is the collapsed/coincident null model.
            direct = fit_snp_path([x, y], rows)
            options = []
            for first, second in (changes, changes[::-1]):
                mid = list(x)
                mid[first] = y[first]
                mid = tuple(mid)
                fit = fit_snp_path([x, mid, y], rows)
                diagnostic = [m for index, (m, l, i, r) in enumerate(zip(
                    rows, snp_costs(x, rows), snp_costs(mid, rows), snp_costs(y, rows)))
                    if l and r and not i and fit.cuts[0] <= index < fit.cuts[1]]
                options.append((fit, first, second, mid, diagnostic))
            minimum = min(opt[0].cost for opt in options)
            winners = [opt for opt in options if opt[0].cost == minimum]
            emit("{} gap: {} SNPs; collapsed transition minimum {} call changes.".format(
                loc, len(rows), direct.cost))
            for fit, first, second, mid, diagnostic in options:
                emit("  {} then {}: minimum {} call changes; {} intermediate-only SNPs.".format(
                    track(first), track(second), fit.cost, len(diagnostic)))
                emit("    RP ranges: {} ; {}".format(
                    interval(*fit.cut_ranges[0]), interval(*fit.cut_ranges[1])))
                if fit.cost == minimum and fit.cost < direct.cost:
                    emit("    intermediate: " + raw_state_text(mid, palette, names))
                    for m in diagnostic:
                        emit("    {} {:,}: {}".format(m.rsid, m.position,
                            ", ".join("{}={}".format(n, c) for n, c in zip(names, m.calls))))
            if minimum < direct.cost:
                message = ("Two separated crossovers improve minimum call conflicts from "
                           "{} to {}. {}. Review RP markers; no cells changed.").format(
                    direct.cost, minimum,
                    "Preferred order: {} then {}".format(track(winners[0][1]),
                                                          track(winners[0][2]))
                    if len(winners) == 1 else "Both orders tie")
                result.add("WARNING", "SNP_SPLIT_RP", sheet, loc, message)
            else:
                emit("  No SNP evidence requiring separated events; order may be unresolved.")
            best_fit = winners[0][0]
            if len(winners) > 1:
                # Do not present a tied path as the unique location of a call error.
                emit("  One tied optimal fit used for counts; conflict locations may vary.")
        if best_fit.cost and any(lo != hi for lo, hi in best_fit.cut_ranges):
            emit("  Conflict locations refer to a representative optimal fit; other cuts may tie.")
        stats.snp_tests += len(rows)
        stats.snp_incompatible += sum(c > 0 for c in best_fit.marker_costs)
        stats.snp_call_changes += best_fit.cost
        report_snp_conflicts(result, sheet, loc, rows, best_fit.marker_costs,
                             names, cluster_bp, min_cluster)
    emit("raw SNP totals: {} scored, {} incompatible in selected fits, "
         "{} minimum call changes; {} SNPs in incomplete cores (separate).".format(
             stats.snp_tests, stats.snp_incompatible, stats.snp_call_changes, stats.snp_partial))
    emit("  {} complete chromosome SNPs not scored against complete phases (outside cores/gaps "
         "or incomplete mappings).".format(len(markers)-stats.snp_tests))


def check_workbook(path, *, name_col=None, first_col=None, rp_row=None,
                   first_sibling_row=None, siblings=None, stride=3,
                   check_images=True, digit_width=7.0, raw_snps=None, snp_map=None,
                   snp_cluster_bp=100000, snp_min_cluster=3):
    """Public entry point. Returns a CheckResult; does not print or write."""
    path = Path(path)
    if (raw_snps is None) != (snp_map is None):
        raise ValueError("raw_snps and snp_map must be supplied together")
    if snp_cluster_bp < 1 or snp_min_cluster < 2:
        raise ValueError("invalid SNP cluster settings")
    raw_map = load_snp_map(snp_map) if snp_map is not None else {}
    result = CheckResult()
    result.notes = ["VISUAL PHASING CONSISTENCY CHECK", "=" * 78,
                    "Workbook: {}".format(path),
                    "Read-only; RP markers refer to the right edge of each block.",
                    "Graphics: {}".format("enabled (advisory warnings)" if check_images else "disabled")]
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="wmf image format is not supported.*")
        wb = load_workbook(str(path), data_only=True, read_only=False)
    try:
        theme = theme_colors(wb)
        usable = []
        detected = []
        for ws in wb.worksheets:
            match = CHROMOSOME.fullmatch(ws.title.strip())
            if not match:
                continue
            chromosome = match.group(1).lower()
            if chromosome in ("x", "y", "mt", "23", "24", "25"):
                result.add("INFO", "NON_AUTOSOME_SKIPPED", ws.title, "",
                           "Autosomal four-color rules do not apply; X/Y/MT require a separate model.")
                continue
            if not chromosome.isdigit() or not 1 <= int(chromosome) <= 22:
                continue
            view = SheetView(ws, theme)
            layout = infer_layout(view, name_col, first_col, rp_row, first_sibling_row,
                                  siblings, stride)
            detected.append((view, layout))

        # Use the majority layout, rather than assuming the first sheet is
        # intact. A sheet with a deleted sibling name must not redefine N.
        def signature(item):
            return (item.name_col, item.first_col, item.rp_row, item.first_row,
                    item.stride, tuple(sorted(sibling_key(n) for n in item.names)))

        votes = Counter(signature(layout) for _, layout in detected if layout is not None)
        reference = None
        if votes:
            common = votes.most_common(1)[0][0]
            reference = next(layout for _, layout in detected
                             if layout is not None and signature(layout) == common)
            result.notes.append("Detected layout: name column {}, first block {}, RP row {}, "
                                "sibling rows: {}.".format(
                                    get_column_letter(reference.name_col),
                                    get_column_letter(reference.first_col),
                                    reference.rp_row, ", ".join("{} {}-{}".format(n, r, r+1)
                                        for n, _, r in reference.tracks[::2])))
        for view, layout in detected:
            ws = view.ws
            if reference is None:
                result.add("ERROR", "LAYOUT_NOT_FOUND", ws.title, "",
                           "Cannot identify sibling rows; use explicit layout options.")
                continue
            if layout is None:
                layout = reference
                result.add("WARNING", "LAYOUT_FALLBACK", ws.title, "",
                           "Names/layout incomplete; using inferred workbook layout.")
            elif set(map(sibling_key, layout.names)) != set(map(sibling_key, reference.names)):
                result.add("ERROR", "SIBLING_SET_MISMATCH", ws.title, "",
                           "Detected siblings {} differ from workbook siblings {}; "
                           "using the workbook layout.".format(layout.names, reference.names))
                layout = reference
            for name, _, row in layout.tracks[::2]:
                actual = clean(view.cell(row, layout.name_col).value)
                if sibling_key(actual) != sibling_key(name):
                    result.add("ERROR", "SIBLING_LABEL_MISMATCH", ws.title,
                               cell_address(layout.name_col, row),
                               "Expected {!r}; found {!r}.".format(name, actual))
            end = block_end(view, layout)
            if end is None:
                result.add("ERROR", "NO_PHASE_BLOCKS", ws.title, "", "No populated phase blocks found.")
                continue
            usable.append((view, layout, end))
        if not usable:
            result.add("ERROR", "NO_AUTOSOMES", "", "", "No readable autosomal phase sheets.")
            return result
        palette = infer_palette(usable, result)
        if palette is None:
            return result
        assert reference is not None
        if raw_map:
            available = {chromosome_number(view.ws.title) for view, _, _ in usable}
            missing = set(raw_map) - available
            if missing:
                raise ValueError("SNP map refers to unavailable phase sheets: {}".format(sorted(missing)))
            raw_markers, raw_counts, duplicates = load_raw_snp_triplets(
                raw_snps, reference.names, set(raw_map))
            result.notes.extend(["", "RAW SNP TRIPLET CONSISTENCY (physical cores and RP gaps)",
                "-" * 78, "Raw SNP workbook: {}".format(raw_snps),
                "Coordinate map: {} (inclusive cores; same genome build required)".format(snp_map),
                "Triplet order: {}".format(", ".join(reference.names)),
                "Duplicate SNP records: {}; contradictory duplicate calls excluded.".format(duplicates),
                "Counts are minimum incompatible calls, not probabilities or proven genotyping errors."])
        for view, layout, end in usable:
            stats = SheetStats(view.ws.title, blocks=end-layout.first_col+1)
            result.stats.append(stats)
            states = validate_assignments(view, layout, end, palette, result)
            check_boundaries(view, layout, end, states, result, stats)
            if check_images:
                check_pair_images(view, layout, end, states, result, stats, digit_width)
            chrom = chromosome_number(view.ws.title)
            if chrom in raw_map:
                # Align the raw triplet order to this sheet's sibling order.
                order = [list(map(sibling_key, reference.names)).index(sibling_key(n))
                         for n in layout.names]
                markers = [SNPMarker(m.rsid, m.position, tuple(m.calls[i] for i in order))
                           for m in raw_markers[chrom]]
                check_raw_snp_sheet(view, layout, end, states, palette, raw_map[chrom],
                                    markers, raw_counts[chrom], result, stats,
                                    snp_cluster_bp, snp_min_cluster)
        return result
    finally:
        wb.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter,
                                     epilog="Exit codes: 0=no errors; 1=inconsistencies (or warnings with "
                                            "--strict); 2=input/processing failure.")
    parser.add_argument("--input", required=True, type=Path, help="Visual Phaser XLSX workbook")
    parser.add_argument("--log", default=Path("check_result.log"), type=Path, help="UTF-8 output log")
    parser.add_argument("--no-images", action="store_true", help="Skip the embedded chart comparison")
    parser.add_argument("--strict", action="store_true", help="Exit 1 on warnings as well as errors")
    parser.add_argument("--name-column", type=colnum, help="Sibling name column (e.g. G or I)")
    parser.add_argument("--first-segment-column", type=colnum, help="First phase block column (e.g. H)")
    parser.add_argument("--rp-row", type=int, help="Row containing RP labels (e.g. 9)")
    parser.add_argument("--first-sibling-row", type=int, help="First sibling's maternal row (e.g. 11)")
    parser.add_argument("--siblings", type=int, help="Expected number of siblings")
    parser.add_argument("--stride", type=int, default=3, help="Rows per sibling including spacer")
    parser.add_argument("--digit-width", type=float, default=7.0,
                        help="Excel column width unit in pixels for chart comparison")
    parser.add_argument("--raw-snps", type=Path, help="Raw genotype XLSX, one tab per sibling")
    parser.add_argument("--snp-map", type=Path, help="CSV with chromosome,column,start_bp,end_bp")
    parser.add_argument("--snp-cluster-bp", type=int, default=100000,
                        help="Maximum gap between successive conflicting SNPs in a cluster")
    parser.add_argument("--snp-min-cluster", type=int, default=3,
                        help="Minimum conflicting SNPs in a cluster for an error")
    args = parser.parse_args(argv)
    if bool(args.raw_snps) != bool(args.snp_map):
        parser.error("--raw-snps and --snp-map must be supplied together")
    if args.snp_cluster_bp < 1 or args.snp_min_cluster < 2:
        parser.error("invalid SNP cluster settings")
    if any(args.log.resolve() == p.resolve() for p in (args.raw_snps, args.snp_map) if p):
        parser.error("--log must not overwrite raw SNP input or map")
    if args.input.resolve() == args.log.resolve():
        parser.error("--log must not overwrite --input")
    if (args.stride < 2 or args.digit_width <= 0 or
            any(v is not None and v < 1 for v in (args.rp_row, args.first_sibling_row, args.siblings))):
        parser.error("invalid layout option")
    try:
        result = check_workbook(
            args.input, name_col=args.name_column, first_col=args.first_segment_column,
            rp_row=args.rp_row, first_sibling_row=args.first_sibling_row,
            siblings=args.siblings, stride=args.stride, check_images=not args.no_images,
            digit_width=args.digit_width, raw_snps=args.raw_snps, snp_map=args.snp_map,
            snp_cluster_bp=args.snp_cluster_bp, snp_min_cluster=args.snp_min_cluster)
        lines = list(result.lines())
        exit_code = int(bool(result.errors or (args.strict and result.warnings)))
    except Exception as exc:
        lines = ["ERROR: {}: {}".format(type(exc).__name__, exc)]
        exit_code = 2
    report = "\n".join(lines) + "\n"
    try:
        with args.log.open("w", encoding="utf-8", newline="\n") as stream:
            stream.write(report)
    except OSError as exc:
        print("Cannot write log: {}".format(exc), file=sys.stderr)
        exit_code = 2
    try:
        sys.stdout.write(report)
    except UnicodeEncodeError:
        # Windows consoles with older codepages.
        sys.stdout.write(report.encode(sys.stdout.encoding or "ascii", "backslashreplace")
                         .decode(sys.stdout.encoding or "ascii"))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
