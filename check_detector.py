"""Run the public Open Circuit Detector CLI against our synthetic pair."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

detector = Path(sys.argv[1]).resolve() / 'main.py'
study = Path(__file__).resolve().parent / 'study'
with tempfile.TemporaryDirectory() as folder:
    for case, expected in [('connected', []), ('open', [('right', 'DC_FLOATING_NODE')])]:
        report = Path(folder) / (case+'.json')
        result = subprocess.run([sys.executable, str(detector), str(study/(case+'.sp')),
                                 '-j', str(report), '-q'], cwd=folder)
        if result.returncode not in (0, 2):
            raise RuntimeError(f"Detector failed on {case}")
        issues = [(i['node'],i['type']) for i in json.loads(report.read_text())['issues']]
        if issues != expected:
            raise AssertionError((case, issues, expected))
        print(case, issues)
