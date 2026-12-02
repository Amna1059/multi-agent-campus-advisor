"""Student Handbook: download it from its PUBLIC link and check whether it changed.

The handbook is a public PDF on the SBASSE website (no login, unlike the RO portal),
so this works from any machine, including a server.

The agent does not read the PDF directly: it reads the OKF bundle pages, which were
written from one version of the PDF. So this module only tells us IF the PDF changed
(by its fingerprint), so we know the bundle pages may be out of date.
"""
import hashlib
import json
from datetime import datetime
from pathlib import Path

import requests

# The URL changes every year (it contains the upload month), so update it here.
HANDBOOK_URL = ("https://sbasse.lums.edu.pk/sites/default/files/2026-01/"
                "Student%20Handbook%20-%20Undergraduate%20Programme%202025-2026%20%28Portal%29%20%281%29.pdf")

# What we know about the version the OKF pages were written from.
META_FILE = Path(__file__).parent / "data" / "handbook_meta.json"


def download_handbook():
    """Download the handbook PDF. Returns (pdf_bytes, last_modified). Kept in memory, not saved."""
    r = requests.get(HANDBOOK_URL, timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"Could not download the handbook (status {r.status_code})")
    if not r.content.startswith(b"%PDF"):
        raise RuntimeError("The handbook link did not return a PDF")
    return r.content, r.headers.get("Last-Modified", "unknown")


def check() -> str:
    """Compare the online handbook with the version we recorded. Returns one status line."""
    try:
        pdf, last_modified = download_handbook()
    except (requests.RequestException, RuntimeError) as e:
        return f"CHECK FAILED: {e}"
    fingerprint = hashlib.sha256(pdf).hexdigest()
    today = datetime.now().strftime("%d %b %Y, %H:%M")

    if not META_FILE.exists():                      # first run: remember this version
        META_FILE.parent.mkdir(exist_ok=True)
        META_FILE.write_text(json.dumps({"sha256": fingerprint, "last_modified": last_modified,
                                         "recorded": today}, indent=2), encoding="utf-8")
        return f"BASELINE SAVED: handbook version of {last_modified} recorded on {today}."

    saved = json.loads(META_FILE.read_text(encoding="utf-8"))
    if saved["sha256"] == fingerprint:
        return f"UNCHANGED: the online handbook is the same version ({last_modified}) the pages were written from."
    return (f"CHANGED: the online handbook was updated ({last_modified}); the handbook pages were written "
            f"from the version of {saved['last_modified']}, so they may be out of date. "
            "Tell the student to confirm with the official handbook.")
