#!/usr/bin/env python3
"""Render-only checks of logs.stdoutFormat: the default text keeps the rendered Deployment unchanged."""
from pathlib import Path
import subprocess

CHART = Path(__file__).resolve().parents[1] / 'stable/convertigo'


def render(*options):
    return subprocess.run(['helm', 'template', 'logs', str(CHART), '--set-string',
                           'nocodestudio.version=fixture-published-release', '--show-only',
                           'templates/C8Odeployment.yaml', *options], text=True, capture_output=True)


default = render()
assert default.returncode == 0, default.stderr
assert 'name: LOG_STDOUT\n' in default.stdout and 'LOG_STDOUT_FORMAT' not in default.stdout
for same in (('--set', 'logs.stdoutFormat=text'), ('--set', 'logs.stdoutFormat=TEXT'), ('--set', 'logs=null')):
    assert render(*same).stdout == default.stdout, same
json = render('--set', 'logs.stdoutFormat=json').stdout
assert '- name: LOG_STDOUT\n              value: "true"\n            - name: LOG_STDOUT_FORMAT\n              value: json\n' in json
assert json.replace('            - name: LOG_STDOUT_FORMAT\n              value: json\n', '') == default.stdout
ecs = render('--set', 'logs.stdoutFormat=JSON-ECS').stdout
assert ecs.replace('            - name: LOG_STDOUT_FORMAT\n              value: json-ecs\n', '') == default.stdout
invalid = render('--set', 'logs.stdoutFormat=xml')
assert invalid.returncode != 0 and 'logs.stdoutFormat must be text, json or json-ecs' in invalid.stderr
print('PASS logs.stdoutFormat: text default unchanged, json and json-ecs add LOG_STDOUT_FORMAT, other values rejected', flush=True)
