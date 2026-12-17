# Convertigo Low Code / No Code Platform

[Convertigo](https://www.convertigo.com) Open Source Low Code & No Code application platform for Enterprises

## Requirements

Kubernetes: `>=1.21.0-0`

## Install Chart for OCI repo

```console
helm repo add convertigo https://convertigo-helm-charts.s3.eu-west-3.amazonaws.com
helm install [RELEASE NAME] convertigo/convertigo --version x.y.z
```
## Applying custom values

You can download a sample values.yaml file [here](https://raw.githubusercontent.com/convertigo/convertigo-helm/refs/heads/master/stable/convertigo/values.yaml), 
then use the 

```console
helm install [RELEASE NAME] convertigo/convertigo --version x.y.z  -f values.yaml
```
 Command to install the chart with custom values .

## Values definitions

Find below the values.yaml customization options : 

| name                              | default                | usage |
|-----------------------------------|------------------------|-------|
| replicaCount                      | 1                      | Number of Convertigo workers to run. One worker will handle from 100 to 200 simultaneous users. |
| image.repository                  | convertigo             | The Docker image repository (the Docker Official Image). Customize if you want to use another repository. |
| image.tag                         |                        | The Docker image tag. Customize if you want to use a specific version. Default is the Chart app version. |
| image.pullPolicy                  | IfNotPresent           | Image pull policy. The hotfix and develop branches of this repository use `convertigo/convertigo-ci` with the tag of the branch and `Always`; published charts use the official image. |
| image.jxmx                        | 1024                   | The Java memory size in MB for a worker pod. 1024 MB is recommended. Increase this value to handle more users per worker, but it will use more memory resources from the cluster. |
| additionalJavaOpts                | []                     | Extra lines appended to `JAVA_OPTS`, allowing custom JVM flags or overrides for bundled properties. Applied on upgrades too; a credential left out keeps its running value: see [JAVA_OPTS on upgrade](#java_opts-on-upgrade). |
| logs.stdoutFormat                 | text                   | Format of the engine logs on the pod standard output: `text` (the lines of `engine.log`), `json` (one JSON object per line, Convertigo 8.4.8+) or `json-ecs` (the same lines with the Elastic Common Schema field names). See [Logs, cache, and shared workspace](#logs-cache-and-shared-workspace). |
| extraVolumes                      | []                     | Extra volumes mounted on the Convertigo pod, for example Redis TLS secrets. |
| extraVolumeMounts                 | []                     | Extra volume mounts for the Convertigo container. |
| extraContainers / extraInitContainers | []                 | Additional containers of the Convertigo pod, for example a Vault agent writing secrets to a shared volume. |
| workspaceOwnershipInit.enabled     | true                   | Run the built-in root init container that prepares `/workspace` ownership. Disable when the runtime UID can already write the volume, for example with supported `fsGroup` permissions. Does not disable `extraInitContainers`. See [Non-root deployments](#non-root-deployments). |
| sessionStore.mode                 | auto                   | Session store mode: `auto` (redis if enabled, otherwise tomcat), `tomcat` (sticky sessions), or `redis` (stateless). |
| sessionStore.redis.*              |                        | Optional Redis client settings used when `sessionStore.mode=redis` and `redis.enabled=false`. |
| sessionStore.redis.topology       | single                 | `single` or `sentinel`. Sentinel requires Convertigo 8.4.7+ and an external Redis/Sentinel deployment. |
| sessionStore.redis.sentinel.master |                       | Monitored master name declared in Sentinel (required in sentinel mode). |
| sessionStore.redis.sentinel.nodes | []                     | Sentinel seed addresses as a YAML list of `host:port` (or comma-separated string). Required in sentinel mode. |
| sessionStore.redis.sentinel.username |                     | Optional Sentinel ACL username, distinct from the Redis data username. |
| sessionStore.redis.sentinel.password |                     | Optional Sentinel password. Empty: use the Redis data password if Sentinel requires authentication. |
| sessionStore.redis.startupFallback |                       | Convertigo 8.4.7+. Behavior when Redis is unreachable at startup: `none` (default: retry in background, pod not ready meanwhile, ready by itself once Redis is reachable) or `tomcat` (local sessions until the pod restarts, no retry). See [Redis unreachable at startup](#redis-unreachable-at-startup). |
| sessionStore.redis.readinessGrace |                        | Convertigo 8.4.7+. Seconds Redis can be unreachable, once connected, before the pod becomes not ready (default 60, covers a Sentinel failover). |
| progressDeadlineSeconds           |                        | Seconds a rollout waits for ready pods before being reported as failed (Kubernetes default 600). |
| sessionStore.redis.ssl.*          |                        | Optional Redis TLS/mTLS client settings: truststore, keystore, verification mode, and protocols. |
| sharedWorkspaceSync.enabled       | false                  | Enable runtime synchronization between instances that share the same Convertigo workspace. Recommended for multi-replica `ReadWriteMany` deployments. |
| webStudio                         |                        | Convertigo 8.5.0+. Web Studio in the administration console (`web_studio`): `disabled` or `enabled`. Empty: the administrators decide in the configuration, disabled at first. A value: imposed, the configuration cannot change it. |
| serverBuild                       |                        | Convertigo 8.5.0+. What the server builds (`server_build`), each level including those before it: `none`, `sources` (Java sources of the projects), `studio` (builds started from the web Studio: nodejs, npm packages, applications), `all` (applications deployed without their build, built at startup). Empty: the administrators decide in the configuration, `none` at first. A value: imposed. |
| redis.enabled                     | false                  | Deploy the embedded standalone Redis service. When false, use `sessionStore.mode=redis` and `sessionStore.redis.*` to configure external Redis. |
| redis.auth.enabled                | true                   | Enable Redis AUTH for the embedded Redis. |
| redis.auth.password | | Historical values remain accepted; managed Redis credentials use generated or existing Secrets. |
| redis.auth.existingSecret         |                        | Existing secret holding the Redis password (key `redis.auth.existingSecretPasswordKey`, default `redis-password`), used instead of `redis.auth.password`. |
| redis.auth.passwordFile           |                        | File holding the Redis password, provided in the Redis and Convertigo pods by your own volumes (for example a Vault agent). Leading and trailing CR/LF are removed. Used instead of `password` and `existingSecret`. |
| redis.tls.enabled                 | false                  | Enable TLS on the embedded Redis and configure Convertigo to connect with `rediss`. |
| redis.tls.authClients             | true                   | Require client certificates on the embedded Redis when TLS is enabled. Set false for server-side TLS only. |
| redis.tls.existingSecret          |                        | Secret mounted in both Redis and Convertigo pods for Redis TLS/mTLS certificates and Java stores. Empty: the files are provided at `redis.tls.mountPath` by your own volumes. |
| redis.persistence.enabled         | false                  | Enable persistence for the embedded Redis data volume (one volume per pod with Sentinel). |
| redis.sentinel.enabled            | false                  | Convertigo 8.4.7+. Highly available embedded Redis: 3 pods running Redis and Sentinel, automatic failover. See [Embedded Redis Sentinel](#embedded-redis-sentinel). |
| redis.sentinel.replicas / quorum  | 3 / 2                  | Number of Redis + Sentinel pods (at least 3), and Sentinels needed to declare the master down. |
| redis.sentinel.masterName         | convertigo             | Name of the master monitored by Sentinel. |
| redis.sentinel.downAfterMilliseconds | 5000                | Time before an unreachable master is declared down. |
| redis.podAnnotations, podSecurityContext, securityContext, nodeSelector, tolerations, affinity | | Pod settings of the Redis pods. |
| redis.extraVolumes, extraVolumeMounts, extraContainers, extraInitContainers | [] | Additional volumes and containers of the Redis pods, for example a Vault agent. |
| nocodestudio.enable               | true                   | Enable installation of Convertigo No Code Studio (C8oForms projects). |
| nocodestudio.version              | 2.1.23                 | Public GitHub release tag used when archiveUrl is empty. |
| nocodestudio.archiveUrl           | empty                  | Optional complete HTTPS standalone tar URL; private test values must never be committed. |
| nocodestudio.archiveSha256        | empty                  | Optional 64-character hexadecimal SHA-256 of the standalone tar; checked before extraction. |
| publicAddr                        | localhost              | Public hostname used by the ingress rules. |
| publicUrl                         |                        | Full public origin users will use in browsers, including protocol and optional port, without a trailing path. Defaults to `https://publicAddr`. |
| publicDomains                     |                        | Public CORS origins injected into Convertigo `PUBLIC_DOMAINS`. Defaults to `publicUrl`. Use `#` as separator for multiple origins. |
| ingress.enabled                   | true                   | Set to true if you want to deploy an ingress (recommended in most cases). |
| ingress.className                 | nginx                  | Default is Nginx ingress. Ensure that an Nginx controller is deployed in your cluster. |
| ingress.annotations               |                        | Nginx ingress annotations for handling sticky sessions. Convertigo workers need sticky sessions based on route cookies. Default `values.yaml` provides the correct setup. |
| ingress.rootRedirectEnabled       | true                   | Redirect `/` to `rootRedirect` (302, ingress-nginx `app-root` annotation of the single ingress). |
| rootRedirect                      | /convertigo/           | Path `/` redirects to, for the ingress and the Gateway API. It must start with `/`. |
| gateway.enabled                   | false                  | Expose Convertigo through the Gateway API (HTTPRoute) instead of the ingress; requires `ingress.enabled=false`. See [Gateway API](#gateway-api). |
| gateway.parentRefs                | []                     | Existing Gateway the routes attach to (name, namespace, sectionName). |
| gateway.gatewayClassName          | empty                  | When set, the chart creates its own Gateway with HTTP and HTTPS listeners for this GatewayClass. |
| gateway.nginxGatewayFabric.enabled | false                 | NGINX Gateway Fabric 2.6+ only: ClientSettingsPolicy and ProxySettingsPolicy for the route (body size `maxBodySize` 1025m, `bodyTimeout` 300s, `connectTimeout` 5s, `readTimeout` and `sendTimeout` 3600s). See [Gateway API](#gateway-api). |
| tls.secretName                    | convertigo-tls         | TLS Secret of the ingress and of the Gateway created by the chart. |
| tls.selfSigned                    | auto                   | Self-signed certificate generated in `tls.secretName` and kept across upgrades: `auto` for the Gateway created by the chart, `true` also for the ingress, `false` never. Never with a cert-manager issuer annotation or over your own Secret. |
| resources                         | {}                     | Convertigo resources restriction. |
| workspace.persistentVolume.storageClass | ebs-sc           | StorageClass for Convertigo workspace PVC. |
| workspace.persistentVolume.size   | 5Gi                    | PVC size for Convertigo workspace. |
| workspace.accessModes             | ["ReadWriteOnce"]      | AccessModes for Convertigo workspace PVC. |
| timescaledb.enabled               | true                   | Required for usage and license billing. Set to false only if using an external TimescaleDB. |
| timescaledb.image.repository      | timescale/timescaledb  | TimescaleDB image repository. Customize if using another repository. |
| timescaledb.image.tag             | 2.32.0-pg16           | Pinned fresh-install image, PostgreSQL 16. Existing database images are preserved on upgrade. |
| timescaledb.user                  | postgres               | Database username Convertigo will use to connect to TimescaleDB. Customize as needed. |
| timescaledb.password | | Historical values remain accepted; use generated or existing credentials. |
| timescaledb.billing_database      | c8oAnalytics           | Database name for storing usage analytics data. |
| timescaledb.billing_user          | c8oAnalytics           | Username for accessing the billing database. |
| timescaledb.billing_password | | Historical values remain accepted; use generated or existing credentials. |
| timescaledb.persistentVolume.storageClass | ebs-sc         | TimescaleDB PVC storageClass. |
| timescaledb.persistentVolume.size         | 5Gi            | TimescaleDB PVC size. |
| timescaledb.accessModes                   | ["ReadWriteOnce"] | TimescaleDB PVC accessModes. |
| timescaledb.resources                           | {}       | Resources restriction for timescaledb. |
| couchdb.enabled                   | true                   | Set to false when using an external CouchDB instance; skips deploying the bundled database and related resources. |
| couchdb.urlOverride               |                        | Optional full CouchDB URL (including protocol and port) for Convertigo to use instead of the internal service. |
| couchdb.existingSecret            |                        | Name of an existing secret providing CouchDB credentials (same namespace by default). |
| couchdb.existingSecretNamespace | | Credential Secrets must be in the release namespace. |
| couchdb.existingSecretUsernameKey |                        | Key inside the existing secret for the CouchDB username. |
| couchdb.existingSecretPasswordKey | couchdb-password | Password key in the selected Secret. |
| couchdb.existingSecretOptional    | false                  | Set to true to ignore missing/invalid existing secrets and fall back to inline values. |
| couchdb.image.repository          | couchdb                | CouchDB image repository. Customize if using another repository. |
| couchdb.image.tag                 | 3.5                    | CouchDB image tag. Customize if using a specific version. |
| couchdb.admin                     | admin                  | CouchDB admin username. Used for account configuration, offline features, and No Code studio projects. |
| couchdb.password | | Historical values remain accepted; use generated or existing credentials. |
| couchdb.persistentVolume.storageClass | ebs-sc             | CouchDB PVC storageClass. |
| couchdb.persistentVolume.size     | 5Gi                    | CouchDB PVC size. |
| couchdb.accessModes               | ["ReadWriteOnce"]      | CouchDB PVC accessModes. |
| couchdb.resources                 | {}                     | Resources restriction for couchdb. |
| couchdb.uuid                      | empty                  | CouchDB server uuid. Empty: generated once and kept in the ConfigMap `<release>-cdb-uuid`, so that FullSync clients keep their replication checkpoints across restarts. Set it (32 lowercase hexadecimal characters) when rendering without cluster access (`helm template`, GitOps). |
| baserow.enabled                   | true                   | Set to true to use the integrated Baserow No Code database for No Code Studio and Low Code applications. |
| baserow.image.repository          | baserow/baserow        | Baserow image repository. Customize if using another repository. |
| baserow.image.tag                 | 1.34.5                 | Baserow image tag. Customize if using a specific version. Upgrading from 1.30.1 migrates the Baserow database: see [Baserow 1.34.5](#baserow-1345). |
| baserow.baserow_db                | baserow                | PostgreSQL database name for Baserow. It will be created automatically. |
| baserow.baserow_user              | baserow                | PostgreSQL username for Baserow. |
| baserow.baserow_password | | Historical values remain accepted; use generated or existing credentials. |
| baserow.baserow_public_url        |                        | Optional Baserow-specific external URL. Defaults to `publicUrl`. |
| baserow.persistentVolume.storageClass | ebs-sc             | Baserow PVC storageClass. |
| baserow.persistentVolume.size         | 5Gi                | Baserow PVC size. |
| baserow.accessModes                   | ["ReadWriteOnce"]  | Baserow PVC accessModes. |
| baserow.resources                     | {}                 | Resources restriction for baserow. |
| baserow.plugins.c8oforms.enabled      | false              | Install the C8oForms plugin (0.3.1, pinned) in Baserow. Requires `baserow.image.tag` 1.34.5 (the default) or 2.4.1. See [C8oForms plugin of Baserow](#c8oforms-plugin-of-baserow). |
| baserow.plugins.c8oforms.existingConfigMap |               | Existing ConfigMap holding `c8oforms-0.3.1.tar.gz`, used instead of the archive embedded in the chart. |

## Baserow 1.34.5

The chart deploys Baserow 1.34.5, the version of the Convertigo cloud, instead of 1.30.1. To
postpone the upgrade, keep `baserow.image.tag: 1.30.1` in your values.

- At its first start, Baserow 1.34.5 migrates its database (83 migrations from 1.30.1; duration
  depends on database size and available resources). There is no way back to 1.30.1: back up
  the Baserow database first, for example with `pg_dump` in the TimescaleDB pod.
- The Baserow Deployment uses `Recreate`: the old instance stops before the new one starts,
  so two versions cannot share the all-in-one image's Redis files or serve requests during
  each other's startup migrations. Plan downtime for the upgrade. A Helm rollback does not
  reverse the database migrations; recovery requires matching database and Baserow volume backups.
- The users, tokens, workspaces and rows are kept: the Baserow volume keeps its secret keys.
- From 1.34.0, the full-text search data is kept in one table per workspace instead of one column
  per field. Baserow rebuilds it in the background after the upgrade.
- REST API changes that can matter to API clients: a page after the last one returns an empty
  list instead of the error `ERROR_INVALID_PAGE` (1.33.0); a request that fails on a database
  deadlock returns HTTP 409 instead of 503 (1.33.3); the integration endpoint no longer returns
  the fields of the tables (1.32.4); views return a limited number of linked items by default
  (1.34.0). The `link_row_has` filter keeps its name, only its label became "has any of".
- PostgreSQL 11 is no longer supported (1.31.0): the TimescaleDB of the chart runs PostgreSQL 16.
- The chart widget of Baserow dashboards became a premium feature (1.33.0).
- No environment variable to add or rename. The memory used by the Baserow container is about
  the same (1.4 to 1.8 GiB in our tests).

## C8oForms plugin of Baserow

The C8oForms plugin adds the server side helpers of No Code Studio to Baserow, under
`/api/c8o/` on its backend: group by and aggregations computed in SQL on the whole table
(instead of the first rows read by the client), and two performance backports of Baserow 2.3
for older versions. It has no frontend part, and adds no table nor migration.

It is installed as on the Convertigo cloud: the official Baserow image installs, at each start,
the archive given by `BASEROW_PLUGIN_URLS`, here a `file://` path mounted from a ConfigMap.
The chart pins the version: `files/baserow-plugins/c8oforms-0.3.1.tar.gz`, the archive of the
[v0.3.1 release](https://github.com/convertigo/baserow-plugin-c8oforms/releases/tag/v0.3.1),
locked by its commit and sha256 in `files/baserow-plugins/c8oforms.json`: Baserow does not download it.

The plugin is tested on Baserow **1.34.5** and **2.4.1** only, and the chart refuses another
`baserow.image.tag` (1.30.1, for example).

```yaml
baserow:
  plugins:
    c8oforms:
      enabled: true
```

- The archive is in an immutable ConfigMap named after its sha256 and mounted read-only at
  `/c8o-plugins`. A new version of the plugin comes with a new chart, a new ConfigMap, and restarts Baserow.
- The all-in-one image keeps the plugins it installs in `/baserow/data/plugins`, on the Baserow
  volume, and reinstalls them at each start. With the plugin enabled, an `emptyDir` is mounted
  there, so the mounted archive is the only source: setting `enabled: false` removes the plugin
  at the next start, and an upgrade does not keep the previous version. Other plugins installed
  by hand in that directory are not loaded while the C8oForms plugin is enabled.
- Each feature can be turned off on its own: see the
  [plugin documentation](https://github.com/convertigo/baserow-plugin-c8oforms#readme).
- At each start, Baserow installs the plugin with `pip`; the plugin has no Python dependency.
  The log then says `Loaded backend plugins: c8oforms`. If the archive is missing or invalid,
  Baserow does not start.
- It installs without Internet access: the chart sets `PIP_NO_BUILD_ISOLATION=false` (pip reads
  this variable inverted), so that pip builds the plugin with the setuptools of the image
  instead of downloading them from PyPI, which would stop Baserow on a cluster without Internet.
- To provide the archive yourself (for example from your own artifact repository), create a
  ConfigMap holding it under the key `c8oforms-0.3.1.tar.gz` and set
  `baserow.plugins.c8oforms.existingConfigMap`. Changing the content of that ConfigMap needs a
  restart of Baserow: prefer a new ConfigMap name.

For maintainers, run `python3 tests/baserow-plugin.py` from the repository root to check the
rendering: disabled by default, enabled on each tested Baserow version, existing ConfigMap,
untested Baserow and altered archive refused. To update the plugin, replace the archive by the
one of the new release, update `c8oforms.json` (release, commit, sha256, tested Baserow
versions) and the archive name in `values.yaml` and this README.

To exercise the upgrade without Kubernetes, first pull `baserow/baserow:1.30.1`,
`baserow/baserow:1.34.5` and `timescale/timescaledb:2.32.0-pg16`, then run
`python3 tests/baserow-upgrade.py`. It uses an internal Docker network, the chart's rendered
startup command and plugin archive, and disposable credentials. It verifies linked rows,
formulas, token continuity, migrations, aggregations, restart and plugin removal. Containers
are stopped at the end; test data under `.tmp/` and Docker resources are retained.

## Non-root deployments

`workspaceOwnershipInit.enabled` defaults to `true` to preserve existing installations.
Set it to `false` to omit the built-in `volume-mount-hack` init container, which always
runs as UID 0, even when `podSecurityContext.runAsUser` selects a non-root UID for
Convertigo. User-provided `extraInitContainers` are preserved.

To disable it in a values file:

```yaml
workspaceOwnershipInit:
  enabled: false
```

The setting can also be supplied as `--set workspaceOwnershipInit.enabled=false`.
When upgrading with `--reuse-values`, an absent setting keeps the built-in init
container enabled, as in the previous chart; explicitly set it to `false` to opt out.

Before disabling it, ensure that the runtime UID can write the workspace, including
existing `projects` and `configuration` contents. This can be provided by the volume's
existing permissions or by `podSecurityContext.fsGroup` when supported by the storage
driver. `fsGroup` changes group access; it does not make an arbitrary UID the owner.
When started as root, the image entrypoint also adjusts `/workspace` ownership, but
this does not replace the non-root permission requirements of a restricted cluster.

The project installation script works with the running non-root UID and preserves
file ownership. It only uses `chown` when started as root, before the image switches
to the `convertigo` user. Keep appropriate group permissions on reused workspaces;
disabling the init container cannot repair an inaccessible volume.

For OpenShift, use the UID/group permissions allowed by the namespace's SCC rather
than assuming a fixed UID such as 1000. A server process already running as non-root
does not imply that its init containers were admitted under a restricted SCC.

This option alone does not make the full chart Pod Security Restricted compliant.
Also configure `runAsNonRoot`, `allowPrivilegeEscalation: false`, capabilities and
seccomp as required by the cluster. Check every deployed service and extra container:
the bundled databases may require different users and volume permissions. A read-only
root filesystem is a separate setting that also requires writable mounts for the
files modified at startup; it is not enabled by this option.

For maintainers, run `python3 tests/workspace-ownership.py` from the repository root
to check the rendered init containers. Add `--docker` to exercise the rendered
installation script with fresh and reused workspaces, UID 1000, arbitrary UIDs,
supplemental group permissions and root. These isolated Docker tests use a small
local project archive and do not validate OpenShift admission or storage drivers.

## External CouchDB example

To reuse an existing CouchDB cluster, disable the bundled component and point the chart to your endpoint:

```bash
helm upgrade --install convertigo ./stable/convertigo \
  --set couchdb.enabled=false \
  --set couchdb.urlOverride=https://my-couchdb:6984 \
  --set couchdb.existingSecret=my-couch-secrets \
  --set couchdb.existingSecretUsernameKey=username \
  --set couchdb.existingSecretPasswordKey=password
```

Credential Secrets must exist in the release namespace. Missing required keys stop initialization; no inline fallback is used.

## External Redis for session store

If you want to use an external Redis, set `sessionStore.mode=redis`, `redis.enabled=false`, and configure `sessionStore.redis.*`.

For Redis TLS/mTLS, mount the client truststore/keystore with `extraVolumes` and `extraVolumeMounts`, then point `sessionStore.redis.ssl.*` to the mounted files. Example:

```yaml
sessionStore:
  mode: redis
  redis:
    host: redis-mtls.default.svc.cluster.local
    port: 6379
    password: ChangeMe!
    ssl:
      enabled: true
      truststore: /etc/convertigo/redis/truststore.p12
      truststorePassword: changeit
      keystore: /etc/convertigo/redis/client.p12
      keystorePassword: changeit
      keystoreType: PKCS12
      verificationMode: CA_ONLY
extraVolumes:
  - name: redis-client-tls
    secret:
      secretName: redis-client-tls
extraVolumeMounts:
  - name: redis-client-tls
    mountPath: /etc/convertigo/redis
    readOnly: true
```

## Embedded Redis Sentinel

Requires **Convertigo 8.4.7 or later**. With `redis.sentinel.enabled=true`, the chart deploys a
highly available Redis instead of the single Redis pod, and configures Convertigo for it:

- a StatefulSet of 3 pods, each running a Redis container and a Sentinel container from the same
  `redis.image` (1 master, 2 replicas, 3 Sentinels, quorum 2);
- a headless service `<fullname>-redis-headless`: pods and Sentinels are advertised by host name,
  `<fullname>-redis-N.<fullname>-redis-headless.<namespace>.svc.cluster.local`, so certificates can be
  verified in `STRICT` mode;
- AOF persistence (`appendfsync everysec`), `maxmemory-policy noeviction`, a PodDisruptionBudget
  (one pod down at a time) and pods preferably spread on different nodes;
- on a planned stop of the master (rollout, drain), Sentinel first promotes a replica;
- a replica is ready only once in sync with the master, so a rollout never stops two copies at once.

```yaml
redis:
  enabled: true
  sentinel:
    enabled: true
  auth:
    existingSecret: redis-auth   # key redis-password
  persistence:
    enabled: true
    storageClass: standard
```

Convertigo receives `session.redis.topology=sentinel`, the master name and the 3 Sentinel addresses;
`sessionStore.redis.*` is not used. Without persistence, a master restarted without data waits for
Sentinel to promote a replica instead of serving an empty data set. Redis replication is asynchronous:
an unexpected failure of the master can lose the last session changes not yet replicated.

**Secrets without Kubernetes secrets (Vault).** The password and the TLS files can be provided by your
own volumes instead of Kubernetes secrets, for example by a Vault agent (injector annotations in
`redis.podAnnotations` and `podAnnotations`, or a sidecar in `redis.extraContainers` and
`extraContainers` writing to a shared volume). The scripts wait up to 2 minutes for the files:

```yaml
redis:
  enabled: true
  sentinel:
    enabled: true
  auth:
    passwordFile: /vault/secrets/redis-password
  tls:
    enabled: true
    authClients: true
    existingSecret: ""           # nothing mounted by the chart
    mountPath: /vault/secrets    # ca.crt, redis.crt, redis.key, truststore.p12, client.p12
    truststorePassword: changeit
    keystorePassword: changeit
  extraVolumes: [...]            # the volume holding the files, in the Redis pods
  extraVolumeMounts:
    - name: vault-secrets
      mountPath: /vault/secrets
extraVolumes: [...]              # the same files in the Convertigo pods
extraVolumeMounts:
  - name: vault-secrets
    mountPath: /vault/secrets
```

The Redis server certificate is also used by replicas, Sentinels and probes as a client certificate:
it needs the extended key usages `serverAuth` and `clientAuth`, and the subject alternative names
`*.<fullname>-redis-headless.<namespace>.svc.cluster.local` and `localhost`.

Tested on Kubernetes 1.37 with Redis 7.4.1 and Convertigo 8.4.7, mTLS with STRICT verification and the
secrets written by a sidecar, two Convertigo pods, a client checking its session every 0.5 s.
These are historical observations for that configuration, not a guarantee for every session or failure.
Requalify with authenticated session data using [the protocol](../../docs/session-failover-test.md):

| Event | Result |
| --- | --- |
| Rolling restart of the 3 Redis pods | no error, no lost session; one request waited 9 s during the switch of the master |
| Forced deletion of the master | no error, no lost session; requests waited up to 9 s |
| Forced deletion of the master, without persistence | the restarted pod waited for the promotion of a replica and became a replica, no data lost, requests waited up to 7 s |

Check the roles from a Redis pod:

```sh
kubectl exec <fullname>-redis-0 -c redis -- sh -c '. /scripts/common.sh; role;
  $CLI -h localhost -p 26379 sentinel get-master-addr-by-name convertigo | head -1'
```

## External Redis Sentinel for session store

Requires **Convertigo 8.4.7 or later**. To use a Redis Sentinel deployed outside this chart, keep
`redis.enabled=false`: the chart then configures only the Convertigo client; it does not install
Sentinel or manage its quorum, replication or failover.

Deploy the Redis master, replicas and Sentinel nodes separately, for example using
the [CloudPirates Redis chart](https://github.com/CloudPirates-io/helm-charts/tree/main/charts/redis)
or an existing managed Sentinel service ([redis-ha](https://github.com/DandyDeveloper/charts/tree/master/charts/redis-ha)
is another option, not tested with Convertigo). A tested example with mTLS, its values for both charts,
a rolling procedure and measured failover times is in
[examples/redis-sentinel](https://github.com/convertigo/convertigo-helm/tree/develop/examples/redis-sentinel). For production, use at least three
Sentinels with quorum two, distributed across failure domains, and Redis replicas.
Configure Sentinel-to-Redis authentication, persistence, TLS and anti-affinity in
that dedicated deployment, not in the Convertigo chart.

Replace the example DNS names with the endpoints advertised by that deployment:

```yaml
image:
  tag: "8.4.7" # Select a Sentinel-capable Convertigo image, not an older chart default.
redis:
  enabled: false
sessionStore:
  mode: redis
  redis:
    topology: sentinel
    database: 0
    username: default
    password: REDIS_DATA_PASSWORD
    sentinel:
      master: mymaster
      nodes:
        - sentinel-0.redis.example.svc.cluster.local:26379
        - sentinel-1.redis.example.svc.cluster.local:26379
        - sentinel-2.redis.example.svc.cluster.local:26379
      # Optional ACL credentials for the Sentinel endpoints, not the Redis data nodes.
      username: default
      password: SENTINEL_PASSWORD
```

The single-server `host` and `port` are ignored in Sentinel mode. Seed nodes are
used to discover the current master and other Sentinels. Every advertised address
(including a promoted replica) must be reachable from the Convertigo pods; a
load-balanced master service alone is not sufficient. Keep credential values out
of source control and protect the Helm values/release data as for the existing
Redis password settings.

**Client limitation:** with the current Redisson 4.3.1 client, configuring a
Sentinel password requires a Redis data password as well. Sentinel-only password
authentication (unprotected data nodes) is explicitly rejected by Convertigo.
Separate passwords and ACL users are supported when both endpoints authenticate.
This is not a Redis Sentinel protocol requirement.

The existing `sessionStore.redis.ssl.*` settings apply to **both** Sentinel and
Redis data connections. For TLS/mTLS, mount stores as in the external Redis
example above. All nodes must expose TLS, trust the client certificate when mTLS
is required, and have certificates valid for their advertised hostnames when
using `STRICT` verification. Mixed plaintext/TLS topologies are not supported.

By default Sentinel advertises nodes by IP address. With `STRICT` verification,
make each node advertise a host name present in its certificate
(`replica-announce-ip` on Redis nodes; `sentinel resolve-hostnames yes`,
`sentinel announce-hostnames yes` and `sentinel announce-ip` on Sentinels), or set
`sessionStore.redis.ssl.verificationMode: CA_ONLY` to keep chain validation and
mTLS without host name checks. A host name mismatch shows in the Convertigo log as
`No subject alternative names matching IP address ...`.

Convertigo reads and subscribes on the master, automatically follows Sentinel
failover, and exposes the configured topology, master name, seed nodes and current master address in
`engine.ListInstances`. Requests may wait or fail during election. Replication is
asynchronous: a promoted replica can lose acknowledged writes that had not yet
replicated, including session changes, locks and in-flight request markers.
Sentinel is not an exactly-once execution guarantee; design retry-sensitive
operations accordingly. See [Redis Sentinel guarantees](https://redis.io/docs/latest/operate/oss_and_stack/management/sentinel/).

## Embedded Redis TLS/mTLS

The embedded Redis remains plaintext by default. To enable TLS/mTLS for the embedded Redis, keep `redis.enabled=true` and set `redis.tls.enabled=true`.

The chart expects `redis.tls.existingSecret` to contain the Redis PEM files and the Convertigo Java stores (or, when it is empty, the same files at `redis.tls.mountPath` provided by your own volumes). Default key names are:

- `ca.crt`
- `redis.crt`
- `redis.key`
- `truststore.p12`
- `client.p12`

For `verificationMode=STRICT`, the Redis server certificate must contain the rendered Redis service name in its Subject Alternative Name. The service name is stable across pod restarts and is rendered as `<fullname>-redis`, for example:

- `c8o-baseline-convertigo-redis`
- `c8o-baseline-convertigo-redis.c8o-redis-baseline`
- `c8o-baseline-convertigo-redis.c8o-redis-baseline.svc`
- `c8o-baseline-convertigo-redis.c8o-redis-baseline.svc.cluster.local`

Example:

```yaml
redis:
  enabled: true
  auth:
    password: ChangeMe!
  tls:
    enabled: true
    authClients: true
    existingSecret: redis-mtls-certs
    truststorePassword: changeit
    keystorePassword: changeit
    keystoreType: PKCS12
    verificationMode: CA_ONLY
```

When this mode is enabled, Redis listens only on `--tls-port`, and Convertigo automatically receives the matching `session.redis.ssl.*` JVM properties.

Redis TLS client options:

- `truststore` identifies the Redis server certificate. It should contain the Redis server certificate, its signing CA, or both.
- `keystore` identifies Convertigo to Redis when Redis requires client certificates.
- Redisson supports JKS, PKCS#12, and PEM stores.
- `verificationMode` defaults to Redisson `STRICT`: validate the certificate chain and hostname. `CA_ONLY` validates the certificate chain but ignores hostname verification. `NONE` disables certificate verification.
- `protocols` is optional. Leave it empty for JVM/Redisson defaults, or set protocol versions such as `TLSv1.3,TLSv1.2`.

## Logs, cache, and shared workspace

When multiple Convertigo replicas share the same workspace PVC, only projects, configuration, and runtime sync markers should live on that shared volume.

The chart keeps logs and file cache on pod-local storage by injecting:

- `-Dlog.directory=/tmp/convertigo-logs`
- `-Dconvertigo.engine.cache_manager.filecache.directory=/tmp/convertigo-cache`

This avoids log/cache collisions between replicas and avoids accumulating stale per-instance log or cache directories on the shared workspace volume.

The chart also sets `LOG_STDOUT=true` and `LOG_FILE=true`: the engine logs reach the pod standard output, where the cluster log pipeline (Fluent Bit, Fluentd, Filebeat...) can collect them, and stay available in the **Logs** view of the administration console. The log line format, the multi-line rule (`^!` starts a record) and a Fluent Bit example are documented in the [Centralize the logs](https://doc.convertigo.com/documentation/latest/operating-guide/production-deployment-recommendations/#centralize-the-logs) section of the Operating Guide.

With Convertigo 8.4.8+, `logs.stdoutFormat: json` sets `LOG_STDOUT_FORMAT=json`: each line of the standard output becomes one JSON object, with `time`, `level`, `logger`, `thread`, `message`, the whole stack trace in `exception`, the contextual parameters (`project`, `sequence`, `transaction`, `user`, `clientip`, `uid`...) as fields and `duration_ms` on the statistics line of each request. `logs.stdoutFormat: json-ecs` writes the same lines with the field names of the Elastic Common Schema (`@timestamp`, `log.level`, `log.logger`, `error.stack_trace`, `user.name`, `client.ip`, `event.duration` in nanoseconds, and `convertigo.*` for the other parameters). A collector then indexes the fields without a multi-line rule or a custom parser. `engine.log` and the **Logs** view keep the text format. The lines written before the logs are configured at startup and the Tomcat lines stay in text. The default `text` renders the same Deployment as before; `python3 tests/log-stdout-format.py` checks this rendering.

Notes on probes:
- The default readiness probe is an exec probe on the supervision endpoint: the pod is ready when it reports `convertigo.started=OK` and reports neither `convertigo.projects=KO` (the projects of its workspace are still being loaded at startup) nor `convertigo.session.store=KO` (Convertigo 8.4.7+; older images do not report these lines and only `convertigo.started` is checked).
- The liveness probe only checks that the endpoint answers: an unreachable Redis never restarts the pod.
- If exec is not provided or not supported by the image, the chart falls back to httpGet (ensure port name/number matches container ports).
- Exec probes require shell + curl + grep in the image; otherwise prefer httpGet.

## Redis unreachable at startup

With `sessionStore.mode=redis` and Convertigo 8.4.7+, a pod that cannot reach Redis when it starts
behaves according to `sessionStore.redis.startupFallback`:

| Value | Behavior |
| --- | --- |
| `none` (default) | The pod retries in background (backoff up to 30 s) and reports `convertigo.session.store=KO`: it stays out of the Service. Requests that need a session get `503` with `Retry-After`; stateless requests still work. Once Redis is reachable, the pod connects, becomes ready and shares its sessions with the other pods, without restart. |
| `tomcat` | No retry: the pod keeps its sessions in memory until it is restarted and reports `convertigo.session.store=DEGRADED` (still ready). Sessions are not shared with the other pods: use it only with a single replica or sticky sessions. |

Once connected, a pod that loses Redis reports `OK` for `sessionStore.redis.readinessGrace` seconds
(default 60) so that a Sentinel failover does not remove every pod from the Service, then reports
`KO` until Redis is back. With the default probe (`periodSeconds: 10`, `failureThreshold: 3`), the
pod leaves the Service about 30 seconds later.

During a rollout, a new pod waiting for Redis keeps the old pods running (rolling update). Kubernetes
reports the rollout as failed after `progressDeadlineSeconds` (600 by default) without stopping it;
raise it when the network can take longer to open the flows to Redis, and use a `helm --timeout`
consistent with it when `--wait` is used.

## Needed annotations for nginx

As Convertigo workers require "sticky" sessions we need some specific nginx annotations. Some other needed configuration is also defined here. If you use another ingress controller be sure to configure the equivalent settings.
When the session mode resolves to `redis` (explicitly or via `auto`), sticky-session annotations are not needed and the chart removes them automatically.

```code
  annotations: 
    kubernetes.io/ingress.class: nginx
    kubernetes.io/tls-acme: "true"
    nginx.ingress.kubernetes.io/affinity: "cookie"
    nginx.ingress.kubernetes.io/affinity-mode: "persistent"
    nginx.ingress.kubernetes.io/session-cookie-name: "route"
    nginx.ingress.kubernetes.io/session-cookie-hash: sha1
    nginx.ingress.kubernetes.io/session-cookie-secure: "false"
    nginx.ingress.kubernetes.io/session-cookie-path: "/convertigo"
    nginx.ingress.kubernetes.io/session-cookie-httponly: "true"
    nginx.ingress.kubernetes.io/proxy-body-size: 1025m
    nginx.ingress.kubernetes.io/proxy-read-timeout: "3600"
    nginx.ingress.kubernetes.io/proxy-send-timeout: "3600"
```

`proxy-body-size` is the size limit of the administration uploads (project archives and bundles), which Convertigo
does not limit by default: 1 GiB of archives plus 1 MiB of multipart envelope. The read and send timeouts let a long administration operation or a long sequence
answer. Every frontend in front of the ingress (load balancer, WAF, CDN, corporate reverse proxy) has its own size and
time limits: see [Large files and timeouts](https://doc.convertigo.com/documentation/latest/operating-guide/large-files-and-timeouts/).

## Production deployment

The Operating Guide's [Production deployment recommendations](https://doc.convertigo.com/documentation/latest/operating-guide/production-deployment-recommendations/) apply to this chart too. The examples below are optional settings to adapt to your network and ingress controller; they do not change the chart defaults.

### Public origin, HTTPS and error responses

Example override values for the Convertigo chart:

```yaml
publicAddr: convertigo.example.com
publicUrl: https://convertigo.example.com
publicDomains: "https://app.example.com#https://convertigo.example.com"
additionalJavaOpts:
  - "-Dconvertigo.engine.hiding_error_information=true"
  - "-Dconvertigo.engine.hide_product_version_in_api_specs=true"
ingress:
  className: nginx
  annotations:
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
```

`publicAddr` is the hostname used by the ingress and its TLS certificate, whereas `publicUrl` is the full browser origin. `publicDomains` lists the allowed CORS origins and defaults to `publicUrl` when omitted. The image preserves a `cors.policy` already saved in the workspace; update that property in the admin console, or explicitly override it through `additionalJavaOpts` with `-Dconvertigo.engine.cors.policy=...` if necessary. CORS is not an access-control mechanism for non-browser clients.

The chart uses the TLS secret `convertigo-tls` (`tls.secretName`). Provision a certificate for `publicAddr`, configure your cert-manager issuer (the chart defaults to `letsencrypt-prod`), or set `tls.selfSigned=true` and remove the issuer annotation for a self-signed certificate. If TLS terminates at an upstream load balancer instead, adapt the ingress redirect and forwarded-header configuration to that topology to avoid redirect loops. See the ingress-nginx [HTTPS redirect annotations](https://kubernetes.github.io/ingress-nginx/user-guide/nginx-configuration/annotations/#server-side-https-enforcement-through-redirect).

The Java options suppress detailed errors in client responses while keeping them in the engine logs, and hide the product version in API specifications. To retain selected error details instead, leave `hiding_error_information=false` and configure the `show_error_*` properties described in the guide. This does not disable API discovery.

### Gateway API

The Gateway API can replace the ingress (`ingress.enabled=false`, `gateway.enabled=true`). The chart then
creates an HTTPRoute that redirects `/` to `rootRedirect`, sends `/convertigo` to Convertigo and the rest to Baserow.
Install compatible Gateway API CRDs and a controller separately; the chart does not install either.

Attach it to a Gateway managed by your platform team:

```yaml
ingress:
  enabled: false
gateway:
  enabled: true
  parentRefs:
    - name: shared-gateway
      namespace: gateway-system
      sectionName: https
publicAddr: convertigo.example.com
```

The Gateway must allow routes from the release namespace. Or let the chart create its own Gateway for an installed
controller, here Envoy Gateway and its `eg` GatewayClass:

```yaml
ingress:
  enabled: false
gateway:
  enabled: true
  gatewayClassName: eg
publicAddr: convertigo.example.com
```

That Gateway listens on HTTP (redirected to HTTPS) and HTTPS with the `tls.secretName` certificate. Without a
certificate of your own, the chart generates a self-signed one, kept across upgrades. For a trusted certificate,
annotate the Gateway with your issuer (`gateway.annotations`, for example `cert-manager.io/cluster-issuer:
letsencrypt-prod`), with cert-manager's Gateway API support enabled and a DNS name in `publicAddr`.

The routes serve `publicAddr`, or `gateway.hostnames`; with `publicAddr: localhost` or an IP address they serve any
host name, and `publicUrl` must then give the browser origin, for example `https://localhost:8443` through
`kubectl port-forward` to the Gateway service. `gateway.infrastructure` sets the labels and annotations of the load
balancer created for the Gateway, and `gateway.timeouts` the route timeouts (1 hour, as the ingress).

Request body size and timeouts depend on the controller. NGINX Gateway Fabric ignores the route timeouts and limits
request bodies to 1m: with this controller (2.6 or later), set `gateway.nginxGatewayFabric.enabled=true` so that the
chart attaches a ClientSettingsPolicy (1025m bodies, 300s between two reads of a body) and a ProxySettingsPolicy
(5s to connect, 3600s between two reads or two writes) to its route. Do not enable it without the NGF policy CRDs.

Several Convertigo replicas with Tomcat sessions need sticky sessions: set `gateway.sessionPersistence` (for example
`{type: Cookie, sessionName: route}`, Gateway API experimental channel) or use Redis sessions.

### HSTS belongs to the HTTPS frontend

Configure `Strict-Transport-Security` on the component terminating public HTTPS, not in Convertigo. For ingress-nginx, these are values for the **ingress-nginx controller chart**, not for the Convertigo chart:

```yaml
controller:
  config:
    hsts: "true"
    hsts-max-age: "31536000"
    hsts-include-subdomains: "false"
    hsts-preload: "false"
```

They apply controller-wide. Enable HSTS only after verifying that the sites are served over HTTPS permanently; enable `includeSubDomains` only if every affected subdomain also supports HTTPS. See the controller's [HSTS configuration](https://kubernetes.github.io/ingress-nginx/user-guide/nginx-configuration/configmap/#hsts). For other ingress controllers or load balancers, use their equivalent settings.

### Restrict administration and optional API discovery

When end users should not reach the admin console, limit these paths to an administrator network or VPN at the public reverse proxy or gateway, including the forms without a trailing slash:

- `/convertigo/admin` and all paths below it, including `/convertigo/admin/services/`;
- `/convertigo/login` and `/convertigo/logout`;
- optionally `/convertigo/api` and all paths below it when public API discovery is not wanted.

The chart's ingress routes the entire `/convertigo/` prefix. It does not provide a value for per-path administration restrictions. For a public application, use a path-aware access policy at your frontend, or disable the chart ingress with `ingress.enabled=false` and manage the public and private routes separately. A private admin route alone does not protect these paths if a public catch-all still forwards them to Convertigo. Keep the server service private so clients cannot bypass the frontend policy, and change the default admin credentials.

If the **whole deployment** is private, ingress-nginx can restrict its ingress to selected source ranges through Convertigo override values:

```yaml
ingress:
  annotations:
    nginx.ingress.kubernetes.io/whitelist-source-range: "192.0.2.0/24,2001:db8::/32"
```

Replace these documentation ranges with your actual administrator/VPN ranges. This annotation restricts all paths on that ingress, including applications and Baserow, not only the admin console. Check that the controller sees the real client IP through any upstream proxy. See the [source-range annotation](https://kubernetes.github.io/ingress-nginx/user-guide/nginx-configuration/annotations/#whitelist-source-range).

Finally, use a project-root `.httpignore` (Convertigo 8.4.4+) to keep templates, configuration files and other non-public project resources off HTTP; it is independent from ingress access policies.

## Amazon EKS Storage class

On Amazon EKS you can define the gp3 storage class this way for Containers needing EBS volumes.

```code
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: gp3
parameters:
  type: gp3
provisioner: ebs.csi.eks.amazonaws.com
reclaimPolicy: Delete
volumeBindingMode: Immediate
```

And configure 
```
baserow.persistentVolume.storageClass: gp3
couchdb.persistentVolume.storageClass: gp3
timescaledb.persistentVolume.storageClass: gp3
```
in values.yaml

## Using Multiple replicas of Convertigo on EKS

Convertigo can be scaled up using multiple replicas. To do this they will have to share the same workspace. This can be achieved using an ReadManyWriteMany EFS storage class. You will need to define an **efs-sc** storage class this way

```
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: efs-sc
parameters:
  basePath: /dynamic_provisioning
  directoryPerms: '700'
  ensureUniqueDirectory: 'true'
  fileSystemId: <EFS file system ID>
  gidRangeEnd: '2000'
  gidRangeStart: '1000'
  provisioningMode: efs-ap
  reuseAccessPoint: 'false'
  subPathPattern: ${.PVC.namespace}/${.PVC.name}
provisioner: efs.csi.aws.com
reclaimPolicy: Delete
volumeBindingMode: Immediate
``` 
Where *EFS file system ID* is the fs ID of the EFS you have created.

Then configure Convertigo's workspace volume claim this way 
```
workspace.persistentVolume.storageClass: efs-sc
```

And enable shared-workspace runtime synchronization:

```
sharedWorkspaceSync:
  enabled: true
```

This setting is independent from `sessionStore.mode` and should be enabled for shared-workspace multi-replica deployments whether sessions are sticky Tomcat or Redis-backed.

## Install AWS Nginx ingress controller with internet facing Load Balancer

If it is not already done, when running on AWS you must create the Ingress controller **BEFORE** installing Convertigo HELM chart because you will need to configure in the values.yaml the DNS public address AWS Load Balancer created for you.

Be sure all your subnets are tagged properly, if not the controller will not be able to create the internet facing load balancer. for each of you subnets do

```
 aws ec2 create-tags --resources <subnet-id> --tags Key=kubernetes.io/role/elb,Value=1
```

Then install the controller

```
 helm install  -n ingress-nginx ingress-nginx --create-namespace ingress-nginx/ingress-nginx  \
    --set controller.service.type=LoadBalancer \
    --set controller.service.annotations."service\.beta\.kubernetes\.io/aws-load-balancer-scheme"="internet-facing" 
```

## Using let's encrypt on AWS.

Start by installing let's encrypt certificate issuer 

```
helm repo add jetstack https://charts.jetstack.io
helm repo update
helm install cert-manager jetstack/cert-manager \
    --namespace cert-manager --create-namespace \
    --set installCRDs=true
```

Then create a Cluster Issuer 

```
kubectl apply -f - <<EOF
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: letsencrypt-prod
spec:
  acme:
    email: your-email@example.com  # Change this
    server: https://acme-v02.api.letsencrypt.org/directory
    privateKeySecretRef:
      name: letsencrypt-prod
    solvers:
    - http01:
        ingress:
          class: nginx
EOF
```

The Chart ingress will automatically use let's encrypt to setup the SSL certificate. Be sure to use a custom domain name such as *publicAddr* in your values.yaml *my-app.mydomain.com* as let's encrypt will not honor default *k8s-ingress-ingress-XXXXX* AWS load balancer domain names.


## Workspace startup and administrator provisioning

Project installation runs in `workspace-setup`, before the engine container. It requires cross-node
advisory locking on the shared workspace; inspect this property of your RWX driver. The startup probe
allows up to 10 minutes for engine/project loading before liveness starts. Installation time itself
is outside the main container probes. A completion marker is published only after ownership repair.
Existing projects are preserved; interrupted legacy content must be inspected rather than overwritten.

Only the first installation generates a 48-character administrator Secret when `admin.existingSecret`
is empty. An upgrade reuses a generated Secret through lookup and never creates a replacement.
Only the fresh-workspace init mounts the credential and writes its hash privately. Existing
administrator credentials are never reset, even when an existing Secret is selected later.
If that first init stops before completion (for example an application archive that fails its download
or checksum), a chart upgrade cannot complete it: its init stops with an explicit error. Correct the
values, then install the release again on new volumes.
Retrieve initial credentials through your approved secret-management procedure, not application logs.
Preserve the Secret along with workspace backups.

AWS Marketplace project installation now requires `awsMarketplace.enabled=true`; instance-metadata
reachability is not a provider identity check. Existing `AwsMetering` projects are not automatically
deleted. Review them separately when moving or correcting an existing non-AWS installation.

TimescaleDB accepts `timescaledb.existingSecret` with `existingSecretPasswordKey` and
`existingSecretBillingPasswordKey`. Baserow accepts `baserow.existingSecret` with
`existingSecretPasswordKey`; use the same Baserow key for its PostgreSQL initialization. Managed
credentials come from generated or selected Secrets. These references do not rotate database users
on an already-initialized PVC. External Redis/TLS overrides still need private handling; no general
claim is made about every externally supplied option.

CouchDB and TimescaleDB on ReadWriteOnce storage, and Convertigo with one replica on a workspace that is not
ReadWriteMany, use rolling updates with `maxSurge: 0` and `maxUnavailable: 1`. Required anti-affinity with their own
pods prevents placement on a node where the old pod is still terminating. A single-node cluster needs no spare
node: the replacement waits for termination, with planned downtime. On another node, the RWO storage driver's
attach/detach enforcement remains necessary. This is not storage fencing for an unreachable old node or a driver
that permits concurrent mounts. A stuck terminating pod, missing hostname labels, insufficient resources or
conflicting user affinity can leave the replacement Pending; review those conditions rather than weakening the
constraint. User affinity is preserved. RWX Convertigo deployments keep their existing rolling behavior.

Database volumes explicitly configured with ReadWriteMany retain Recreate, since per-node anti-affinity does not
serialize writers across different nodes on shared storage. Baserow also keeps Recreate. Switching an existing
Deployment from RollingUpdate to Recreate can conflict with server-side apply if rollingUpdate fields remain;
plan that exceptional shared-storage transition separately. Keep tested database backup/rollback procedures.


## Installation credentials and upgrades

A fresh installation generates a retained Secret with independent passwords for the Baserow
administrator, PostgreSQL administrator, billing database, Baserow database, CouchDB and embedded
Redis. The encryption phrase is never generated; by default the engine keeps its own default and
no crypto.passphrase property is written. `credentials.existingSecret` selects a managed Secret instead. Individual
component Secret settings can override their reference; see [installation credentials](../../docs/installation-credentials.md) for
keys and upgrade behavior. Keep these Secrets with all persistent data; do not regenerate them
on upgrade, reinstall or restoration. GitOps rendering should always use explicit stable Secrets.

A custom phrase requires `crypto.passphrase` or `crypto.existingSecret` explicitly. A supplied value
is kept in a separate Secret; an external Secret is only referenced. Custom initialization is also
gated by `crypto.engineCompatibilityConfirmed`, false by default, until the chosen engine build is
qualified. The flag alone does not select a custom phrase. Default-phrase installation does not
require this flag. The prepared chart metadata still targets the published image; a successful render
is not a qualification of a new passphrase on that engine. Existing workspaces retain their current
phrase, including the absence of an explicit property. They are never re-encrypted by this chart.

The Baserow init completes database migrations, creates the initial staff account and closes public
signup before the main HTTP service starts. It never resets an existing account password or promotes
an unrelated existing user. This account initializer does not run during upgrades.
Historical values and Secret references remain accepted; no automatic credential migration is performed.

Fresh workspace Context logging defaults to WARN. Project/motor logging improvements and any
passphrase rotation are separate changes; the chart does not migrate existing encrypted data.

Routine upgrades retain account credentials and crypto.passphrase. Legacy component environments
are preserved through lookup. Production installations can be reviewed individually without a
mandatory adoption step before a normal upgrade.
See `tests/upgrade-credentials.py` for offline server-dry-run regression cases using synthetic data.

## JAVA_OPTS on upgrade

The `JAVA_OPTS` of the Convertigo container is composed from the values, on an upgrade as on a new
installation: `additionalJavaOpts`, `sessionStore.*`, `redis.*`, `sharedWorkspaceSync.enabled` and the
database settings. Up to chart 8.4.8, an upgrade copied the `JAVA_OPTS` of the running Deployment as is
and ignored these values.

Credentials are the `-D` options whose name contains `password`, `passphrase`, `secret`, `token`,
`credential`, `username` or `apikey`. A credential given by the values applies, a rotation included, for
example a `crypto.passphrase`, an administrator password or the account of an external database passed in
`additionalJavaOpts`. A credential the values do not give, or give empty, keeps its value in the running
`JAVA_OPTS`. The notes printed by `helm upgrade` name the credentials kept this way, never their values.

The options the chart composes for its embedded databases are the exception:

- the CouchDB and billing database accounts (`couchdb.admin`, `timescaledb.user`) keep their running value;
- the CouchDB and billing database passwords of releases installed before 8.4.8 (`couchdb.password`,
  `timescaledb.password`), and the embedded Redis password given as `redis.auth.password`, keep their
  running value when the values leave them empty. Another password stops the rendering: the database
  keeps its own password, the values cannot change it.

The session store options, `convertigo.engine.session.redis.*`, follow the store selected by the values,
password included: a previous password is never sent to a new store. With the embedded Redis, the password
is the one the running Redis was started with.

A manual change of the running `JAVA_OPTS` (`kubectl patch`, `kubectl edit`) lasts until the next upgrade.
Its options are then replaced by those of the values, except credentials the values do not give: report
such a change in the values first. When the values give the same options as the running `JAVA_OPTS`, in
any order, the running value is kept as is and no pod is restarted.

See `tests/java-opts-upgrade.py` for offline regression cases.

### Changing an established password

The values do not change the password of an embedded database (CouchDB, TimescaleDB, Redis) set at
installation: the database keeps its own, and the chart keeps the environment of its Deployment. Changing
one is a planned operation, with a backup: change it in the database, then in the environment of the
database Deployment and in the `JAVA_OPTS` of the Convertigo Deployment, then give the new password in the
values, or leave it empty. Releases installed with generated Secrets keep these passwords in their Secrets:
see [installation credentials](../../docs/installation-credentials.md).

## Preparing an 8.4.9 upgrade

Read [the 8.4.9 upgrade notes](../../docs/upgrading-849.md). The first upgrade with this chart applies in
one go every value ignored since the installation or the 8.4.8 upgrade (`additionalJavaOpts`,
`sessionStore.*`, `redis.*`), and restarts the Convertigo pods when `JAVA_OPTS` changes. Report in the
values any option added by hand to the running Deployment, then compare the `JAVA_OPTS` of a server-side
render with the running one before upgrading.

## Preparing an 8.4.8 upgrade

Read [the 8.4.8 upgrade notes](../../docs/upgrading-848.md), including the separate approved removal
of a previously installed AwsMetering project and preservation of existing database images/data.
Changing nocodestudio.version selects the archive for a new workspace; it does not replace an
existing C8oForms project or its local adaptations automatically.

The default is the [public C8oForms 2.1.23 release](https://github.com/convertigo/C8oForms/releases/tag/2.1.23).
To select another public release for a new workspace, set `nocodestudio.version`. The chart builds
the GitHub URL for `c8oforms_standalone.tar.gz` from that tag.

For a version that has no public release, use a temporary private values override with the complete
HTTPS URL and SHA-256 of the matching standalone bundle. `archiveUrl` takes precedence over the
public URL, and the same tar layout is required. Keep this override outside the repository.

```yaml
nocodestudio:
  archiveUrl: "https://artifacts.example.invalid/c8oforms_standalone.tar.gz"
  archiveSha256: "<64 hexadecimal characters>"
```

Any URL in public chart defaults/examples becomes public. Helm release data and rendered ConfigMaps
also contain an override, so restrict their access and do not share rendered manifests.
See [the source contract](../../docs/application-release-contract.md).

A nonempty `nocodestudio.archiveSha256` must contain exactly 64 hexadecimal characters (either
case); malformed values fail Helm rendering. On a fresh application download the init verifies
the tar before extraction and stops on mismatch. Empty keeps the previous behavior. It does not
reimport or revalidate applications in retained installations.

When No Code Studio is enabled, workspace setup creates the encrypted
`BaserowIntegration.bridge.key.secret` global symbol if it is absent. This also covers retained
workspaces and archives selected by URL. The stable 2.1.23 bundle does not use this symbol. The
chart reads the workspace engine passphrase or uses the engine default. Startup and upgrades
reuse the existing symbol, and replicas using the same workspace share it. Include the workspace
configuration in backups. Keep the engine passphrase and symbol file location consistent across
replicas. Installations that override either setting through JVM options should provision the
symbol in their effective symbol file using their effective passphrase before using the bridge.

The CouchDB uuid becomes stable on the first upgrade using this chart. Unless you explicitly preserve the old
server uuid in `couchdb.uuid`, that first change can cause FullSync replication checkpoints to be rebuilt once.
Back up the uuid ConfigMap together with the data volume and retain its value on restore. Offline/GitOps rendering
must set `couchdb.uuid` explicitly because lookup cannot reuse live state there. Generated self-signed TLS also
needs live lookup to stay stable; supply a managed TLS Secret for offline/GitOps deployment. Self-signed certificates
are not publicly trusted and must be replaced or renewed explicitly when hostnames or validity change.
