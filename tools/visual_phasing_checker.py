#!/usr/bin/env python3
"""Read-only Visual Phaser XLSX consistency checker (Python 3.8+).

Usage:
    python visual_phasing_checker.py --input "siblings 6(1).xlsx"
    python visual_phasing_checker.py --input workbook.xlsx --log check_result.log
    python visual_phasing_checker.py --input workbook.xlsx --no-images

Dependencies: openpyxl, Pillow (Pillow is needed for the optional raster check).
    python -m pip install openpyxl pillow

The conventional layout has one column per phase block, one RP row just
above the assignments, and two haplotypes per sibling (maternal, paternal),
with one spacer row. An RP belongs to the RIGHT edge of its cell. The name
column and number of siblings are inferred, not fixed at three. Use the
layout options if a hand-edited workbook cannot be auto-detected.

This checks the workbook's internal consistency, not raw SNP calls. It
does not repair, save, or otherwise modify the workbook. Chromosome X is
not tested using autosomal rules. See --help for options and exit codes.
"""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path
import colorsys
import io
import math
import re
import sys
import warnings
import xml.etree.ElementTree as ET
from typing import Dict, List, Optional, Tuple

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
        line = [picture.getpixel((x, y)) for x in range(width)]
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


def check_workbook(path, *, name_col=None, first_col=None, rp_row=None,
                   first_sibling_row=None, siblings=None, stride=3,
                   check_images=True, digit_width=7.0):
    """Public entry point. Returns a CheckResult; does not print or write."""
    path = Path(path)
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
        for view, layout, end in usable:
            stats = SheetStats(view.ws.title, blocks=end-layout.first_col+1)
            result.stats.append(stats)
            states = validate_assignments(view, layout, end, palette, result)
            check_boundaries(view, layout, end, states, result, stats)
            if check_images:
                check_pair_images(view, layout, end, states, result, stats, digit_width)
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
    parser.add_argument("--no-images", action="store_true", help="Only check RP and assignment cells")
    parser.add_argument("--strict", action="store_true", help="Exit 1 on warnings as well as errors")
    parser.add_argument("--name-column", type=colnum, help="Sibling name column (e.g. G or I)")
    parser.add_argument("--first-segment-column", type=colnum, help="First phase block column (e.g. H)")
    parser.add_argument("--rp-row", type=int, help="Row containing RP labels (e.g. 9)")
    parser.add_argument("--first-sibling-row", type=int, help="First sibling's maternal row (e.g. 11)")
    parser.add_argument("--siblings", type=int, help="Expected number of siblings")
    parser.add_argument("--stride", type=int, default=3, help="Rows per sibling including spacer")
    parser.add_argument("--digit-width", type=float, default=7.0,
                        help="Excel column width unit in pixels for chart comparison")
    args = parser.parse_args(argv)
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
            digit_width=args.digit_width)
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
