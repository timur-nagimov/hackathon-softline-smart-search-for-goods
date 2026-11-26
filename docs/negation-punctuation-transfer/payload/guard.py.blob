"""Bound one scheduled process tree; a guard stop is never a passed check."""
import argparse
import json
import os
import signal
import subprocess
import time
from pathlib import Path


def process_table():
    result = subprocess.run(['ps', '-axo', 'pid=,ppid=,rss='], check=True,
                            capture_output=True, text=True)
    return [tuple(map(int, line.split())) for line in result.stdout.splitlines()]


def tree_rss():
    table = process_table()
    selected = {os.getpid()}
    while True:
        expanded = selected | {pid for pid, parent, _ in table if parent in selected}
        if expanded == selected:
            return sum(rss * 1024 for pid, _, rss in table if pid in selected)
        selected = expanded


parser = argparse.ArgumentParser()
parser.add_argument('--probe', action='store_true')
parser.add_argument('--name')
parser.add_argument('--limit-bytes', type=int, default=7_000_000_000)
parser.add_argument('--timeout', type=int, default=900)
parser.add_argument('command', nargs=argparse.REMAINDER)
args = parser.parse_args()
observed = tree_rss()  # Fail before starting a job if process monitoring is denied.
assert observed > 0
if args.probe:
    print(json.dumps({'monitor': 'ps pid/ppid/rss only', 'probe_rss_bytes': observed}))
    raise SystemExit(0)
command = args.command[1:] if args.command[:1] == ['--'] else args.command
assert args.name and command
root = Path(__file__).resolve().parent
started = time.monotonic()
peak, stopped = observed, None
with (root / f'{args.name}.log').open('w') as log:
    process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT,
                               start_new_session=True)
    while process.poll() is None:
        peak = max(peak, tree_rss())
        if peak > args.limit_bytes:
            stopped = 'memory_guard_stop'
        elif time.monotonic() - started > args.timeout:
            stopped = 'timeout'
        if stopped:
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
            break
        time.sleep(0.5)
    code = process.wait()
report = {'command': command, 'child_exit_code': code, 'guard_stop': stopped,
          'elapsed_seconds': time.monotonic() - started, 'peak_tree_rss_bytes': peak,
          'limit_bytes': args.limit_bytes, 'timeout_seconds': args.timeout}
(root / f'{args.name}-guard.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report), flush=True)
raise SystemExit(124 if stopped else code)
