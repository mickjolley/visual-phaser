"""Regression tests for optional raw SNP mode (standard-library unittest)."""
import itertools
import random
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import PatternFill

from tools.visual_phasing_checker import (
    SNPMarker, check_workbook, fit_snp_path, genotype, load_raw_snp_triplets,
    load_snp_map, snp_costs, Layout, RPWindow, PairSegment, PairTables,
    align_rp_windows, make_table_snp_map, check_open_workbook,
)

BEFORE = tuple("BK" "WK" "WS")
RAY_FIRST = tuple("BK" "WK" "BS")
TOM_FIRST = tuple("BK" "BK" "WS")
AFTER = tuple("BK" "BK" "BS")


def marker(i, calls):
    return SNPMarker("rs{}".format(i), i, tuple(calls))


def raw_book(path, rows):
    wb = Workbook()
    wb.remove(wb.worksheets[0])
    for i, name in enumerate(("Diane", "Tom", "Ray")):
        sheet = wb.create_sheet(name)
        sheet.append(["rsid", "chromosome", "position", "result"])
        for m in rows:
            sheet.append([m.rsid, 19, m.position, m.calls[i]])
    wb.save(path)


class SNPTests(unittest.TestCase):
    def test_three_way_conflict_without_opposite_homozygotes(self):
        data = [marker(100, ("CC", "CT", "CC"))]
        self.assertEqual(snp_costs(BEFORE, data), [1])
        self.assertEqual(snp_costs(AFTER, data), [1])
        self.assertEqual(snp_costs(TOM_FIRST, data), [1])
        self.assertEqual(snp_costs(RAY_FIRST, data), [0])

    def test_different_crossover_orders(self):
        data = [marker(i, ("CC", "CT", "CC")) for i in range(10)]
        self.assertEqual(fit_snp_path([BEFORE, AFTER], data).cost, 10)
        self.assertEqual(fit_snp_path([BEFORE, TOM_FIRST, AFTER], data).cost, 10)
        fit = fit_snp_path([BEFORE, RAY_FIRST, AFTER], data)
        self.assertEqual(fit.cost, 0)
        self.assertEqual(fit.cut_ranges, [(0, 0), (10, 10)])

    def test_linear_fit_against_brute_force(self):
        rng = random.Random(19)
        for n in range(8):
            for _ in range(20):
                # Pairs of rsids at the same position must not be split.
                rows = [marker(i // 2, tuple(rng.choice(("AA", "AG", "GG"))
                                           for _ in range(3))) for i in range(n)]
                allowed = [0] + [i for i in range(1, n)
                                 if rows[i-1].position != rows[i].position]
                if n:
                    allowed.append(n)
                for states in ([BEFORE], [BEFORE, AFTER],
                               [BEFORE, RAY_FIRST, AFTER], [BEFORE, TOM_FIRST, AFTER]):
                    costs = [snp_costs(s, rows) for s in states]
                    candidates = []
                    for cuts in itertools.combinations_with_replacement(allowed, len(states)-1):
                        edges = (0,) + cuts + (n,)
                        score = sum(sum(c[a:b]) for c, a, b in
                                    zip(costs, edges, edges[1:]))
                        candidates.append((score, cuts))
                    best = min(c[0] for c in candidates)
                    winners = [c[1] for c in candidates if c[0] == best]
                    fit = fit_snp_path(states, rows)
                    self.assertEqual(fit.cost, best)
                    self.assertIn(tuple(fit.cuts), winners)
                    self.assertEqual(sum(fit.marker_costs), best)
                    self.assertEqual(fit.cut_ranges, [
                        (min(x[i] for x in winners), max(x[i] for x in winners))
                        for i in range(len(states)-1)])

    def test_raw_parser(self):
        self.assertEqual(genotype("T/C"), "CT")
        self.assertIsNone(genotype("--"))
        self.assertIsNone(genotype("I/D"))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"raw.xlsx"
            rows = [marker(100, ("CC", "CT", "CC")),
                    marker(101, ("CC", "--", "CC")),
                    marker(102, ("AA", "AC", "GG")),
                    marker(103, ("AA", "AA", "AA")),
                    marker(103, ("AA", "AG", "AA"))]
            raw_book(path, rows)
            data, counts, duplicates = load_raw_snp_triplets(
                path, ["Diane", "Tom", "Ray"], {19})
            self.assertEqual(len(data[19]), 1)
            self.assertEqual(counts[19]["missing"], 2)
            self.assertEqual(counts[19]["multiallelic"], 1)
            self.assertEqual(duplicates, 3)

    def test_invalid_map(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"map.csv"
            path.write_text("chromosome,column,start_bp,end_bp\n19,H,10,20\n19,I,20,30\n")
            with self.assertRaises(ValueError):
                load_snp_map(path)

    def test_workbook_integration(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            wb = Workbook()
            ws = wb.worksheets[0]
            ws.title = "Chr19"
            for i, name in enumerate(("Diane", "Tom", "Ray")):
                ws.cell(11+3*i, 7, name)
            for i, pair in enumerate(("Diane-Tom", "Diane-Ray", "Tom-Ray")):
                ws.cell(3+2*i, 7, pair)
            palette = {"B": ("Billson", "7030A0"), "W": ("Whalen", "92D050"),
                       "K": ("Koran", "0070C0"), "S": ("Schumacher", "ED7D31")}
            for col, state in ((8, BEFORE), (9, AFTER)):
                for r, label in zip((11, 12, 14, 15, 17, 18), state):
                    value, color = palette[label]
                    cell = ws.cell(r, col, value)
                    cell.fill = PatternFill("solid", fgColor=color)
            ws["H9"] = "Ray/Tom"
            phase = path/"phase.xlsx"
            wb.save(phase)
            raw = path/"raw.xlsx"
            raw_book(raw, [marker(100, ("AA", "AG", "GG"))] +
                     [marker(i, ("CC", "CT", "CC")) for i in range(110, 118)] +
                     [marker(200, ("CC", "CC", "CT")),
                      marker(201, ("CC", "CC", "AA"))])
            mapping = path/"cores.csv"
            mapping.write_text("chromosome,column,start_bp,end_bp\n19,H,100,100\n19,I,200,201\n")
            result = check_workbook(phase, check_images=False, raw_snps=raw, snp_map=mapping)
            self.assertEqual(result.stats[0].snp_tests, 11)
            self.assertEqual(result.stats[0].snp_incompatible, 1)
            self.assertEqual(result.errors, 0)
            self.assertTrue(any(i.code == "SNP_SPLIT_RP" and "Ray maternal then Tom maternal"
                                in i.message for i in result.issues))
            self.assertTrue(any(i.code == "SNP_INCOMPATIBLE" and "rs201" in i.message
                                for i in result.issues))
            normal = check_workbook(phase, check_images=False)
            self.assertEqual(normal.stats[0].snp_tests, 0)
            self.assertFalse(any(i.code.startswith("SNP_") for i in normal.issues))


class MarkerRankAlignmentTests(unittest.TestCase):
    """Non-linear main-branch VP workbooks: widths follow marker rank."""

    def setUp(self):
        self.wb = Workbook()
        self.ws = self.wb.worksheets[0]
        self.ws.title = "Chr6"
        self.layout = Layout(7, 8, 9, ["Diane", "Tom", "Ray"], 11, 3)
        for col, width in zip("HIJ", (60, 20, 20)):
            self.ws.column_dimensions[col].width = width
        for col in "HI":
            self.ws[col + "9"] = "Ray"
        self.lo, self.hi = 1000000, 101000000
        self.positions = ([1000000 + 300000 * i for i in range(60)]
                          + [21000000 + 2000000 * i for i in range(20)]
                          + [61000000 + 2000000 * i for i in range(20)]
                          + [101000000])
        self.pairs = frozenset({("Diane", "Ray"), ("Tom", "Ray")})
        self.candidates = [RPWindow(p, p, self.pairs)
                           for p in (21000000, 61000000, 81000000)]

    def tearDown(self):
        self.wb.close()

    def test_nonuniform_snp_density_changes_endpoint_selection(self):
        legacy, _, physical_error = align_rp_windows(
            self.ws, self.layout, 10, self.candidates, self.lo, self.hi)
        chosen, windows, rank_error = align_rp_windows(
            self.ws, self.layout, 10, self.candidates, self.lo, self.hi,
            marker_positions=self.positions)
        self.assertEqual(legacy, [1, 2])
        self.assertEqual(chosen, [0, 1])
        self.assertEqual([w.start for w in windows], [21000000, 61000000])
        assert rank_error is not None and physical_error is not None
        self.assertLess(rank_error, 0.01)
        self.assertLess(rank_error, physical_error + 0.01)
        # The wrong physical alignment can have a very small residual too:
        # the expected selected positions, not just the score, are the oracle.

    def test_partial_raw_file_does_not_stretch_to_whole_chromosome(self):
        full = ("Diane", "Tom")
        dr, tr = ("Diane", "Ray"), ("Tom", "Ray")
        tables = PairTables(segments=[
            PairSegment(full, "MATCH", 6, self.lo, self.hi, 100, 20.0),
            PairSegment(dr, "FIR", 6, self.lo, 21000000, 60, 10.0),
            PairSegment(tr, "FIR", 6, 61000000, 81000000, 10, 2.0),
        ])
        partial = self.positions[40:75]
        fallback = make_table_snp_map(
            self.ws, self.layout, 10, tables, marker_positions=partial)
        self.assertEqual(fallback.alignment_axis, "physical fallback")
        self.assertTrue(fallback.requires_review)
        self.assertTrue(any("do not span" in n for n in fallback.notes))
        forced = make_table_snp_map(
            self.ws, self.layout, 10, tables,
            marker_positions=partial, rp_axis="snp-rank")
        self.assertFalse(forced.cores)
        self.assertIn("required but unavailable", forced.problem)
        physical = make_table_snp_map(
            self.ws, self.layout, 10, tables,
            marker_positions=self.positions, rp_axis="physical")
        self.assertEqual(physical.alignment_axis, "physical (explicit)")
        rank = make_table_snp_map(
            self.ws, self.layout, 10, tables, marker_positions=self.positions)
        self.assertEqual(rank.alignment_axis, "SNP rank")
        self.assertEqual([w.start for w in rank.windows], [21000000, 61000000])

    def test_narrow_phase_block_survives_endpoint_grouping(self):
        for col, width in zip("HIJK", (50, 1, 29, 20)):
            self.ws.column_dimensions[col].width = width
        for col in "HIJ":
            self.ws[col + "9"] = "Ray"
        first, second, third = 51000000, 51120000, 81000000
        dt, dr, tr = ("Diane", "Tom"), ("Diane", "Ray"), ("Tom", "Ray")
        tables = PairTables(segments=[
            PairSegment(dt, "MATCH", 6, self.lo, self.hi, 1000, 20.0),
            PairSegment(dt, "FIR", 6, self.lo, 41000000, 400, 8.0),
            PairSegment(dr, "FIR", 6, self.lo, first, 500, 10.0),
            PairSegment(tr, "FIR", 6, second, third, 290, 6.0),
        ])
        positions = []
        for start, end, n in ((self.lo, first, 500),
                              (first, second, 10),
                              (second, third, 290),
                              (third, self.hi, 200)):
            positions.extend(start + (end-start)*k//n for k in range(n))
        positions.append(self.hi)
        result = make_table_snp_map(
            self.ws, self.layout, 11, tables, marker_positions=positions)
        self.assertEqual(result.alignment_axis, "SNP rank")
        self.assertEqual([w.start for w in result.windows], [first, second, third])
        self.assertTrue(any("Reduced endpoint grouping" in n for n in result.notes))
        self.assertEqual(len(result.cores), 4)
        short = result.cores[1]
        self.assertEqual(short.column, 9)
        self.assertGreater(short.end-short.start, 60000)

    def test_check_open_workbook_uses_raw_rank_without_manual_map(self):
        for i, name in enumerate(self.layout.names):
            self.ws.cell(11 + 3*i, 7, name)
        for i, pair in enumerate(("Diane-Tom", "Diane-Ray", "Tom-Ray")):
            self.ws.cell(3 + 2*i, 7, pair)
        for col in range(8, 11):
            for row in (11, 12, 14, 15, 17, 18):
                self.ws.cell(row, col, "unassigned").fill = PatternFill(
                    "solid", fgColor="FF008000" if row in (11, 14, 17) else "FFFF0000")
        self.ws["J9"] = None
        for row, title, lo, hi in (
            (2, "Diane-Tom", self.lo, self.hi),
            (7, "Diane-Ray FIR Table", self.lo, 21000000),
            (12, "Tom-Ray FIR Table", 61000000, 81000000),
        ):
            self.ws.cell(row, 2, title)
            for col, value in enumerate(("Chromosome", "Start Mb", "Finish Mb", "No. SNPs", "Length (cM)"), 2):
                self.ws.cell(row+1, col, value)
            for col, value in enumerate((6, lo, hi, 100, 5.0), 2):
                self.ws.cell(row+2, col, value)
        raw = {name: [("rs{}".format(i), 6, pos, "AA")
                      for i, pos in enumerate(self.positions)]
               for name in self.layout.names}
        result = check_open_workbook(
            self.wb, raw_genotypes=raw, phase_assigned=False,
            name_col=7, first_col=8, rp_row=9, first_sibling_row=11,
            siblings=3)
        self.assertTrue(any("Chr6 RP alignment axis: SNP rank" in n for n in result.notes),
                        str(result.notes))
        self.assertEqual(len(result.snp_maps[6]), 3)
        self.assertLess(result.snp_maps[6][0].end, 21000000)
        self.assertGreater(result.snp_maps[6][1].start, 21000000)
        self.assertLess(result.snp_maps[6][1].end, 61000000)


if __name__ == "__main__":
    unittest.main()
