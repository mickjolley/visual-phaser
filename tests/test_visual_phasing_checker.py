"""Regression tests for optional raw SNP mode (standard-library unittest)."""
import itertools
import random
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import PatternFill

from visual_phasing_checker import (
    SNPMarker, check_workbook, fit_snp_path, genotype, load_raw_snp_triplets,
    load_snp_map, snp_costs,
)

BEFORE = tuple("BK" "WK" "WS")
RAY_FIRST = tuple("BK" "WK" "BS")
TOM_FIRST = tuple("BK" "BK" "WS")
AFTER = tuple("BK" "BK" "BS")


def marker(i, calls):
    return SNPMarker("rs{}".format(i), i, tuple(calls))


def raw_book(path, rows):
    wb = Workbook()
    wb.remove(wb.active)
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
            ws = wb.active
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


if __name__ == "__main__":
    unittest.main()
