"""Known cousin constraints using saved VP tables and actual VP raw scanner."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from openpyxl import Workbook
from tools.visual_phasing_checker import (
    check_open_workbook, read_pairwise_segments, build_raw_snp_triplets,
)
from tools.vp_checker_inputs import load_engine, load_genotypes
from test_workbook_refinement import make_book, MAPPING


def isolated_book():
    wb = make_book(ambiguous=True)
    ws = wb["Chr19"]
    for row in ws.iter_rows(min_row=1, max_row=3, min_col=2, max_col=6):
        for c in row:
            c.value = None
    return wb


def add_table(ws, sibling, cousin, start=2000000, finish=6000000,
              cm=14.0, snps=350, *, fir=False):
    row = ws.max_row + 2
    ws.cell(row, 2, cousin + "-" + sibling + (" FIR Table" if fir else ""))
    for col,value in enumerate(("Chromosome","Start Mb","Finish Mb","No. SNPs","Length (cM)"),2):
        ws.cell(row+1,col,value)
    for col,value in enumerate((19,start,finish,snps,cm),2):
        ws.cell(row+2,col,value)


def analyze(wb, constraints, **kwargs):
    kwargs.setdefault("refinement_transition_mode","fixed")
    return check_open_workbook(wb, snp_map=MAPPING, refine=True,
                               cousin_constraints=constraints, **kwargs)


class CousinTests(unittest.TestCase):
    def test_saved_table_single_gp_fills_only_correct_track(self):
        wb = isolated_book()
        ws = wb["Chr19"]
        add_table(ws, "Ray", "Known")
        add_table(ws, "Ray", "Known", fir=True) # not a second vote
        add_table(ws, "Tom", "Unknown") # no relationship supplied
        self.assertEqual(read_pairwise_segments(ws, ["Diane","Tom","Ray"]).segments, [])
        result = analyze(wb, {"known": "Schumacher (annotation)"})
        self.assertEqual([(f.address,f.label) for f in result.refinement_edits],
                         [("I18","Schumacher")])
        self.assertEqual(len(result.cousin_evidence[19][9]), 1)
        wb.close()

    def test_gp_couple_is_or_not_two_constraints(self):
        wb = isolated_book()
        add_table(wb["Chr19"], "Ray", "Known")
        result = analyze(wb, {"Known": ["Schumacher","Koran"]})
        self.assertFalse(result.refinement_edits)
        wb.close()

    def test_absence_short_and_partial_matches_are_not_fill_evidence(self):
        wb = isolated_book()
        ws = wb["Chr19"]
        add_table(ws, "Ray", "TooShort", cm=1.1, snps=75)
        add_table(ws, "Diane", "Partial", start=2000000, finish=4000000)
        result = analyze(wb, {"TooShort":"Schumacher","Partial":"Schumacher",
                              "Missing":"Schumacher"})
        self.assertFalse(result.refinement_edits)
        self.assertTrue(any(i.code=="COUSIN_PARTIAL_CORE" for i in result.issues))
        wb.close()

    def test_partial_positive_is_retained_at_exact_coordinates(self):
        wb = isolated_book()
        add_table(wb["Chr19"], "Ray", "Known", start=3500000, finish=4500000)
        result = analyze(wb, {"Known": "Schumacher"})
        match, = result.cousin_evidence[19][9]
        self.assertEqual((match.start,match.end),(3500000,4500000))
        self.assertAlmostEqual(match.fraction,1000001/4000001)
        self.assertFalse(result.refinement_edits)
        self.assertFalse(any(i.code=="REFINE_COUSIN_RP_CANDIDATE" for i in result.issues))
        wb.close()

    def test_same_cousin_relative_only_in_intersection(self):
        wb = isolated_book()
        ws = wb["Chr19"]
        add_table(ws, "Ray", "Shared", start=2000000, finish=4000000)
        add_table(ws, "Tom", "Shared", start=3000000, finish=5500000)
        add_table(ws, "Diane", "Shared", start=4500000, finish=6000000)
        result = analyze(wb, {"Shared":["Schumacher","Koran"]})
        rows = result.cousin_relative_evidence[19][9]
        self.assertEqual({(m.pair,m.side,m.start,m.end) for m in rows},
                         {(("Ray","Tom"),"paternal",3000000,4000000),
                          (("Diane","Tom"),"paternal",4500000,5500000)})
        self.assertFalse(result.refinement_edits)
        wb.close()

    def test_relative_mismatch_reported_without_overwriting_black_font(self):
        wb = make_book()
        ws = wb["Chr19"]
        add_table(ws, "Ray", "Shared")
        add_table(ws, "Tom", "Shared")
        result = analyze(wb, {"Shared":["Schumacher","Koran"]})
        self.assertTrue(any(i.code=="COUSIN_RELATIVE_MISMATCH" for i in result.issues))
        self.assertEqual(ws["I18"].value,"Koran")
        self.assertEqual(ws["I15"].value,"Schumacher")
        self.assertFalse(any(f.address in ("I15","I18") for f in result.refinement_edits))
        wb.close()

    def test_relative_disabled_or_mixed_parental_side(self):
        wb = isolated_book()
        ws = wb["Chr19"]
        for name in ("Ray","Tom"):
            add_table(ws, name, "Shared")
        for spec in (["Whalen","Schumacher"],
                     {"grandparents":["Schumacher","Koran"],"relative":False}):
            result = analyze(wb, {"Shared":spec})
            self.assertFalse(result.cousin_relative_evidence[19])
        wb.close()

    def test_relative_requires_corroborating_evidence_for_whole_core_fill(self):
        from openpyxl.styles import Font, PatternFill
        from test_workbook_refinement import COLORS
        wb = isolated_book()
        ws = wb["Chr19"]
        ws["I15"].value = "Schumacher"
        ws["I15"].fill = PatternFill("solid",fgColor=COLORS["Schumacher"])
        ws["I15"].font = Font(color="FF000000")
        for name in ("Ray","Tom"):
            add_table(ws, name, "Shared")
        result = analyze(wb, {"Shared":["Schumacher","Koran"]})
        self.assertFalse(result.refinement_edits)
        # A sibling FIR independently constrains Ray and Diane to the
        # same paternal and maternal colors, but does not name the GP.
        add_table(ws, "Ray", "Diane", fir=True)
        off = analyze(wb, {"Shared":{"grandparents":["Schumacher","Koran"],"relative":False}})
        on = analyze(wb, {"Shared":["Schumacher","Koran"]})
        self.assertFalse(any(f.address=="I18" for f in off.refinement_edits))
        self.assertIn(("I18","Schumacher"),[(f.address,f.label) for f in on.refinement_edits])
        wb.close()

    def test_interval_override_is_intersected_with_actual_match(self):
        wb = isolated_book()
        ws = wb["Chr19"]
        add_table(ws, "Ray", "Niece", start=2500000, finish=5000000)
        add_table(ws, "Tom", "Niece", start=2500000, finish=5000000)
        result = analyze(wb, {"Niece":{
            "grandparents":["Whalen","Billson","Koran","Schumacher"],
            "intervals":[{"chromosome":19,"start_bp":2000000,"end_bp":3500000,
                          "grandparents":"Schumacher","sibling":"Ray"}]}})
        rows = result.cousin_evidence[19][9]
        ray = [m for m in rows if m.sibling=="Ray"]
        self.assertEqual([(m.start,m.end,len(m.colors)) for m in ray],
                         [(2500000,3500000,1),(3500001,5000000,4)])
        self.assertFalse(result.cousin_relative_evidence[19])
        self.assertFalse(result.refinement_edits)
        wb.close()

    def test_conflicting_nonoverlapping_intervals_flag_internal_switch(self):
        wb = isolated_book()
        ws = wb["Chr19"]
        add_table(ws, "Ray", "A", start=2000000, finish=3999999)
        add_table(ws, "Ray", "B", start=4000000, finish=6000000)
        result = analyze(wb, {"A":"Schumacher","B":"Koran"})
        self.assertFalse(result.refinement_edits)
        warnings=[i for i in result.issues if i.code=="REFINE_COUSIN_RP_CANDIDATE"]
        self.assertEqual(len(warnings),1)
        self.assertIn("Ray paternal",warnings[0].message)
        self.assertEqual(ws["I9"].value,None)
        wb.close()

    def test_internal_interval_bherer_prior(self):
        wb = isolated_book()
        ws = wb["Chr19"]
        add_table(ws, "Ray", "A", start=2000000, finish=3999999)
        add_table(ws, "Ray", "B", start=4000000, finish=6000000)
        result = analyze(wb, {"A":"Schumacher","B":"Koran"},
                         refinement_transition_mode="bherer_sex_specific")
        self.assertTrue(any("map-weighted boundaries=1" in n for n in result.notes))
        self.assertTrue(any(i.code=="REFINE_COUSIN_RP_CANDIDATE" for i in result.issues))
        self.assertFalse(result.refinement_edits)
        wb.close()

    def test_invalid_interval_overrides_rejected(self):
        wb = isolated_book()
        for entries in (
            [{"chromosome":19,"start_bp":200,"end_bp":100,"grandparents":"Koran"}],
            [{"chromosome":19,"start_bp":100,"end_bp":200,"grandparents":"Whalen"}],
            [{"chromosome":19,"start_bp":100,"end_bp":200,"grandparents":"Koran"},
             {"chromosome":19,"start_bp":150,"end_bp":250,"grandparents":"Schumacher"}],
        ):
            with self.assertRaises(ValueError):
                analyze(wb, {"Known":{"grandparents":["Schumacher","Koran"],"intervals":entries}})
        wb.close()

    def test_two_conflicting_cousins_do_not_fill(self):
        wb = isolated_book()
        ws = wb["Chr19"]
        add_table(ws, "Ray", "A")
        add_table(ws, "Ray", "B")
        result = analyze(wb, {"A":"Schumacher","B":"Koran"})
        self.assertFalse(result.refinement_edits)
        wb.close()

    def test_existing_black_assignment_not_overwritten(self):
        wb = make_book()
        ws = wb["Chr19"]
        add_table(ws, "Ray", "Known")
        result = analyze(wb, {"Known":"Schumacher"})
        self.assertTrue(any(i.code=="COUSIN_ASSIGNMENT_MISMATCH" for i in result.issues))
        self.assertFalse(any(f.address=="I18" for f in result.refinement_edits))
        self.assertEqual(ws["I18"].value, "Koran")
        wb.close()

    def test_unknown_grandparent_fails_explicitly(self):
        wb = isolated_book()
        with self.assertRaisesRegex(ValueError, "unknown grandparent"):
            analyze(wb, {"Known":"Typo"})
        wb.close()

    def test_cli_json_with_existing_tables_needs_no_raw_files(self):
        wb = isolated_book()
        add_table(wb["Chr19"], "Ray", "Known")
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            src = root/"phase.xlsx"
            wb.save(src)
            mapping = root/"cores.csv"
            mapping.write_text("chromosome,column,start_bp,end_bp\n19,H,1000000,1999999\n19,I,2000000,6000000\n")
            config = root/"cousins.json"
            config.write_text(json.dumps({"Known":"Schumacher"}))
            cli = Path(__file__).resolve().parents[1]/"tools"/"visual_phasing_checker.py"
            result = subprocess.run([sys.executable,str(cli),"--input",str(src),
                                     "--cousin-constraints",str(config),"--snp-map",str(mapping),
                                     "--no-images","--log",str(root/"check.log"),
                                     "--refine-transition-mode","fixed"],
                                    capture_output=True,text=True)
            self.assertIn(result.returncode,(0,1),result.stdout+result.stderr)
            self.assertTrue((root/"phase_refined.xlsx").exists())
            self.assertIn("Ray / Known positive cores: I", (root/"check.log").read_text())
        wb.close()

    def test_original_files_loader_and_real_vp_scanner(self):
        engine = load_engine()
        wb = isolated_book()
        # This test uses fabricated SNPs, not real family genotypes.
        # The cousin has a sparse array; its markers must not shrink
        # the sibling-only alignment/triplet array.
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for name in ("Diane","Tom","Ray","Known"):
                with (root/(name+"_raw_dna.txt")).open("w") as f:
                    f.write("rsid\tchromosome\tposition\tresult\n")
                    step = 2 if name=="Known" else 1
                    for i in range(0,501,step):
                        f.write("rs{}\t19\t{}\tAG\n".format(i,1000000+i*10000))
            records, missing = load_genotypes(engine, root, ["Diane","Tom","Ray"], ["Known"])
            self.assertEqual(missing, [])
            markers, _, _ = build_raw_snp_triplets(records, ["Diane","Tom","Ray"], {19})
            self.assertEqual(len(markers[19]), 501)
            with patch.object(engine,"scan_genomes_optimized",wraps=engine.scan_genomes_optimized) as scan:
                result = analyze(wb, {"Known":"Schumacher"},
                                 dna_dir=root, vp_engine=engine)
                self.assertEqual(scan.call_count, 3)
            self.assertIn(("I18","Schumacher"),
                          [(f.address,f.label) for f in result.refinement_edits])
            self.assertTrue(any("3 newly scanned pair(s)" in n for n in result.notes))
        wb.close()


if __name__ == "__main__":
    unittest.main()
