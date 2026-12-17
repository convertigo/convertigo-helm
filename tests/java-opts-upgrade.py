#!/usr/bin/env python3
"""JAVA_OPTS of the Convertigo container follows the values on an upgrade, except established credentials.

Rendering only, against a loopback-only, GET-only synthetic Kubernetes API that simulates lookup: no kubeconfig,
cluster, container or real credential is used. Every password is generated at test time and never printed.
"""
import base64
import gzip
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import secrets
import subprocess
import tarfile
import tempfile
import threading
from urllib.parse import urlparse
import yaml

ROOT = Path(__file__).resolve().parents[1]
CHART = ROOT / 'stable/convertigo'
BASE_847 = '6d49543'  # Published 8.4.7: credentials composed into JAVA_OPTS, before generated Secrets.
BASE_848 = '727ec5e'  # Published 8.4.8: JAVA_OPTS copied as a whole from the running Deployment.
NAME, NS = 'javaopts', 'fixture'
FULL = NAME + '-convertigo'
KIND = {'Pod': ('v1', 'pods'), 'Secret': ('v1', 'secrets'), 'ConfigMap': ('v1', 'configmaps'),
        'PersistentVolumeClaim': ('v1', 'persistentvolumeclaims'), 'Service': ('v1', 'services'),
        'ServiceAccount': ('v1', 'serviceaccounts'), 'Deployment': ('apps/v1', 'deployments'),
        'StatefulSet': ('apps/v1', 'statefulsets'), 'Ingress': ('networking.k8s.io/v1', 'ingresses'),
        'PodDisruptionBudget': ('policy/v1', 'poddisruptionbudgets')}


class API(BaseHTTPRequestHandler):
    objects = {}
    writes = 0

    def log_message(self, *args):
        pass

    def do_POST(self):
        type(self).writes += 1
        self.send_error(405)
    do_PUT = do_PATCH = do_DELETE = do_POST

    def do_GET(self):
        path = urlparse(self.path).path
        if path == '/version':
            body = {'major': '1', 'minor': '33', 'gitVersion': 'v1.33.0'}
        elif path == '/api':
            body = {'apiVersion': 'v1', 'kind': 'APIVersions', 'versions': ['v1']}
        elif path == '/apis':
            body = {'apiVersion': 'v1', 'kind': 'APIGroupList', 'groups': [
                {'name': g, 'versions': [{'groupVersion': g + '/v1', 'version': 'v1'}],
                 'preferredVersion': {'groupVersion': g + '/v1', 'version': 'v1'}}
                for g in ['apps', 'networking.k8s.io', 'policy']]}
        elif path in ['/api/v1', '/apis/apps/v1', '/apis/networking.k8s.io/v1', '/apis/policy/v1']:
            version = path.removeprefix('/api/').removeprefix('/apis/')
            body = {'apiVersion': 'v1', 'kind': 'APIResourceList', 'groupVersion': version, 'resources': [
                {'name': plural, 'singularName': '', 'namespaced': True, 'kind': kind, 'verbs': ['get', 'list']}
                for kind, (ver, plural) in KIND.items() if ver == version]}
        elif path in self.objects:
            body = self.objects[path]
        elif path.endswith('/secrets'):
            body = {'apiVersion': 'v1', 'kind': 'SecretList', 'metadata': {'resourceVersion': '1'},
                    'items': [v for k, v in self.objects.items()
                              if k.startswith(path + '/') and v.get('type') == 'helm.sh/release.v1']}
        elif path.endswith('/namespaces/' + NS):
            body = {'apiVersion': 'v1', 'kind': 'Namespace', 'metadata': {'name': NS}}
        else:
            self.send_response(404)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'apiVersion': 'v1', 'kind': 'Status', 'status': 'Failure',
                                         'reason': 'NotFound', 'code': 404}).encode())
            return
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())


def path_for(d):
    v, p = KIND[d['kind']]
    return ('/api/' + v if v == 'v1' else '/apis/' + v) + '/namespaces/' + NS + '/' + p + '/' + d['metadata']['name']


def docs(text):
    return [d for d in yaml.safe_load_all(text) if d]


def convertigo(ds):
    return next(d for d in ds if d['kind'] == 'Deployment' and d['metadata']['name'] == FULL + '-convertigo')


def env(d):
    return d['spec']['template']['spec']['containers'][0].get('env', [])


def java_opts(ds):
    return next(e['value'] for e in env(convertigo(ds)) if e['name'] == 'JAVA_OPTS').split()


def option(opts, name):
    """Values of a -D option, in order; compared, never printed."""
    return [o.split('=', 1)[1] if '=' in o else '' for o in opts if o.split('=', 1)[0] == '-D' + name]


def deep(v):
    return json.loads(json.dumps(v))


with tempfile.TemporaryDirectory(prefix='helm-java-opts-') as tmp:
    directory = Path(tmp)
    charts = {}
    for base in [BASE_847, BASE_848]:
        archive = subprocess.check_output(['git', 'archive', base, 'stable/convertigo'], cwd=ROOT)
        with tarfile.open(fileobj=io.BytesIO(archive)) as t:
            t.extractall(directory / base, filter='data')
        charts[base] = directory / base / 'stable/convertigo'
    server = ThreadingHTTPServer(('127.0.0.1', 0), API)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    kube = directory / 'kubeconfig'
    kube.write_text(yaml.safe_dump({'apiVersion': 'v1', 'kind': 'Config',
        'clusters': [{'name': 'fixture', 'cluster': {'server': 'http://127.0.0.1:' + str(server.server_port)}}],
        'contexts': [{'name': 'fixture', 'context': {'cluster': 'fixture', 'user': 'fixture', 'namespace': NS}}],
        'current-context': 'fixture', 'users': [{'name': 'fixture', 'user': {}}]}))
    kube.chmod(0o600)
    environ = dict(os.environ, KUBECONFIG=str(kube), HELM_DRIVER='secret')

    def call(command):
        p = subprocess.run(command, env=environ, capture_output=True, text=True)
        if p.returncode:
            # Rendered values hold test passwords: keep them out of the console.
            failure = Path(tempfile.gettempdir()) / 'helm-java-opts-failure-private.txt'
            failure.write_text(p.stdout + p.stderr)
            failure.chmod(0o600)
            raise AssertionError('Helm command failed; inspect the private temporary failure file')
        return p.stdout

    def values_file(values):
        values = deep(values)
        values.setdefault('nocodestudio', {}).setdefault('version', 'fixture-published-release')
        f = directory / 'values.yaml'
        f.write_text(yaml.safe_dump(values))
        f.chmod(0o600)
        return str(f)

    def render(values, upgrade, chart=CHART):
        return docs(call(['helm', 'template', NAME, str(chart), '-n', NS, '-f', values_file(values),
                          *(['--is-upgrade'] if upgrade else []), '--dry-run=server',
                          '--disable-openapi-validation']))

    def install(values, chart=CHART):
        """Render a new installation and make it the live state of the synthetic API."""
        API.objects = {}
        fresh = render(values, False, chart)
        for d in fresh:
            if d['kind'] in KIND:
                API.objects[path_for(d)] = d
        return fresh

    def notes(values):
        """NOTES.txt of a server dry-run upgrade, from a synthetic Helm release of the live state."""
        release = {'name': NAME, 'namespace': NS, 'version': 1,
                   'info': {'status': 'deployed', 'description': 'Synthetic fixture'},
                   'chart': {'metadata': yaml.safe_load((CHART / 'Chart.yaml').read_text()), 'values': {}},
                   'config': {}, 'manifest': '---\n'.join(yaml.safe_dump(d) for d in API.objects.values())}
        data = base64.b64encode(gzip.compress(json.dumps(release).encode())).decode()
        secret = {'apiVersion': 'v1', 'kind': 'Secret', 'type': 'helm.sh/release.v1',
                  'metadata': {'name': 'sh.helm.release.v1.' + NAME + '.v1', 'namespace': NS,
                               'labels': {'owner': 'helm', 'name': NAME, 'status': 'deployed', 'version': '1'}},
                  'data': {'release': base64.b64encode(data.encode()).decode()}}
        API.objects[path_for(secret)] = secret
        try:
            result = json.loads(call(['helm', 'upgrade', NAME, str(CHART), '-n', NS, '-f', values_file(values),
                                      '--dry-run=server', '--disable-openapi-validation', '-o', 'json']))
        finally:
            del API.objects[path_for(secret)]
        return result['info'].get('notes', '')

    def refused(values):
        """Error of an upgrade rendering that must stop."""
        p = subprocess.run(['helm', 'template', NAME, str(CHART), '-n', NS, '-f', values_file(values), '--is-upgrade',
                            '--dry-run=server', '--disable-openapi-validation'], env=environ, capture_output=True, text=True)
        assert p.returncode, 'Rendering accepted another password for an embedded server'
        return p.stdout + p.stderr

    def workloads(ds):
        return {(d['kind'], d['metadata']['name']): [c.get('env', []) for c in d['spec']['template']['spec']['containers']]
                for d in ds if d['kind'] in ['Deployment', 'StatefulSet']}

    def unchanged(values):
        """Same values on the live state: every container environment stays as it runs, JAVA_OPTS included."""
        live = workloads(install(values))
        assert workloads(render(values, True)) == live, 'Upgrade without value changes is not empty'

    try:
        passphrase, admin = secrets.token_hex(24), secrets.token_hex(24)
        sentinel_password = secrets.token_hex(24)
        extra = ['-Dconvertigo.engine.fixture.flag=one', '-Xss2m',
                 '-Dconvertigo.engine.crypto.passphrase=' + passphrase,
                 '-Dconvertigo.engine.admin.password=' + admin]
        embedded = {'redis': {'enabled': True}, 'additionalJavaOpts': extra}
        external_sentinel = {'redis': {'enabled': False}, 'sessionStore': {'mode': 'redis', 'redis': {
            'topology': 'sentinel', 'database': 1, 'password': sentinel_password,
            'sentinel': {'master': 'mymaster', 'nodes': ['redis-node-0.fixture:26379', 'redis-node-1.fixture:26379',
                                                         'redis-node-2.fixture:26379']}}}}

        # New installation: the values only.
        API.objects = {}
        opts = java_opts(render(embedded, False))
        assert option(opts, 'convertigo.engine.fixture.flag') == ['one'] and '-Xss2m' in opts
        assert option(opts, 'convertigo.engine.crypto.passphrase') == [passphrase]
        assert option(opts, 'convertigo.engine.session.redis.host') == [FULL + '-redis']
        opts = java_opts(render(external_sentinel, False))
        assert option(opts, 'convertigo.engine.session.redis.topology') == ['sentinel']
        assert option(opts, 'convertigo.engine.session.redis.database') == ['1']
        assert option(opts, 'convertigo.engine.session.redis.password') == [sentinel_password]
        print('PASS new installation: JAVA_OPTS composed from the values')

        # Upgrade without value changes: no difference with the 8.4.8 chart, which copies the running JAVA_OPTS.
        for values in [{}, embedded, external_sentinel, {'redis': {'enabled': True, 'sentinel': {'enabled': True}}},
                       {'redis': {'enabled': True, 'auth': {'enabled': False}}, 'sharedWorkspaceSync': {'enabled': True}}]:
            unchanged(values)
            assert notes(values).find('These credentials keep their value') < 0, 'Credentials reported without changes'
        print('PASS upgrade without value changes: every container environment unchanged, no credential reported')

        # Upgrade with additionalJavaOpts changed: applied, where 8.4.8 kept the running JAVA_OPTS.
        install(embedded)
        changed = deep(embedded)
        changed['additionalJavaOpts'] = ['-Dconvertigo.engine.fixture.flag=two', '-Dconvertigo.engine.fixture.added=yes',
                                         '-Dconvertigo.engine.crypto.passphrase=' + passphrase,
                                         '-Dconvertigo.engine.admin.password=' + admin]
        opts = java_opts(render(changed, True))
        assert option(opts, 'convertigo.engine.fixture.flag') == ['two'], 'additionalJavaOpts change not applied'
        assert option(opts, 'convertigo.engine.fixture.added') == ['yes'] and '-Xss2m' not in opts
        assert option(java_opts(render(changed, True, charts[BASE_848])), 'convertigo.engine.fixture.flag') == ['one']
        print('PASS upgrade with additionalJavaOpts changed: options added, changed and removed')

        # Upgrade with sessionStore changed: embedded Redis to an external Sentinel, database 1.
        install(embedded)
        moved = deep(external_sentinel)
        moved['additionalJavaOpts'] = extra
        upgraded = render(moved, True)
        opts = java_opts(upgraded)
        assert option(opts, 'convertigo.engine.session.redis.topology') == ['sentinel']
        assert option(opts, 'convertigo.engine.session.redis.sentinel.master') == ['mymaster']
        assert option(opts, 'convertigo.engine.session.redis.database') == ['1']
        assert option(opts, 'convertigo.engine.session.redis.password') == [sentinel_password]
        assert option(opts, 'convertigo.engine.session.redis.host') == []
        assert option(java_opts(render(moved, True, charts[BASE_848])), 'convertigo.engine.session.redis.topology') == ['single']
        # External Sentinel to a Redis without password: the previous password is not sent to the new store.
        install(external_sentinel)
        single = {'redis': {'enabled': False}, 'sessionStore': {'mode': 'redis', 'redis': {
            'host': 'redis-single.fixture', 'port': 6380}}}
        opts = java_opts(render(single, True))
        assert option(opts, 'convertigo.engine.session.redis.topology') == ['single']
        assert option(opts, 'convertigo.engine.session.redis.password') == []
        assert option(opts, 'convertigo.engine.session.redis.database') == []
        # Changed sessionStore.redis settings on the same store, password rotation included.
        rotated, rotated_password = deep(external_sentinel), secrets.token_hex(24)
        rotated['sessionStore']['redis'].update(database=2, password=rotated_password, readinessGrace=90)
        install(external_sentinel)
        opts = java_opts(render(rotated, True))
        assert option(opts, 'convertigo.engine.session.redis.database') == ['2']
        assert option(opts, 'convertigo.engine.session.redis.password') == [rotated_password]
        assert option(opts, 'convertigo.engine.session.redis.readiness.grace') == ['90']
        print('PASS upgrade with sessionStore.redis changed: new store and settings applied, no stale password')

        # Credentials given by the values apply: rotation in additionalJavaOpts, external database included.
        install(embedded)
        rotated = deep(embedded)
        new_passphrase, new_admin = secrets.token_hex(24), secrets.token_hex(24)
        rotated['additionalJavaOpts'] = ['-Dconvertigo.engine.crypto.passphrase=' + new_passphrase,
                                         '-Dconvertigo.engine.admin.password=' + new_admin]
        opts = java_opts(render(rotated, True))
        assert option(opts, 'convertigo.engine.crypto.passphrase') == [new_passphrase], 'Passphrase rotation ignored'
        assert option(opts, 'convertigo.engine.admin.password') == [new_admin], 'Password rotation ignored'
        assert 'These credentials keep their value' not in notes(rotated)
        database = lambda user, password: {'additionalJavaOpts': [
            '-Dconvertigo.engine.billing.persistence.jdbc.username=' + user,
            '-Dconvertigo.engine.billing.persistence.jdbc.password=' + password,
            '-Dconvertigo.engine.billing.persistence.jdbc.url=jdbc:postgresql://billing.fixture/billing']}
        external_password, rotated_password = secrets.token_hex(24), secrets.token_hex(24)
        install(database('billing_one', external_password))
        opts = java_opts(render(database('billing_two', rotated_password), True))
        assert option(opts, 'convertigo.engine.billing.persistence.jdbc.username') == ['postgres', 'billing_two']
        assert option(opts, 'convertigo.engine.billing.persistence.jdbc.password') == [rotated_password]
        print('PASS credentials given by the values applied: rotation in additionalJavaOpts, external database')

        # Credentials the values do not give, or give empty, keep their running value.
        for configuration in [{'redis': {'enabled': True}},
                              {'redis': {'enabled': True}, 'additionalJavaOpts': ['-Dconvertigo.engine.admin.password=']}]:
            install(embedded)
            opts = java_opts(render(configuration, True))
            assert option(opts, 'convertigo.engine.crypto.passphrase') == [passphrase], 'Passphrase not kept'
            assert option(opts, 'convertigo.engine.admin.password') == [admin], 'Password not kept'
            assert option(opts, 'convertigo.engine.fixture.flag') == [] and '-Xss2m' not in opts
            text = notes(configuration)
            assert 'convertigo.engine.admin.password' in text and 'convertigo.engine.crypto.passphrase' in text
            assert passphrase not in text and admin not in text, 'NOTES.txt shows a credential value'
        # A manual change of the running JAVA_OPTS: its credential stays, its other options follow the values.
        install(embedded)
        manual_password = secrets.token_hex(24)
        live = convertigo(list(API.objects.values()))
        for e in env(live):
            if e['name'] == 'JAVA_OPTS':
                e['value'] += ' -Dconvertigo.engine.fixture.manual=yes -Dconvertigo.engine.fixture.manual.password=' + manual_password
        opts = java_opts(render(embedded, True))
        assert option(opts, 'convertigo.engine.fixture.manual') == []
        assert option(opts, 'convertigo.engine.fixture.manual.password') == [manual_password]
        assert 'convertigo.engine.fixture.manual.password' in notes(embedded)
        # The billing database account composed by the chart keeps its running value.
        install({})
        opts = java_opts(render({'timescaledb': {'user': 'another_user'}}, True))
        assert option(opts, 'convertigo.engine.billing.persistence.jdbc.username') == ['postgres']
        assert 'convertigo.engine.billing.persistence.jdbc.username' in notes({'timescaledb': {'user': 'another_user'}})
        print('PASS credentials absent or empty in the values kept, names reported only; manual options dropped')

        # Release installed by 8.4.7: CouchDB, billing and embedded Redis passwords composed into JAVA_OPTS.
        legacy = {'publicAddr': 'fixture.invalid', 'additionalJavaOpts': extra,
                  'redis': {'enabled': True, 'auth': {'enabled': True, 'password': secrets.token_hex(24)}},
                  'timescaledb': {'password': secrets.token_hex(24), 'billing_password': secrets.token_hex(24)},
                  'baserow': {'baserow_password': secrets.token_hex(24)}, 'couchdb': {'password': secrets.token_hex(24)}}
        before = java_opts(install(legacy, charts[BASE_847]))
        names = ['convertigo.engine.fullsync.couch.username', 'convertigo.engine.fullsync.couch.password',
                 'convertigo.engine.billing.persistence.jdbc.username', 'convertigo.engine.billing.persistence.jdbc.password',
                 'convertigo.engine.session.redis.password', 'convertigo.engine.crypto.passphrase',
                 'convertigo.engine.admin.password']
        assert all(len(option(before, n)) == 1 for n in names)
        # Same values: the running JAVA_OPTS as is, although this chart composes its options in another order.
        # localWork, enabled by default since 8.5, adds its option: left out here, checked just after.
        same = deep(legacy)
        same['localWork'] = {'enabled': False}
        assert java_opts(render(same, True)) == before, 'Release of 8.4.7 changed without value changes'
        # localWork by default: its directory added, the other options the same, in the order of this chart.
        upgraded = java_opts(render(legacy, True))
        assert option(upgraded, 'convertigo.engine.local_work.directory') == ['/tmp/convertigo-work']
        assert sorted(o for o in upgraded if not o.startswith('-Dconvertigo.engine.local_work.directory=')) == sorted(before)
        # Saved values without the passwords (chart defaults since then) and a changed option.
        minimal = {'publicAddr': 'fixture.invalid', 'redis': {'enabled': True},
                   'additionalJavaOpts': ['-Dconvertigo.engine.fixture.flag=two']}
        after = java_opts(render(minimal, True))
        assert all(option(after, n) == option(before, n) for n in names), 'Established credential changed'
        assert option(after, 'convertigo.engine.fixture.flag') == ['two'] and '-Xss2m' not in after
        # Composed in the order of this chart: kept as is above only because the options were the same.
        position = lambda opts, name: next(i for i, o in enumerate(opts) if o.startswith('-D' + name + '='))
        assert position(before, names[1]) < position(before, 'convertigo.engine.billing.persistence.jdbc.url')
        assert position(after, names[1]) > position(after, 'convertigo.engine.billing.persistence.jdbc.url')
        # Values giving passwords: the running ones apply, a rotation in additionalJavaOpts too; accounts are kept.
        given = deep(legacy)
        given['couchdb']['admin'] = 'another_admin'
        given['additionalJavaOpts'] = ['-Dconvertigo.engine.admin.password=' + new_admin]
        after = java_opts(render(given, True))
        assert all(option(after, n) == option(before, n) for n in names[:5]), 'Established credential changed'
        assert option(after, 'convertigo.engine.admin.password') == [new_admin], 'Password rotation ignored'
        assert option(after, 'convertigo.engine.crypto.passphrase') == [passphrase]
        # Another password for an embedded server stops the rendering, naming the option without any value.
        for key, field, value_name in [('couchdb', 'password', names[1]), ('timescaledb', 'password', names[3]),
                                       ('redis', 'auth', 'convertigo.engine.session.redis.password')]:
            changed = deep(legacy)
            if key == 'redis':
                changed['redis']['auth']['password'] = secrets.token_hex(24)
                source = 'redis.auth.password'
            else:
                changed[key][field] = secrets.token_hex(24)
                source = key + '.' + field
            error = refused(changed)
            assert value_name in error and source in error, 'The error does not name the option'
            assert 'do not change this password' in error and 'Changing an established password' in error
            secrets_given = [legacy['couchdb']['password'], legacy['timescaledb']['password'],
                             legacy['redis']['auth']['password'], changed['couchdb']['password'],
                             changed['timescaledb']['password'], changed['redis']['auth']['password']]
            assert not any(v in error for v in secrets_given), 'The error shows a password'
        print('PASS release of 8.4.7: established passwords kept or refused when changed, accounts kept, rest applied')
        assert API.writes == 0, 'Fixture API was mutated'
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
