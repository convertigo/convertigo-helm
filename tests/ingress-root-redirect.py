#!/usr/bin/env python3
"""Root redirect of the Ingress: a single Ingress declares each host and path, as the ingress-nginx admission webhook
requires, and redirects / with the app-root annotation. The upgrade from a chart with the second Ingress is checked
against a loopback-only, GET-only synthetic Kubernetes API (lookup of that Ingress). No cluster or account is used.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
from urllib.parse import urlparse
import yaml

ROOT = Path(__file__).resolve().parents[1]
CHART = ROOT / 'stable/convertigo'
NAME, NS = 'rr', 'fixture'
OFFLINE = dict(os.environ, KUBECONFIG='/dev/null')
VERSION = ('--set-string', 'nocodestudio.version=fixture-published-release')
APP_ROOT = 'nginx.ingress.kubernetes.io/app-root'
CANARY = 'nginx.ingress.kubernetes.io/canary'


def helm(*args, env=OFFLINE, check=True):
    p = subprocess.run(['helm', 'template', NAME, str(CHART), '-n', NS, *VERSION, *args], env=env, capture_output=True, text=True)
    if check and p.returncode:
        raise AssertionError('helm template failed: ' + p.stderr.strip().splitlines()[-1])
    return p


def ingresses(*args, **kwargs):
    return {d['metadata']['name']: d for d in yaml.safe_load_all(helm(*args, **kwargs).stdout) if d and d['kind'] == 'Ingress'}


def routes(found):
    declared = [(rule['host'], path['path'].rstrip('/') or '/') for i in found.values() for rule in i['spec']['rules']
                for path in rule['http']['paths']]
    # ingress-nginx refuses an Ingress whose host and path another Ingress already declares, whatever the path type.
    assert len(declared) == len(set(declared)), 'host and path declared twice: %s' % declared
    return declared


# 1. Defaults and every values file of the repository: each host and path declared once, / redirected by app-root.
files = sorted(p for d in ['providers', 'examples', 'tests/fixtures'] for p in (ROOT / d).rglob('*.yaml')
               if 'values' in p.name or p.parent.name == 'fixtures')
for case in [()] + [('-f', str(f)) for f in files]:
    routes(ingresses(*case))
default = ingresses()
assert list(default) == [NAME + '-convertigo']
main = default[NAME + '-convertigo']
assert routes(default) == [('localhost', '/'), ('localhost', '/convertigo')]
assert main['metadata']['annotations'][APP_ROOT] == '/convertigo/' and CANARY not in main['metadata']['annotations']
print('PASS a single Ingress declares each host and path, for the defaults and', len(files), 'repository values files', flush=True)

# 2. Settings kept: custom path, redirect disabled, legacy values without the keys, Ingress disabled.
assert ingresses('--set', 'rootRedirect=/convertigo/admin/')[NAME + '-convertigo']['metadata']['annotations'][APP_ROOT] == '/convertigo/admin/'
assert APP_ROOT not in ingresses('--set', 'ingress.rootRedirectEnabled=false')[NAME + '-convertigo']['metadata']['annotations']
legacy = ingresses('--set', 'rootRedirect=null', '--set', 'ingress.rootRedirectEnabled=null')
assert list(legacy) == [NAME + '-convertigo'] and legacy[NAME + '-convertigo']['metadata']['annotations'][APP_ROOT] == '/convertigo/'
assert not ingresses('--set', 'ingress.enabled=false')
# ingress-nginx ignores an absolute URL in app-root: refused at render rather than a silent missing redirect.
failed = helm('--set', 'rootRedirect=https://example.com/convertigo/', check=False)
assert failed.returncode and 'rootRedirect must be a path' in failed.stderr
print('PASS custom, disabled and legacy root redirect, absolute URL refused', flush=True)


# 3. Upgrade from a chart with the second Ingress: the main one is accepted meanwhile (disabled canary), then plain.
class API(BaseHTTPRequestHandler):
    objects = {}
    writes = 0
    groups = {'v1': ['secrets', 'services', 'configmaps', 'persistentvolumeclaims', 'serviceaccounts', 'pods'],
              'apps/v1': ['deployments', 'statefulsets'], 'networking.k8s.io/v1': ['ingresses']}
    kind = {'secrets': 'Secret', 'services': 'Service', 'configmaps': 'ConfigMap', 'persistentvolumeclaims': 'PersistentVolumeClaim',
            'serviceaccounts': 'ServiceAccount', 'pods': 'Pod', 'deployments': 'Deployment', 'statefulsets': 'StatefulSet',
            'ingresses': 'Ingress'}

    def log_message(self, *args):
        pass

    def do_POST(self):
        type(self).writes += 1
        self.send_error(405)
    do_PUT = do_PATCH = do_DELETE = do_POST

    def reply(self, code, body):
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def do_GET(self):
        path = urlparse(self.path).path
        if path == '/version':
            return self.reply(200, {'major': '1', 'minor': '33', 'gitVersion': 'v1.33.0'})
        if path == '/api':
            return self.reply(200, {'kind': 'APIVersions', 'versions': ['v1']})
        if path == '/apis':
            return self.reply(200, {'kind': 'APIGroupList', 'groups': [
                {'name': g.split('/')[0], 'versions': [{'groupVersion': g, 'version': 'v1'}], 'preferredVersion': {'groupVersion': g, 'version': 'v1'}}
                for g in self.groups if g != 'v1']})
        for version, plurals in self.groups.items():
            if path == ('/api/' if version == 'v1' else '/apis/') + version:
                return self.reply(200, {'kind': 'APIResourceList', 'groupVersion': version, 'resources': [
                    {'name': p, 'singularName': '', 'namespaced': True, 'kind': self.kind[p], 'verbs': ['get', 'list']} for p in plurals]})
        if path in self.objects:
            return self.reply(200, self.objects[path])
        if path.endswith('/secrets'):
            return self.reply(200, {'kind': 'SecretList', 'metadata': {'resourceVersion': '1'}, 'items': []})
        if path.endswith('/namespaces/' + NS):
            return self.reply(200, {'kind': 'Namespace', 'metadata': {'name': NS}})
        self.reply(404, {'kind': 'Status', 'status': 'Failure', 'reason': 'NotFound', 'code': 404})


server = ThreadingHTTPServer(('127.0.0.1', 0), API)
threading.Thread(target=server.serve_forever, daemon=True).start()
with tempfile.TemporaryDirectory(prefix='ingress-root-api-') as tmp:
    kube = Path(tmp) / 'kubeconfig'
    kube.write_text(yaml.safe_dump({'apiVersion': 'v1', 'kind': 'Config', 'current-context': 'fixture',
                                    'clusters': [{'name': 'fixture', 'cluster': {'server': 'http://127.0.0.1:%d' % server.server_port}}],
                                    'contexts': [{'name': 'fixture', 'context': {'cluster': 'fixture', 'user': 'fixture', 'namespace': NS}}],
                                    'users': [{'name': 'fixture', 'user': {}}]}))
    kube.chmod(0o600)
    live = ('--dry-run=server', '--disable-openapi-validation')
    env = dict(os.environ, KUBECONFIG=str(kube), HELM_DRIVER='secret')
    old_root = '/apis/networking.k8s.io/v1/namespaces/%s/ingresses/%s-convertigo-root' % (NS, NAME)
    try:
        API.objects = {old_root: {'apiVersion': 'networking.k8s.io/v1', 'kind': 'Ingress',
                                  'metadata': {'name': NAME + '-convertigo-root', 'namespace': NS}}}
        transition = ingresses(*live, env=env)
        assert list(transition) == [NAME + '-convertigo']
        assert transition[NAME + '-convertigo']['metadata']['annotations'][CANARY] == 'false'
        API.objects = {}
        after = ingresses(*live, env=env)[NAME + '-convertigo']['metadata']['annotations']
        assert CANARY not in after and after[APP_ROOT] == '/convertigo/'
        assert API.writes == 0
    finally:
        server.shutdown()
print('PASS upgrade from the second Ingress: disabled canary only while it exists', flush=True)
