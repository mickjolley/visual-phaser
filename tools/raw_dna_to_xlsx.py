"""Split *raw_dna*.txt/.csv files into chromosome workbooks, one tab per person.

Requires openpyxl. Run with --help for paths and chromosome selection.
"""
import argparse
import csv
from contextlib import ExitStack
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory
import threading
import time

from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell


HEADERS = ('RSID', 'CHROMOSOME', 'POSITION', 'RESULT')
MAX_DATA_ROWS = 1_048_575  # Excel's row limit, minus the header.


class Progress:
    """Report the current stage every five seconds, including during XLSX saves."""

    def __init__(self):
        self.started = time.monotonic()
        self._message = ''
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._heartbeat, daemon=True)

    def __enter__(self):
        self._thread.start()
        return self

    def __exit__(self, *args):
        self._stop.set()
        self._thread.join()

    def _print(self):
        elapsed = int(time.monotonic() - self.started)
        print('[%02d:%02d] %s' % (elapsed // 60, elapsed % 60, self._message), flush=True)

    def stage(self, message):
        with self._lock:
            self._message = message
            self._print()

    def update(self, message):
        with self._lock:
            self._message = message

    def _heartbeat(self):
        while not self._stop.wait(5):
            with self._lock:
                if self._message:
                    self._print()


def chromosome_label(value):
    label = re.sub(r'^chr', '', value.strip(), flags=re.IGNORECASE).upper()
    if not re.fullmatch(r'\d+|X|Y|XY|M|MT', label):
        raise ValueError('Unsupported chromosome: %r' % value)
    return str(int(label)) if label.isdigit() else label


def chromosome_key(label):
    return (0, int(label)) if label.isdigit() else (1, label)


def read_dna(path):
    """Yield normalized rows without comments, CSV quoting, or allele filtering."""
    with path.open('r', encoding='utf-8-sig', newline='') as stream:
        lines = ((number, line) for number, line in enumerate(stream, 1)
                 if line.strip() and not line.lstrip().startswith('#'))
        first = next(lines, None)
        if first is None:
            raise ValueError('%s: no header or data found' % path.name)
        delimiter = '\t' if '\t' in first[1] else ','
        header = [field.strip().strip('"').upper()
                  for field in next(csv.reader([first[1]], delimiter=delimiter))]
        required = {'RSID', 'CHROMOSOME', 'POSITION'}
        if not required.issubset(header):
            raise ValueError('%s: expected RSID, CHROMOSOME, POSITION header' % path.name)
        split_alleles = {'ALLELE1', 'ALLELE2'}.issubset(header)
        if not split_alleles and 'RESULT' not in header:
            raise ValueError('%s: expected RESULT or ALLELE1 and ALLELE2 columns' % path.name)
        columns = {name: header.index(name) for name in header}
        for number, line in lines:
            try:
                values = [value.strip().strip('"') for value in next(
                    csv.reader([line], delimiter=delimiter, strict=True))]
                if len(values) != len(header):
                    raise ValueError('expected %s columns, found %s' % (len(header), len(values)))
                rsid = values[columns['RSID']]
                if not rsid:
                    raise ValueError('empty RSID')
                chrom = chromosome_label(values[columns['CHROMOSOME']])
                position = int(values[columns['POSITION']])
                if position < 0:
                    raise ValueError('negative position')
                result = (values[columns['ALLELE1']] + values[columns['ALLELE2']]
                          if split_alleles else values[columns['RESULT']])
                if not result:
                    raise ValueError('empty genotype')
                yield rsid, chrom, position, result
            except (ValueError, csv.Error) as error:
                raise ValueError('%s:%s: %s' % (path.name, number, error)) from error


def person_name(path, used):
    # Ancestry_Sue_raw_dna.txt -> Sue; MyHeritage_Lynz_raw_dna_data.csv -> Lynz.
    name = re.split(r'_raw_dna', path.stem, maxsplit=1, flags=re.IGNORECASE)[0]
    name = re.sub(r'^(Ancestry|MyHeritage|23andMe|Other)_', '', name, flags=re.IGNORECASE)
    name = re.sub(r'[\\/*?:\[\]\x00-\x1f]', '_', name).strip(" '") or 'Person'
    base = name[:31]
    name, number = base, 2
    while name.casefold() in used:
        suffix = '_%s' % number
        name = base[:31-len(suffix)] + suffix
        number += 1
    used.add(name.casefold())
    return name


def export(input_dir, output_dir=None, chromosomes=None, overwrite=False):
    input_dir = Path(input_dir).resolve()
    if not input_dir.is_dir():
        raise ValueError('Input directory does not exist: %s' % input_dir)
    sources = sorted((path for path in input_dir.iterdir() if path.is_file()
                      and 'raw_dna' in path.name.lower()
                      and path.suffix.lower() in ('.txt', '.csv')), key=lambda path: path.name.lower())
    if not sources:
        raise ValueError('No *raw_dna*.txt or *raw_dna*.csv files found in %s' % input_dir)
    selected = {chromosome_label(str(value)) for value in chromosomes} if chromosomes else None
    output_dir = Path(output_dir).resolve() if output_dir else input_dir / 'raw_dna_by_chromosome'
    used, people, spools, counts = set(), [], {}, {}
    # Spool one input at a time, then stream one workbook at a time. This keeps
    # memory use bounded even with millions of SNPs and many chromosome tabs.
    with Progress() as progress, TemporaryDirectory(prefix='vp-raw-dna-') as scratch:
        progress.stage('Found %s raw DNA files. Output: %s' % (len(sources), output_dir))
        scratch = Path(scratch)
        for index, source in enumerate(sources):
            person = person_name(source, used)
            people.append(person)
            reading = 'Reading file %s/%s: %s' % (index + 1, len(sources), source.name)
            progress.stage(reading)
            writers, total, scanned = {}, 0, 0
            with ExitStack() as stack:
                for rsid, chrom, position, result in read_dna(source):
                    scanned += 1
                    if scanned % 10_000 == 0:
                        progress.update('%s; %s rows scanned, %s selected; chromosome %s' % (
                            reading, format(scanned, ','), format(total, ','), chrom))
                    if selected is not None and chrom not in selected:
                        continue
                    if chrom not in writers:
                        target = output_dir / ('raw_dna chr%s.xlsx' % chrom)
                        if target.exists() and not overwrite:
                            raise FileExistsError('Output already exists: %s (use --overwrite to replace)' % target)
                        spool = scratch / ('%s_%s.csv' % (index, chrom))
                        writers[chrom] = csv.writer(stack.enter_context(
                            spool.open('w', encoding='utf-8', newline='')))
                        spools.setdefault(chrom, {})[person] = spool
                    key = (chrom, person)
                    counts[key] = counts.get(key, 0) + 1
                    if counts[key] > MAX_DATA_ROWS:
                        raise ValueError('Chr%s / %s exceeds the Excel worksheet row limit' % key)
                    writers[chrom].writerow((rsid, chrom, position, result))
                    total += 1
            progress.stage('Read %s: %s rows scanned, %s selected (%s)' % (
                person, format(scanned, ','), format(total, ','), source.name))
        if not spools:
            raise ValueError('No records matched the selected chromosomes')
        # Finish parsing before creating output files, so bad input cannot leave
        # a workbook that looks like a successful conversion.
        ordered_chromosomes = sorted(spools, key=chromosome_key)
        progress.stage('Reading complete. Building %s chromosome workbooks with %s tabs each.' % (
            len(ordered_chromosomes), len(people)))
        for book_index, chrom in enumerate(ordered_chromosomes, 1):
            progress.stage('Building workbook %s/%s: chromosome %s' % (
                book_index, len(ordered_chromosomes), chrom))
            workbook = Workbook(write_only=True)
            for person_index, person in enumerate(people, 1):
                expected = counts.get((chrom, person), 0)
                writing = 'Chr%s, tab %s/%s (%s)' % (chrom, person_index, len(people), person)
                progress.stage('%s: writing %s rows' % (writing, format(expected, ',')))
                sheet = workbook.create_sheet(person)
                sheet.freeze_panes = 'A2'
                for column, width in (('A', 24), ('B', 16), ('C', 18), ('D', 12)):
                    sheet.column_dimensions[column].width = width
                sheet.append(HEADERS)
                spool = spools[chrom].get(person)
                if spool is not None:
                    with spool.open('r', encoding='utf-8', newline='') as stream:
                        for row_index, (rsid, chromosome, position, result) in enumerate(csv.reader(stream), 1):
                            # Explicit text cells preserve IDs and no-call codes
                            # such as 00, and never interpret them as formulas.
                            snp, genotype = WriteOnlyCell(sheet, rsid), WriteOnlyCell(sheet, result)
                            snp.data_type = genotype.data_type = 's'
                            sheet.append((snp, int(chromosome) if chromosome.isdigit() else chromosome,
                                          int(position), genotype))
                            if row_index % 10_000 == 0:
                                progress.update('%s: %s/%s rows written (%.0f%%)' % (
                                    writing, format(row_index, ','), format(expected, ','),
                                    100 * row_index / expected))
                sheet.auto_filter.ref = 'A1:D%s' % (expected + 1)
                progress.stage('%s: complete (%s rows)' % (writing, format(expected, ',')))
            staged = scratch / ('raw_dna chr%s.xlsx' % chrom)
            progress.stage('Compressing and saving %s (workbook %s/%s)...' % (
                staged.name, book_index, len(ordered_chromosomes)))
            workbook.save(staged)
            progress.stage('Workbook %s/%s ready: %s (%.1f MB)' % (
                book_index, len(ordered_chromosomes), staged.name, staged.stat().st_size / 1_048_576))
        output_dir.mkdir(parents=True, exist_ok=True)
        outputs = []
        for chrom in ordered_chromosomes:
            target = output_dir / ('raw_dna chr%s.xlsx' % chrom)
            progress.stage('Copying workbook to %s' % target)
            # Exclusive creation also protects files created since the first check.
            with target.open('wb' if overwrite else 'xb') as destination, \
                    (scratch / target.name).open('rb') as source:
                shutil.copyfileobj(source, destination)
            outputs.append(target)
            progress.stage('Saved %s (%s tabs)' % (target, len(people)))
        progress.stage('Finished: %s workbooks saved to %s' % (len(outputs), output_dir))
    return outputs


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input_dir', type=Path, help='Directory containing *raw_dna*.txt/.csv files')
    parser.add_argument('--output-dir', type=Path, help='Default: INPUT_DIR/raw_dna_by_chromosome')
    parser.add_argument('--chromosomes', nargs='+', help='Optional subset, e.g. 1 2 X (default: all found)')
    parser.add_argument('--overwrite', action='store_true', help='Replace existing chromosome workbooks')
    args = parser.parse_args(argv)
    try:
        export(args.input_dir, args.output_dir, args.chromosomes, args.overwrite)
    except (OSError, ValueError) as error:
        print('Error: %s' % error, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
