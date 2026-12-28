"""Continuously persist GUI run output without keeping a file handle open."""
from datetime import datetime
from pathlib import Path
import threading


class RunLog:
    def __init__(self, workbook_path, on_error):
        workbook = Path(workbook_path)
        workbook.parent.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        sequence = 0
        while True:
            suffix = '' if sequence == 0 else '_%s' % sequence
            self.path = workbook.with_name(workbook.stem + '_' + stamp + suffix + '.log')
            try:
                with self.path.open('x', encoding='utf-8'):
                    pass
                break
            except FileExistsError:
                sequence += 1
        self._lock = threading.Lock()
        self._on_error = on_error
        self._failed = False

    def write(self, text):
        with self._lock:
            if self._failed:
                return
            try:
                # Closing after every append flushes each message immediately,
                # including partial output from failed or stopped runs.
                with self.path.open('a', encoding='utf-8', newline='') as stream:
                    stream.write(text)
            except OSError as error:
                self._failed = True
                self._on_error('\n[Log error] Could not write %s: %s\n' % (self.path, error))
