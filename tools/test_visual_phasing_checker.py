"""Regression tests for optional raw SNP mode (standard-library unittest)."""
import itertools
import random
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import PatternFill

from visual_phasing_checker import (
    SNPCore, SNPMarker, check_workbook, check_open_workbook, fit_snp_path, genotype, load_raw_snp_triplets,
    read_pairwise_segments, numeric_rp_windows, write_snp_map, build_raw_snp_triplets,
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


class NumericTableTests(unittest.TestCase):
    def make_book(self, assigned=True):
        wb = Workbook()
        ws = wb.worksheets[0]
        ws.title = "Chr19"
        names = ("Diane", "Tom", "Ray")
        for i, name in enumerate(names):
            ws.cell(11+3*i, 7, name)
        for i, pair in enumerate(("Diane-Tom", "Diane-Ray", "Tom-Ray")):
            ws.cell(3+2*i, 7, pair)
        for col,state in ((8, BEFORE),(9, AFTER)):
            for r,label in zip((11,12,14,15,17,18),state):
                colors = {"B": ("Billson", "7030A0"), "W": ("Whalen", "92D050"),
                          "K": ("Koran", "0070C0"), "S": ("Schumacher", "ED7D31")}
                name,color = colors[label]
                if assigned:
                    ws.cell(r,col,name)
                ws.cell(r,col).fill = PatternFill("solid", fgColor=color if assigned else
                                                 ("FF00FF" if r in (11,14,17) else "98FF00"))
        ws["H9"] = "Ray/Tom"
        def table(row,title,spans):
            ws.cell(row,2,title)
            for c,h in enumerate(("Chromosome","Start","Finish","SNPs","cM"),2):
                ws.cell(row+1,c,h)
            for r,(a,b) in enumerate(spans,row+2):
                for c,v in enumerate((19,a,b,50,2.0),2):
                    ws.cell(r,c,v)
        table(1,"Diane-Tom",[(100,300)])
        table(5,"Diane-Tom FIR Table",[(200,300)])
        table(9,"Diane-Ray",[(200,300)])
        table(13,"Ray-Tom",[(100,300)])
        table(17,"Ray-Cousin",[(150,160)])
        return wb, names

    def test_automatic_map_and_cousin_exclusion(self):
        wb,names = self.make_book()
        tables = read_pairwise_segments(wb.worksheets[0],names)
        self.assertEqual(len(tables.segments),4)
        self.assertEqual(len(numeric_rp_windows(tables,0,0)[2]),1)
        result = check_open_workbook(wb,rp_group_bp=0,segment_join_bp=0,rp_pad_bp=10)
        self.assertEqual(result.snp_maps[19],[SNPCore(19,8,100,189),SNPCore(19,9,211,300)])
        self.assertGreater(result.stats[0].table_tests,0)
        with tempfile.TemporaryDirectory() as tmp:
            map_path = Path(tmp)/"auto.csv"
            write_snp_map(map_path,result.snp_maps)
            self.assertEqual(load_snp_map(map_path),result.snp_maps)
            # In-memory exact map override works, and checker leaves phase cells.
            manual = {19:[SNPCore(19,8,110,180),SNPCore(19,9,220,280)]}
            result = check_open_workbook(wb,snp_map=manual)
            self.assertEqual(result.snp_maps,manual)
            self.assertEqual(wb.worksheets[0]["H11"].value,"Billson")
            wb.save(Path(tmp)/"after_check.xlsx")

    def test_unphased_in_memory_snp_checks(self):
        wb,names = self.make_book(assigned=False)
        calls = ("AA","GG","AA")
        raw = {name:[("rs280",19,280,calls[i])] for i,name in enumerate(names)}
        result = check_open_workbook(wb,phase_assigned=False, raw_genotypes=raw,
                                     rp_group_bp=0,segment_join_bp=0,rp_pad_bp=0)
        self.assertEqual(result.stats[0].snp_tests,1)
        self.assertEqual(result.stats[0].snp_incompatible,1)
        self.assertEqual(result.errors,0)
        self.assertTrue(any(issue.code=="SNP_INCOMPATIBLE" for issue in result.issues))
        self.assertIsNone(wb.worksheets[0]["H11"].value)

    def test_insufficient_endpoint_candidates(self):
        wb,names = self.make_book()
        # Endpoint grouping cannot arbitrarily drop a real boundary if
        # there are insufficient candidates: the map must remain unavailable.
        ws = wb.worksheets[0]
        for col in (10,11,12,13,14,15):
            for r in (11,12,14,15,17,18):
                ws.cell(r,col).fill = PatternFill("solid",fgColor="7030A0")
        result = check_open_workbook(wb,phase_assigned=False,rp_group_bp=0,
                                     segment_join_bp=0,rp_pad_bp=0)
        self.assertNotIn(19,result.snp_maps)
        self.assertTrue(any(i.code=="TABLE_MAP_UNAVAILABLE" for i in result.issues))

    def test_in_memory_raw_equivalent(self):
        names=("Diane","Tom","Ray")
        rows = [marker(100, ("CC","CT","CC")),marker(101, ("CC","--","CC"))]
        records = {name:[(m.rsid,19,m.position,m.calls[i]) for m in rows]
                   for i,name in enumerate(names)}
        actual = build_raw_snp_triplets(records,names,{19})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"raw.xlsx"
            raw_book(path,rows)
            self.assertEqual(actual,load_raw_snp_triplets(path,names,{19}))


if __name__ == "__main__":
    unittest.main()
