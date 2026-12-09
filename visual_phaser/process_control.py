"""Stop only the computation process tree launched by this GUI."""
import os
import signal
import subprocess


def stop_process_tree(process):
    if os.name == 'nt':
        # /T includes the multiprocessing workers; /PID never targets other runs.
        result = subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'],
                                capture_output=True, text=True, timeout=15,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        if result.returncode and process.poll() is None:
            raise RuntimeError(result.stderr.strip() or result.stdout.strip() or 'Could not stop the run')
        process.wait(timeout=10)
    else:
        # The GUI starts this run in its own session, separate from itself.
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pass
        # Also catch workers that ignored SIGTERM after their parent exited.
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait(timeout=10)
