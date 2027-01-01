"""Named-state refinement and preservation of the source workbook."""
import hashlib
from pathlib import Path
import tempfile
import subprocess
import sys
import unittest
import zipfile

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill

from tools.visual_phasing_checker import SNPCore, check_workbook, check_open_workbook
from tools.workbook_refinement import write_refined_copy, font_confidence


COLORS={'Billson':'7030A0','Whalen':'92D050','Koran':'0070C0','Schumacher':'ED7D31'}
ROWS=(11,12,14,15,17,18)
MAPPING={19:[SNPCore(19,8,1000000,1999999),SNPCore(19,9,2000000,6000000)]}


def make_book(ambiguous=False):
    wb=Workbook()
    ws=wb.worksheets[0]; ws.title='Chr19'
    for i,name in enumerate(('Diane','Tom','Ray')):
        ws.cell(11+3*i,7,name)
    for i,pair in enumerate(('Diane-Tom','Diane-Ray','Tom-Ray')):
        ws.cell(3+2*i,7,pair)
    for col,values in [(8,('Billson','Koran','Whalen','Schumacher','Whalen','Koran')),
                       (9,(None,)*6 if ambiguous else ('Billson','Koran','Whalen','Schumacher',None,'Koran'))]:
        for i,(row,value) in enumerate(zip(ROWS,values)):
            c=ws.cell(row,col,value)
            c.fill=PatternFill('solid',fgColor=COLORS[value] if value else ('FF00FF' if i%2==0 else '98FF00'))
            c.font=Font(color='FF000000' if value else 'FFFFFFFF')
    ws['H9']='Ignore' if ambiguous else 'Ray'
    ws['B1']='Diane-Ray FIR Table'
    for col,value in enumerate(('Chromosome','Start','Finish','SNPs','cM'),2):
        ws.cell(2,col,value)
    for col,value in enumerate((19,2000000,6000000,100,5.0),2):
        ws.cell(3,col,value)
    wb.create_sheet('Other')['A1']='preserve me'
    return wb


class RefinementTests(unittest.TestCase):
    def test_partial_palette_and_unique_fill_preserve_xlsx(self):
        with tempfile.TemporaryDirectory() as directory:
            src=Path(directory)/'phase.xlsx'; dst=Path(directory)/'phase_refined.xlsx'
            wb=make_book(); wb.save(src); wb.close()
            original=hashlib.sha256(src.read_bytes()).digest()
            result=check_workbook(src,check_images=False,snp_map=MAPPING,refine=True,
                                  refinement_transition_mode='fixed')
            self.assertEqual([(f.address,f.label) for f in result.refinement_edits],[('I17','Billson')])
            write_refined_copy(src,dst,result.refinement_edits)
            self.assertEqual(hashlib.sha256(src.read_bytes()).digest(),original)
            out=load_workbook(dst)
            self.assertEqual(out['Chr19']['I17'].value,'Billson')
            self.assertEqual(out['Chr19']['I17'].font.color.rgb,'FFFFFFFF')
            self.assertEqual(out['Chr19']['I17'].fill.fgColor.rgb[-6:],COLORS['Billson'])
            self.assertEqual(out['Chr19']['I11'].font.color.rgb,'FF000000')
            self.assertEqual(out['Chr19']['H9'].value,'Ray')
            out.close()
            with zipfile.ZipFile(src) as a,zipfile.ZipFile(dst) as b:
                self.assertIsNone(b.testzip())
                self.assertEqual(set(a.namelist()),set(b.namelist()))
                self.assertEqual({n for n in a.namelist() if a.read(n)!=b.read(n)},
                                 {'xl/worksheets/sheet1.xml','xl/styles.xml'})
            with self.assertRaises(FileExistsError):
                write_refined_copy(src,dst,[])

    def test_blank_core_remains_ambiguous(self):
        wb=make_book(ambiguous=True)
        result=check_open_workbook(wb,snp_map=MAPPING,refine=True,
                                   refinement_transition_mode='fixed')
        self.assertFalse(result.refinement_edits)
        self.assertTrue(any(i.code=='REFINE_AMBIGUOUS' for i in result.issues))
        wb.close()

    def test_no_fill_copy_is_byte_identical(self):
        with tempfile.TemporaryDirectory() as directory:
            src=Path(directory)/'phase.xlsx'; dst=Path(directory)/'new.xlsx'
            wb=make_book(); wb.save(src); wb.close()
            write_refined_copy(src,dst,[])
            self.assertEqual(src.read_bytes(),dst.read_bytes())
            with self.assertRaises(ValueError):
                write_refined_copy(src,src,[])

    def test_cli_default_copy_and_check_only(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)
            src=path/'phase.xlsx'
            wb=make_book(); wb.save(src); wb.close()
            mapping=path/'cores.csv'
            mapping.write_text('chromosome,column,start_bp,end_bp\n19,H,1000000,1999999\n19,I,2000000,6000000\n')
            cli=Path(__file__).resolve().parents[1]/'tools'/'visual_phasing_checker.py'
            args=[sys.executable,str(cli),'--input',str(src),'--no-images','--snp-map',str(mapping),
                  '--log',str(path/'check.log'),'--refine-transition-mode','fixed']
            first=subprocess.run(args,capture_output=True,text=True)
            self.assertIn(first.returncode,(0,1),first.stdout+first.stderr)
            self.assertTrue((path/'phase_refined.xlsx').is_file())
            old=(path/'phase_refined.xlsx').read_bytes()
            second=subprocess.run(args,capture_output=True,text=True)
            self.assertIn(second.returncode,(0,1),second.stdout+second.stderr)
            self.assertTrue((path/'phase_refined_2.xlsx').is_file())
            self.assertEqual((path/'phase_refined.xlsx').read_bytes(),old)
            third=subprocess.run(args+['--check-only'],capture_output=True,text=True)
            self.assertIn(third.returncode,(0,1),third.stdout+third.stderr)
            self.assertFalse((path/'phase_refined_3.xlsx').exists())

    def test_black_explicitly_high_confidence(self):
        wb=make_book()
        self.assertEqual(font_confidence(wb.worksheets[0]['H11'],[]),'high')
        self.assertEqual(font_confidence(wb.worksheets[0]['I17'],[]),'provisional')
        wb.close()


if __name__=='__main__':
    unittest.main()
