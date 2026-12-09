# Preparing an 8.4.9 upgrade

## JAVA_OPTS follows the values

Up to chart 8.4.8, an upgrade of an existing installation copied the `JAVA_OPTS` of the running Convertigo
Deployment as is: changes of `additionalJavaOpts`, `sessionStore.*` and `redis.*` were ignored. From 8.4.9,
`JAVA_OPTS` is composed from the values on every upgrade; see
[JAVA_OPTS on upgrade](../stable/convertigo/README.md#java_opts-on-upgrade).

The first upgrade with this chart:

- applies in one go every value change ignored since the installation or the 8.4.8 upgrade, and restarts
  the Convertigo pods when `JAVA_OPTS` changes;
- replaces the options added by hand to the running Deployment (`kubectl patch`, `kubectl edit`) by those
  of the values, except credentials the values do not give;
- stops, naming the option, when the values give another password for an embedded database (CouchDB,
  TimescaleDB, Redis) of a release installed before 8.4.8.

Before upgrading:

1. Report in the values every option added by hand to the running `JAVA_OPTS`.
2. Render the upgrade on the server (`helm upgrade --dry-run=server`, with the values, in the release
   namespace) and compare its `JAVA_OPTS` with the running one, option by option. `JAVA_OPTS` can hold
   passwords: do not copy it into a ticket or a log.
3. Read the notes printed by the upgrade: they name the credentials kept from the running Deployment.

`--reuse-values` from a release installed or upgraded by chart 8.4.7 gives back the default passwords of
that chart. When the running ones differ, the rendering stops; `--set couchdb.password=` (or
`timescaledb.password`, `redis.auth.password`) leaves the password empty, so the running one is kept.
