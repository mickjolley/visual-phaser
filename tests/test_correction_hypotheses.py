"""Review-only correction evaluator: positive tables, raw calls, ties, N siblings."""
from pathlib import Path
from dataclasses import replace
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from openpyxl.styles import Font, PatternFill

from tools.visual_phasing_checker import (
    check_open_workbook, format_check_report, build_raw_snp_triplets,
)
from tools.workbook_refinement import _count_dp_paths, _review_status, _action_rows
from test_workbook_refinement import make_book, MAPPING, COLORS, ROWS
from test_cousin_constraints import isolated_book, add_table


def assign(ws, col, labels, *, black=False):
    for row,label in zip(ROWS,labels):
        cell=ws.cell(row,col,label)
        cell.fill=PatternFill('solid',fgColor=COLORS[label])
        cell.font=Font(color='FF000000' if black else 'FFFFFFFF')


def review(wb, **kwargs):
    result=check_open_workbook(wb,snp_map=MAPPING,check_images=False,
        refinement_transition_mode='fixed',evaluate_hypotheses=True,**kwargs)
    return result,next(r for r in result.correction_reviews if r.column=='I')


class CorrectionTests(unittest.TestCase):
    def test_table_only_single_change_review_not_write(self):
        wb=make_book()
        ws=wb.worksheets[0]
        assign(ws,9,('Billson','Koran','Whalen','Schumacher','Whalen','Koran'))
        result,r=review(wb)
        base=next(h for h in r.hypotheses if h.family.startswith('H0'))
        best=r.hypotheses[0]
        self.assertTrue(best.family.startswith('H1'))
        self.assertLess(best.metrics.cost,base.metrics.cost)
        self.assertEqual(best.metrics.fir_conflicts,0)
        self.assertEqual(base.metrics.fir_conflicts,1)
        self.assertEqual(r.marker_count,0)
        self.assertTrue(r.informative_evidence)
        self.assertEqual(ws['I17'].value,'Whalen')
        self.assertFalse(result.refinement_edits)
        report=format_check_report(result,'markdown')
        self.assertIn('Sibling comparisons changed',report)
        self.assertIn('Diane / Ray',report)
        self.assertIn('I17',report)
        self.assertIn('H0 Retain / complete',report)
        wb.close()

    def test_black_anchor_review(self):
        wb=make_book()
        assign(wb.active,9,('Billson','Koran','Whalen','Schumacher','Whalen','Koran'),black=True)
        _,r=review(wb)
        self.assertTrue(r.hypotheses[0].high_confidence)
        self.assertNotEqual(_review_status(r)[0],'Candidate to test')
        wb.close()

    def test_unassigned_without_cousins_retains_symmetry(self):
        wb=make_book(ambiguous=True)
        result,r=review(wb,phase_assigned=False)
        self.assertTrue(r.anonymous)
        self.assertGreater(r.hypotheses[0].tied_paths,1)
        self.assertEqual(_review_status(r)[0],'Retain / ambiguous')
        self.assertIn('arbitrary relative labels',format_check_report(result,'markdown'))
        wb.close()

    def test_no_positive_evidence_does_not_recommend(self):
        wb=isolated_book()
        _,r=review(wb)
        self.assertFalse(r.informative_evidence)
        self.assertEqual(_review_status(r)[0],'Insufficient informative evidence')
        wb.close()

    def test_internal_returning_switch_on_common_grid(self):
        # Synthetic independently constrained states: one bit flips and
        # returns. This exact path beats all one-switch alternatives.
        emissions=[np.array([0.,10.,10.,10.]),np.array([10.,0.,10.,10.]),np.array([0.,10.,10.,10.])]
        out=_count_dp_paths(emissions,np.ones(4,dtype=bool),np.zeros(4),np.zeros(4),[(1.,1.),(1.,1.)])
        self.assertEqual(out[2],(2.,1,((0,1,0),)))
        self.assertEqual(out[1][0],11.)
        self.assertEqual(out[1][1],2)

    def test_internal_raw_and_table_candidate(self):
        wb=isolated_book()
        ws=wb.worksheets[0]
        assign(ws,9,('Billson','Koran','Billson','Koran','Billson','Koran'))
        # Independently accepted FIR on both outside intervals; no FIR
        # assertion in the center. Distinct Tom genotypes in the center
        # make a single-track excursion compatible with the raw calls.
        for a,b in ((2000000,2999999),(5000000,6000000)):
            add_table(ws,'Ray','Tom',start=a,finish=b,fir=True)
            add_table(ws,'Ray','Diane',start=a,finish=b,fir=True)
        raw={n:[] for n in ('Diane','Tom','Ray')}
        for i,pos in enumerate(range(2100000,6000000,50000)):
            for n in raw:
                raw[n].append(('rs'+str(i),19,pos,'AG' if n=='Tom' and 3000000<=pos<5000000 else 'AA'))
        _,r=review(wb,raw_genotypes=raw)
        h0=next(h for h in r.hypotheses if h.family.startswith('H0'))
        h7=next(h for h in r.hypotheses if h.family.startswith('H7'))
        self.assertGreater(h0.metrics.raw_calls,0)
        self.assertEqual(h7.metrics.raw_calls,0)
        self.assertEqual(len(h7.switches),2)
        self.assertLess(h7.metrics.cost,h0.metrics.cost)
        self.assertEqual(ws['I14'].value,'Billson')
        wb.close()

    def test_four_sibling_complete_locus(self):
        names=['A','B','C','D']
        records={n:[('rs1',19,12,'AG'),('rs2',19,13,'AA')] for n in names}
        markers,counts,dupes=build_raw_snp_triplets(records,names,{19})
        self.assertEqual(markers[19][0].calls,('AG',)*4)
        self.assertEqual(counts[19]['common'],2)
        self.assertEqual(dupes,0)

    def test_action_summary_priority_and_natural_chromosome_order(self):
        wb=make_book()
        assign(wb.active,9,('Billson','Koran','Whalen','Schumacher','Whalen','Koran'))
        result,r=review(wb)
        current=next(h for h in r.hypotheses if h.family.startswith('H0'))
        best=r.hypotheses[0]
        # A map caution must not hide a large raw improvement behind small
        # unflagged candidates. Independent black-anchor caution is retained.
        base=replace(current,metrics=replace(current.metrics,raw_calls=371,cost=153.1))
        proposed=replace(best,metrics=replace(best.metrics,raw_calls=0,cost=2.25),high_confidence=True)
        substantial=replace(r,sheet='Chr16',marker_count=1860,coordinate_review=True,
                            hypotheses=(proposed,base))
        small_base=replace(current,metrics=replace(current.metrics,raw_calls=12,cost=9.0))
        small_best=replace(best,metrics=replace(best.metrics,raw_calls=0,cost=2.0))
        small=replace(r,sheet='Chr2',marker_count=200,hypotheses=(small_best,small_base))
        result.correction_reviews=[small,substantial]
        major,other,unresolved=_action_rows(result.correction_reviews)
        self.assertEqual([x[0].sheet for x in major],['Chr16','Chr2'])
        report=format_check_report(result,'legacy-markdown')
        front,details=report.split('## All reviewed blocks (chromosome order)',1)
        self.assertIn('raw 371 → 0 / 1,860 loci',front)
        self.assertIn('black-font anchor would change',front)
        self.assertTrue('verify map' in front.lower())
        self.assertLess(front.index('Chr16'),front.index('Chr2'))
        self.assertLess(details.index('### Chr2'),details.index('### Chr16'))
        wb.close()

    def test_action_summary_surfaces_evidence_tradeoff(self):
        wb=make_book()
        assign(wb.active,9,('Billson','Koran','Whalen','Schumacher','Whalen','Koran'))
        result,r=review(wb)
        h0=next(h for h in r.hypotheses if h.family.startswith('H0'))
        h1=next(h for h in r.hypotheses if h.family.startswith('H1'))
        h2=next(h for h in r.hypotheses if h.family.startswith('H2'))
        base=replace(h0,metrics=replace(h0.metrics,raw_calls=35,fir_conflicts=4,cost=20.07))
        first=replace(h1,metrics=replace(h1.metrics,raw_calls=0,fir_conflicts=4,cost=7.07))
        alt=replace(h2,metrics=replace(h2.metrics,raw_calls=0,fir_conflicts=0,cost=11.30),
                    high_confidence=True)
        result.correction_reviews=[replace(r,marker_count=192,hypotheses=(first,alt,base))]
        front=format_check_report(result,'legacy-markdown').split('## All reviewed blocks',1)[0]
        self.assertIn('H2 alternative',front)
        self.assertIn('FIR 4 → 4',front)
        self.assertIn('FIR 4 → 0',front)
        self.assertIn('black-font anchor would change',front)
        wb.close()

    def test_default_markdown_cli_report_only(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            src=root/'phase.xlsx'
            wb=make_book(); wb.save(src); wb.close()
            original=src.read_bytes()
            mapping=root/'cores.csv'
            mapping.write_text('chromosome,column,start_bp,end_bp\n19,H,1000000,1999999\n19,I,2000000,6000000\n')
            cli=Path(__file__).resolve().parents[1]/'tools'/'visual_phasing_checker.py'
            run=subprocess.run([sys.executable,str(cli),'--input',str(src),'--snp-map',str(mapping),
                '--no-images','--check-only','--refine-transition-mode','fixed'],cwd=d,capture_output=True)
            self.assertIn(run.returncode,(0,1),run.stdout+run.stderr)
            report=(root/'check_result.md').read_text(encoding='utf-8')
            self.assertIn('# Visual phasing',report)
            self.assertIn('Correction hypotheses by interval',report)
            self.assertEqual(src.read_bytes(),original)
            self.assertFalse((root/'phase_refined.xlsx').exists())


if __name__=='__main__':
    unittest.main()
