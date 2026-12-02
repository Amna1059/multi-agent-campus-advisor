"""Download the Course Memo from the REAL LUMS RO portal, after the student logs in.

How it works (a demo, not a scraper):
1. Opens the student's installed Chrome on the Registrar Office portal page, with an
   empty temporary profile (deleted afterwards, so no login or cookies are kept).
2. The STUDENT logs in by hand in Chrome's own username/password popup.
   This code never reads, asks for, stores or types a password.
3. Once "Documents To Download" is visible (= logged in), it opens the
   "Course Memo and Schedules" folder and finds e.g. "Fall Semester 2026 - Course Memo".
4. Fetches that file inside the logged-in page, checks it opens as a memo,
   saves it to data/, and closes Chrome.

Why the installed Chrome (not Playwright's own browser): the portal logs in with the
browser's popup, which a Playwright-launched browser may not show. So we start Chrome
ourselves and Playwright only connects to it (over the DevTools port) to click and read.

Setup (once, in the venv):  pip install playwright     (Google Chrome must be installed)
"""
import asyncio
import base64
import os
import shutil
import socket
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from playwright.async_api import async_playwright, Error as PlaywrightError, TimeoutError as PlaywrightTimeout

import memo

# ---------------- what the portal looks like (from screenshots, 1 Dec 2026) ----------------
PORTAL_URL = "http://portal.lums.edu.pk/RegistrarOffice"
LOGGED_IN_TEXT = "Documents To Download"          # shown only after login
FOLDER_TEXT = "Course Memo and Schedules"         # folder inside Documents To Download
MEMO_NAME = "{season} Semester {year} - Course Memo"   # e.g. "Fall Semester 2026 - Course Memo"
# --------------------------------------------------------------------------------------------

LOGIN_WAIT_SECONDS = 180        # how long the student has to log in
STEP_WAIT_SECONDS = 30          # how long to wait for each page after login

CHROME_PATHS = [                # usual places on Windows; set CHROME_PATH to override
    os.environ.get("CHROME_PATH", ""),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
]


def find_chrome():
    for path in CHROME_PATHS:
        if path and Path(path).exists():
            return path
    return None


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


async def connect(p, port):
    """Chrome takes a moment to start; retry connecting for up to 15 seconds."""
    for _ in range(30):
        try:
            return await p.chromium.connect_over_cdp(f"http://127.0.0.1:{port}")
        except Exception:
            await asyncio.sleep(0.5)
    raise RuntimeError("could not connect to Chrome")


# Runs INSIDE the logged-in page: download the file with the page's own login,
# and hand it back as base64 text (Playwright can only pass text out of the page).
FETCH_JS = """async (url) => {
  const r = await fetch(url, {credentials: "include"});
  if (!r.ok) return {status: r.status};
  const bytes = new Uint8Array(await r.arrayBuffer());
  let text = "";
  for (let i = 0; i < bytes.length; i += 32768)
    text += String.fromCharCode.apply(null, bytes.subarray(i, i + 32768));
  return {status: r.status, data: btoa(text)};
}"""


async def chrome_download(browser, page, file_url):
    """Plan B: open the file address in the logged-in tab, so Chrome downloads it
    (same as the student clicking it), and catch the download with Playwright.
    Returns the file's bytes, or None if no download started within STEP_WAIT_SECONDS."""
    try:
        async with page.expect_download(timeout=STEP_WAIT_SECONDS * 1000) as info:
            try:
                await page.goto(file_url)
            except PlaywrightError:
                pass                   # a download 'aborts' the page load; that is expected
        download = await info.value
        path = await download.path()   # waits until Chrome has finished writing it
        return Path(path).read_bytes()
    except PlaywrightError:
        return None


def memo_name(semester: str) -> str:
    """'Fall 2026' -> 'Fall Semester 2026 - Course Memo'."""
    parts = semester.split()
    if len(parts) != 2 or not parts[1].isdigit():
        raise ValueError(f"Semester must look like 'Fall 2026' or 'Spring 2027', not '{semester}'.")
    return MEMO_NAME.format(season=parts[0].capitalize(), year=parts[1])


async def download_memo_from_portal(semester: str = "Fall 2026") -> str:
    """Open the portal, wait for the student's login, download the memo into data/.
    Returns a short status line. The old memo file is only replaced if the new one is valid."""
    try:
        name = memo_name(semester)
    except ValueError as e:
        return f"INVALID SEMESTER: {e}"

    chrome = find_chrome()
    if not chrome:
        return "NO CHROME: Google Chrome was not found. Install it or set CHROME_PATH."

    port = free_port()
    profile = tempfile.mkdtemp(prefix="ro_portal_")       # empty profile, deleted below
    process = subprocess.Popen([
        chrome, f"--remote-debugging-port={port}", f"--user-data-dir={profile}",
        "--no-first-run", "--no-default-browser-check", PORTAL_URL,
    ], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # (Chrome's output must not reach stdout: the MCP server talks to the agent over stdout.)
    try:
        async with async_playwright() as p:
            browser = await connect(p, port)
            context = browser.contexts[0]
            page = context.pages[0] if context.pages else await context.wait_for_event("page")

            # 1. Wait for the student to log in (in Chrome's popup).
            try:
                await page.get_by_text(LOGGED_IN_TEXT).first.wait_for(timeout=LOGIN_WAIT_SECONDS * 1000)
            except PlaywrightTimeout:
                return f"LOGIN NOT DONE: the student did not log in within {LOGIN_WAIT_SECONDS} seconds."

            # 2. Open the folder, like the student would.
            await page.get_by_role("link", name=FOLDER_TEXT).first.click(timeout=STEP_WAIT_SECONDS * 1000)

            # 3. Find the memo link and its file address (clicking would only open it in the browser).
            link = page.get_by_role("link", name=name, exact=True).first
            try:
                await link.wait_for(timeout=STEP_WAIT_SECONDS * 1000)
            except PlaywrightTimeout:
                return f"NOT FOUND: '{name}' is not in the {FOLDER_TEXT} folder on the RO portal."
            file_url = urljoin(page.url, await link.get_attribute("href"))

            # 4. Get the file with the student's login.
            #    a) fetch it inside the page, using the page's own address (same origin);
            #    b) if the browser blocks that, let Chrome download it like a normal click.
            parts = urlsplit(file_url)
            same_origin_url = parts.path + ("?" + parts.query if parts.query else "")
            data = None
            try:
                result = await page.evaluate(FETCH_JS, same_origin_url)
                if "data" in result:
                    data = base64.b64decode(result["data"])
            except PlaywrightError:
                pass
            if data is None:
                data = await chrome_download(browser, page, file_url)
            if data is None:
                return f"DOWNLOAD FAILED: could not get '{name}' from {file_url}."
            await browser.close()
    except PlaywrightTimeout as e:
        return f"PORTAL STEP FAILED: a page or link did not appear in time ({str(e).splitlines()[0]})."
    except (RuntimeError, PlaywrightError) as e:
        return f"PORTAL STEP FAILED: {str(e).splitlines()[0]}."
    finally:
        process.terminate()                               # close Chrome
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
        shutil.rmtree(profile, ignore_errors=True)        # forget the login and cookies

    # 5. Keep the new file only if it reads as a Course Memo (has the Courses + Requisites sheets).
    new_file = memo.MEMO_FILE.with_suffix(".download.xlsx")
    new_file.write_bytes(data)
    try:
        memo.load_memo(new_file)
    except Exception as e:
        new_file.unlink(missing_ok=True)
        return f"BAD FILE: '{name}' is not in the format the course tools read ({e}). Kept the old copy."
    new_file.replace(memo.MEMO_FILE)
    return f"DOWNLOADED: '{name}' saved from the RO portal on {memo.memo_version()}."
