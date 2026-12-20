# Set up RepoQL

A GitHub Action that installs `rql` and puts it on the PATH of the steps that follow.

By downloading and using RepoQL, you agree to the [Customer Terms and Software Licence](https://repoql.com/terms/2026-09-11/).

```yaml
permissions:
  id-token: write
  contents: read
steps:
  - uses: actions/checkout@v4
  - uses: RepoQL/RepoQL/setup-rql@v1
  - run: rql explore "authentication" --uri-glob "src/**"
```

It runs on Linux, macOS and Windows runners, hosted or your own. In a bare Linux container, install `curl` and `ca-certificates` first. `rql` also needs the distribution's ICU library (`libicu74` on Ubuntu 24.04): when running as `root` the installer installs it automatically; as a non-root user, install it in the image or an earlier step.

## Running as your organisation

`permissions: id-token: write` lets the job prove to RepoQL which repository it is in. When an admin has chosen that repository on the portal's [Setup page](https://portal.repoql.ai/setup), `rql` runs as your organisation with no key to store. The action cannot grant the permission itself: it belongs in the workflow.

A job that cannot use `id-token` uses a CI key instead. An admin makes one on the portal's [Access page](https://portal.repoql.ai/access#pipelines), and the workflow gives it to the step as `REPOQL_API_KEY`.

## Inputs

| Input | What it does |
|---|---|
| `version` | The `rql` version to install, such as `1.7.26`. Left out, the latest release. |

## Outputs

| Output | What it holds |
|---|---|
| `version` | The version of `rql` that was installed. |
