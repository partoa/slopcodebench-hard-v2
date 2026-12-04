"""Untruncated local command evidence; no environment secrets are collected."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

parser = argparse.ArgumentParser()
parser.add_argument('--output', required=True)
parser.add_argument('--timeout', type=float, default=120)
parser.add_argument('command', nargs=argparse.REMAINDER)
args = parser.parse_args()
command = args.command[1:] if args.command[:1] == ['--'] else args.command
root = Path.cwd()
output = Path(args.output)
output.parent.mkdir(parents=True, exist_ok=True)
source = root / 'problems/test_translator'
identities = {str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
              for path in sorted(source.rglob('*')) if path.is_file() and '__pycache__' not in path.parts}
start = time.time()
record = {'command': command, 'cwd': str(root), 'timeout_seconds': args.timeout,
          'started_utc': datetime.now(timezone.utc).isoformat(),
          'environment': {key: os.environ.get(key) for key in ['PATH','TMPDIR','PYTHONPATH','PYTHONDONTWRITEBYTECODE','ARMC_EVIDENCE_DIR','LC_ALL','TZ']},
          'source_files': identities,
          'source_sha256': hashlib.sha256(json.dumps(identities, sort_keys=True).encode()).hexdigest(),
          'stdout_path': str(output) + '.stdout', 'stderr_path': str(output) + '.stderr'}
with Path(record['stdout_path']).open('wb') as stdout, Path(record['stderr_path']).open('wb') as stderr:
    try:
        process = subprocess.run(command, cwd=root, stdout=stdout, stderr=stderr, timeout=args.timeout)
        record.update(exit_code=process.returncode, timed_out=False)
    except subprocess.TimeoutExpired:
        record.update(exit_code=None, timed_out=True)
record['duration_seconds'] = time.time() - start
output.with_suffix('.json').write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps({key:record[key] for key in ['command','exit_code','timed_out','duration_seconds','stdout_path','stderr_path','source_sha256']}))
