"""Render all lower bands from one selected joint-inference path.

Preserves the source workbook, RP geometry, scanner tables and raw SNP band.
Selected states use NIR black, HIR blue and FIR orange; coverage stays grey.
"""
import argparse
from io import BytesIO
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
from openpyxl import load_workbook
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from vp_graphics import render_inferred_band, audit_rendered_inheritance
from vp_workbook import D, R, q, read_layouts, relations, resolve, serialize, sheets, write_archive

A = 'http://schemas.openxmlformats.org/drawingml/2006/main'


def hir_intervals(inference, pair):
    """All HIR intervals in the selected path, including tied hypotheses."""
    return [(row['start_bp'], row['end_bp']) for row in inference['intervals']
            if row['pair_states'].get(pair) == 'HIR']


def relationships(parts, part):
    return {node.attrib['Id']: resolve(part, node.attrib['Target'])
            for node in ET.fromstring(parts[relations(part)])}


def render(source, findings_path, target):
    source, findings_path, target = map(Path, (source, findings_path, target))
    if target.exists() or source.resolve() == target.resolve():
        raise FileExistsError('Choose a new output workbook; the source is preserved')
    findings = json.loads(findings_path.read_text(encoding='utf-8'))
    layouts, _ = read_layouts(source)
    with zipfile.ZipFile(source) as archive:
        parts = {name: archive.read(name) for name in archive.namelist()}
    workbook = load_workbook(source, read_only=True)
    changes, audits = [], {}
    try:
        for title, part in sheets(parts).items():
            if not isinstance(title, str) or not title.startswith('Chr'):
                continue
            inference = findings['chromosomes'].get(title[3:])
            if inference is None:
                continue
            layout = layouts[title]
            known_pairs = {pair for interval in inference['intervals'] for pair in interval['pair_states']}
            if layout['rps'] != sorted({event['position_bp'] for event in inference['events']}):
                raise ValueError('Workbook RP geometry does not match inference for '+title)
            drawing = ET.fromstring(parts[part]).find(q('drawing'))
            if drawing is None:
                raise ValueError('Missing chromosome graphics for '+title)
            drawing_part = relationships(parts, part)[drawing.attrib[q('id', R)]]
            media = relationships(parts, drawing_part)
            before_images, after_images = {}, {}
            for anchor in ET.fromstring(parts[drawing_part]):
                origin = anchor.find(q('from', D))
                if origin is None:
                    continue
                row_node = origin.find(q('row', D))
                if row_node is None or row_node.text is None:
                    raise ValueError('Missing image row')
                row = int(row_node.text)+1
                pair = workbook[title].cell(row, 7).value
                if not isinstance(pair, str) or pair not in known_pairs:
                    continue  # ruler
                intervals = hir_intervals(inference, pair)
                blip = anchor.find('.//'+q('blip', A))
                if blip is None:
                    raise ValueError('Missing chromosome image reference')
                image_part = media[blip.attrib[q('embed', R)]]
                with Image.open(BytesIO(parts[image_part])) as image:
                    if image.mode != 'RGB':
                        raise ValueError('Expected normal RGB chromosome graphics')
                    before = np.array(image)
                after = render_inferred_band(before, layout, inference['intervals'], pair)
                before_images[pair] = before
                changed_columns = int(np.count_nonzero(np.any(before[20:] != after[20:], axis=(0, 2))))
                if changed_columns:
                    buffer = BytesIO()
                    Image.fromarray(after).save(buffer, format='PNG')
                    parts[image_part] = buffer.getvalue()
                with Image.open(BytesIO(parts[image_part])) as saved:
                    after_images[pair] = np.array(saved)
                changes.append(dict(chromosome=int(title[3:]), pair=pair, image_part=image_part,
                    inferred_hir_intervals=intervals, changed_columns=changed_columns))
            before_audit = audit_rendered_inheritance(before_images, layout)
            after_audit = audit_rendered_inheritance(after_images, layout)
            audits[title] = dict(source=before_audit, output=after_audit)
            if after_audit['inconsistent_pixels']:
                raise ValueError('Refusing to save inconsistent displayed inheritance on '+title)
    finally:
        workbook.close()
    core_part = 'docProps/core.xml'
    core = ET.fromstring(parts[core_part])
    description_name = '{http://purl.org/dc/elements/1.1/}description'
    description = core.find(description_name)
    if description is None:
        description = ET.SubElement(core, description_name)
    description.text = ('Experimental joint-inference workbook. Every covered lower-band state '
        'comes from one selected path: HIR blue, NIR black, FIR orange. HIR_CUTOFF does not '
        'hide inferred HIR. Uncovered regions stay grey. The observed SNP band and scanner '
        'segment tables are unchanged. All rendered autosomal sibling combinations were checked. '
        'Inference source: '+str(findings_path.resolve()))
    parts[core_part] = serialize(core, parts[core_part])
    target.parent.mkdir(parents=True, exist_ok=True)
    write_archive(target, parts)
    report = dict(workbook=str(target.resolve()),
        source_workbook=str(source.resolve()), source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        inference_source=str(findings_path.resolve()),
        inference_sha256=hashlib.sha256(findings_path.read_bytes()).hexdigest(),
        policy='All covered lower-band states come from the same selected inference path; raw SNPs and coverage grey preserved',
        changed_tracks=sum(bool(row['changed_columns']) for row in changes), tracks=changes,
        rendered_inheritance_audits=audits,
        source_inconsistent_pixels=sum(a['source']['inconsistent_pixels'] for a in audits.values()),
        output_inconsistent_pixels=sum(a['output']['inconsistent_pixels'] for a in audits.values()))
    target.with_suffix('.hir_display.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workbook', type=Path, required=True)
    parser.add_argument('--inference', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = render(args.workbook, args.inference, args.output)
    print(json.dumps(dict(workbook=report['workbook'], changed_tracks=report['changed_tracks'])))


if __name__ == '__main__':
    main()
