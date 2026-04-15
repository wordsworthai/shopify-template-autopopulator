"""Google Sheets configuration. Uses service account JSON path from environment."""

from __future__ import annotations

import os

# Prefer standard Google env name; GOOGLE_CREDS_PATH is a project-specific alias.
GOOGLE_CREDS_PATH: str = (
    os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    or os.environ.get("GOOGLE_CREDS_PATH")
    or ""
)

_owner_emails_raw = os.environ.get("GOOGLE_SHEETS_OWNER_EMAILS", "")
OWNER_EMAILS: list[str] = [
    e.strip() for e in _owner_emails_raw.split(",") if e.strip()
]
