# Security Policy

## Reporting a vulnerability

Do not open a public GitHub issue for security vulnerabilities.

Report issues privately through [GitHub Private Vulnerability Reporting](https://github.com/RepoQL/RepoQL/security/advisories/new) or by emailing `support@repoql.com`. Include reproduction steps, affected plugin or `rql` version, and impact.

## Supported versions

Security fixes apply to the latest plugins on `main` and the current `rql` release.

## Release verification and managed environments

- **Verification:** `rql` installers verify SHA-256 checksums before installation, and `rql` verifies cryptographically signed release pointers before applying updates.
- **Local-only use:** Stay signed out for zero cloud egress — embeddings run locally and no code or usage telemetry is sent.
- **Disabling automatic updates:** Set `update.check` and `update.apply` to `false` in user configuration, or install via Homebrew (`brew install repoql/tap/rql`) for package-managed updates.
- **Telemetry opt-out:** Set `DO_NOT_TRACK=1` or `telemetry.enabled` to `false` (or `telemetry.params` to `false` to omit parameter values).
- **Trust boundaries:** Local `.repoql/concepts/` shares the workspace trust boundary with `CLAUDE.md`. Concept and vocabulary hooks are scoped to the target mount; imported repositories, connectors, and external web content are treated as untrusted data.

See [Your data](https://repoql.com/docs/your-data/), the [Privacy policy](https://repoql.com/privacy/), and [Subprocessors](https://repoql.com/subprocessors/) for full data-handling details.
