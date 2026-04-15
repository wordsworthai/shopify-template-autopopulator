# Security

## Reporting a vulnerability

Please report security issues privately to the repository maintainers (open a **private** security advisory on GitHub if available, or contact the team email listed in `pyproject.toml` authors). Do not open public issues for undisclosed vulnerabilities.

## Credentials

- Do not commit `.env` files or service account JSON. Use `.env.example` as a template.
- Run secret scanners (e.g. [gitleaks](https://github.com/gitleaks/gitleaks)) on the full git history before publishing a public fork; rotate any credential that ever appeared in history.
- On GitHub, enable **secret scanning** and **Dependabot** on the public repository.

## Before open-sourcing

Verify no real keys, internal hostnames, or personal machine paths remain in tracked files; prefer environment variables for buckets, regions, and credential paths as documented in the README.

### Pre-export checks (tracked files only)

```bash
git ls-files | xargs rg -n 'AKIA[0-9A-Z]{16}|BEGIN PRIVATE|mongodb://[^\\s]+:[^@]+@|/Users/[a-zA-Z]+/' || true
poetry run section-repository-check --dry-run
poetry run template-json-builder-dev --dry-run
```

Install [gitleaks](https://github.com/gitleaks/gitleaks) and run a full-history scan on the **private** clone before pushing a public repo. If anything sensitive ever existed in history, use a **single initial commit** (orphan branch or new repo) for the public artifact and **rotate** affected credentials.

### GitHub (public repo)

Enable **Secret scanning** and **Dependabot security updates** in repository settings.
