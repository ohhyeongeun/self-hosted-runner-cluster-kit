# Security Policy & Threat Model

## Critical Rule: Private Repositories Only

Never register personal PC self-hosted runners on a **public** repository. Any external contributor could open a pull request or trigger code execution on your machine. All workflow templates in `templates/workflows/` include an explicit guard:

```yaml
if: github.event.repository.private == true
```

## Threat Model & Mitigations

| Threat | Mitigation in This Kit |
| --- | --- |
| **Untrusted PR execution** (`pull_request` / `pull_request_target`) | Templates trigger on `workflow_dispatch` only. `tests/test_run_shard.py` fails if `pull_request` or `pull_request_target` is introduced. |
| **Over-privileged `GITHUB_TOKEN`** | Top-level `permissions: {}` with job-level `contents: read` only. |
| **Credential persistence on disk** | `actions/checkout` is configured with `persist-credentials: false` and `clean: true`. |
| **Shell command injection** | Workflow inputs and matrix values are never interpolated directly inside `run:` blocks; they are passed via `env:` and quoted in bash. |
| **Supply-chain drift in actions** | Third-party actions (e.g., `actions/checkout`) are pinned to full 40-character commit SHAs rather than mutable tags. |
| **Unbounded resource usage / overlap** | Explicit `timeout-minutes` and `concurrency` guards are set on every workflow template. |
| **Network egress & lateral movement** | Restrict outbound firewall rules on runner hosts to required endpoints (e.g., `github.com`, `*.actions.githubusercontent.com`) and isolate runners from LAN/NAS credentials. |

## Ephemeral vs. Persistent Runners

- **Ephemeral (`--ephemeral`)** *(Recommended)*: Runner processes one job, deregisters automatically, and exits. Pair with a clean container/VM snapshot to eliminate cross-job state leakage.
- **Persistent**: Convenient for home dual-PC experiments, but leftover files, environment variables, or cached secrets can persist between runs. Always run under a dedicated non-root/standard user and clean working directories.

## Non-Root / Container Isolation Checklist

- [ ] Dedicated OS account (`ghrunner`) with zero `sudo`/Administrator rights during job execution.
- [ ] No personal SSH keys, cloud CLI credentials, browser profiles, or `.env` files accessible to the runner user.
- [ ] Registration tokens supplied via `RUNNER_TOKEN` env var or hidden prompt, never hardcoded or committed.
- [ ] Official `actions/runner` release archive verified with SHA-256 checksum prior to extraction.
- [ ] Prefer ephemeral runners inside rootless containers or disposable VMs when executing untrusted dependencies.
- [ ] For experimental Rattle testing (`experimental/rattle/`), use an isolated Linux x86-64 host/VM—never a primary workstation.

## Reporting Security Issues

This repository is a reusable public template containing zero secrets. If you discover a security flaw in the templates or scripts, please open a GitHub Security Advisory (private vulnerability report) or contact the maintainer via GitHub.
