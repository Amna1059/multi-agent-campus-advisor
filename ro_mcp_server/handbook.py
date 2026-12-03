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

def has_change()-> bool:
    """Ask the server if the handbook changed, WITHOUT downloading the PDF.
    Returns True if we should download and rebuild."""
    if not META_FILE.exists():
        return True
    saved = json.loads(META_FILE.read_text(encoding="utf-8"))
    r = requests.head(HANDBOOK_URL, timeout=30, allow_redirects=True)
    if r.status_code != 200:
        return True  
    return online_date != saved["last_modified"]
