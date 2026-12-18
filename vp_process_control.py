"""Stop only the analysis process tree launched by this GUI.

Adapted from new_dev_rjs/visual_phaser/process_control.py.
"""
import os
import signal
import subprocess


def stop_process_tree(process):
    if os.name == 'nt':
        result = subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'],
                                capture_output=True, text=True, timeout=15,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if result.returncode and process.poll() is None:
            raise RuntimeError(result.stderr.strip() or result.stdout.strip() or 'Could not stop the run')
        process.wait(timeout=10)
    else:
        # Runs start in their own session, separate from the GUI.
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pass
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait(timeout=10)
