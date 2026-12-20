"""Workbook-package preservation and repeatable alignment, without private DNA."""
from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET

import pytest

from tools.align_workbook_graphics import NS, align_workbook


def make_workbook(path, *, prefix='xdr', pictures=4):
    p = prefix+':' if prefix else ''
    drawing = f'<{p}wsDr xmlns{":"+prefix if prefix else ""}="{NS["d"]}" xmlns:a="{NS["a"]}">'
    for row in [0, 2, 4, 6][:pictures]+[20]:
        drawing += (f'<{p}oneCellAnchor><{p}from><{p}col>7</{p}col><{p}colOff>0</{p}colOff>'
                    f'<{p}row>{row}</{p}row><{p}rowOff>0</{p}rowOff></{p}from>'
                    f'<{p}ext cx="952500" cy="333375"/><{p}pic><{p}spPr>'
                    '<a:xfrm><a:off x="0" y="0"/><a:ext cx="952500" cy="333375"/></a:xfrm>'
                    f'</{p}spPr></{p}pic><{p}clientData/></{p}oneCellAnchor>')
    drawing += f'</{p}wsDr>'
    parts = {
        'xl/workbook.xml': f'<workbook xmlns="{NS["m"]}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Chr1" sheetId="1" r:id="rId5"/></sheets></workbook>',
        'xl/_rels/workbook.xml.rels': '<Relationships><Relationship Id="rId5" Target="worksheets/sheet7.xml"/></Relationships>',
        'xl/worksheets/sheet7.xml': f'<worksheet xmlns="{NS["m"]}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheetFormatPr defaultRowHeight="15"/><cols><col min="8" max="10" width="20"/></cols><sheetData><row r="11"><c r="H11" t="inlineStr"><is><t>Family</t></is></c><c r="J11" t="s"><v>0</v></c><c r="K11" s="1"/></row></sheetData><drawing r:id="rId8"/></worksheet>',
        'xl/worksheets/_rels/sheet7.xml.rels': '<Relationships><Relationship Id="rId8" Target="../drawings/drawing42.xml"/></Relationships>',
        'xl/drawings/drawing42.xml': drawing,
        'xl/media/image1.png': b'original image bytes',
        'xl/styles.xml': b'original styles bytes',
    }
    with ZipFile(path, 'w') as z:
        for name, data in parts.items():
            z.writestr(name, data)
        z.comment = b'keep this comment'


@pytest.mark.parametrize('prefix', ['xdr', 'draw', ''])
def test_alignment_preserves_package_data_and_lower_picture(tmp_path, prefix):
    source = tmp_path/'family.xlsx'
    make_workbook(source, prefix=prefix)
    original_bytes = source.read_bytes()
    report = align_workbook(source)
    assert report['pictures_aligned'] == 4
    assert report['sheets'] == [{'sheet': 'Chr1', 'reference_cell': 'J11', 'pictures': 4}]
    assert source.read_bytes() == original_bytes
    with ZipFile(source) as before, ZipFile(report['output']) as after:
        assert before.namelist() == after.namelist()
        assert after.comment == before.comment
        for name in before.namelist():
            if name != 'xl/drawings/drawing42.xml':
                assert before.read(name) == after.read(name)
        old = ET.fromstring(before.read('xl/drawings/drawing42.xml'))
        new = ET.fromstring(after.read('xl/drawings/drawing42.xml'))
        assert ET.tostring(old[-1]) == ET.tostring(new[-1])
        for a, b in zip(old[:4], new[:4]):
            assert b.tag == f'{{{NS["d"]}}}twoCellAnchor'
            assert b.findtext('d:to/d:col', namespaces=NS) == '10'
            assert b.findtext('d:to/d:colOff', namespaces=NS) == '0'
            # 35 px height: one 20-px default row plus 15 px.
            start_row = int(a.findtext('d:from/d:row', default='-1', namespaces=NS))
            assert b.findtext('d:to/d:row', namespaces=NS) == str(start_row+1)
            assert b.findtext('d:to/d:rowOff', namespaces=NS) == '142875'
            old_from, new_from = a.find('d:from', NS), b.find('d:from', NS)
            assert old_from is not None and new_from is not None
            assert ET.tostring(old_from) == ET.tostring(new_from)
            extent = b.find('d:pic/d:spPr/a:xfrm/a:ext', NS)
            assert extent is not None and extent.get('cy') == '333375'
    second = tmp_path/'again.xlsx'
    align_workbook(report['output'], second)
    with ZipFile(report['output']) as once, ZipFile(second) as twice:
        assert all(once.read(n) == twice.read(n) for n in once.namelist())


def test_in_place_creates_exact_backup_and_refuses_implicit_overwrite(tmp_path):
    source = tmp_path/'family.xlsx'
    make_workbook(source)
    original = source.read_bytes()
    output = tmp_path/'existing.xlsx'
    output.write_bytes(b'existing file')
    with pytest.raises(FileExistsError):
        align_workbook(source, output)
    assert output.read_bytes() == b'existing file'
    with pytest.raises(FileExistsError):
        align_workbook(source, source)
    report = align_workbook(source, in_place=True)
    assert Path(report['backup']).read_bytes() == original
    assert source.read_bytes() != original


def test_dry_run_and_invalid_layout_do_not_write(tmp_path):
    source = tmp_path/'family.xlsx'
    make_workbook(source)
    report = align_workbook(source, dry_run=True)
    assert report['pictures_aligned'] == 4
    assert not Path(report['output']).exists()
    with pytest.raises(ValueError, match='Unknown sheets'):
        align_workbook(source, sheets=['Chr99'])
    make_workbook(source, pictures=3)
    with pytest.raises(ValueError, match='Expected four'):
        align_workbook(source)
    assert not Path(report['output']).exists()
