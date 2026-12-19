"""Read a compiled PDF's text layer page by page, its page count, and its document properties.

Separate module so the submission, hygiene, QA and format checks share one extraction.
Prefers Poppler's `pdftotext` / `pdfinfo` when installed, and falls back cleanly to pure-Python
`pypdf` so the gate never crashes on machines without Poppler on PATH. Results are cached by
(path, mtime_ns, size) within a process so a 20-node workflow reads the PDF only once.
"""

from __future__ import annotations

from pathlib import Path
import re
import subprocess


_TEXT_CACHE: dict[tuple[str, int, int], list[str]] = {}
_META_CACHE: dict[tuple[str, int, int], dict[str, str]] = {}
_PAGES_CACHE: dict[tuple[str, int, int], int | None] = {}

_PYPDF_META_MAP = {
    "/Title": "Title",
    "/Author": "Author",
    "/Subject": "Subject",
    "/Keywords": "Keywords",
    "/Creator": "Creator",
    "/Producer": "Producer",
}


def _cache_key(pdf_path: str | Path) -> tuple[str, int, int] | None:
    try:
        resolved = Path(pdf_path).resolve()
        stat = resolved.stat()
    except OSError:
        return None
    return (str(resolved), stat.st_mtime_ns, stat.st_size)


def _pypdf_page_texts(pdf_path: str | Path) -> list[str]:
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(pdf_path))
        return [(page.extract_text() or "") for page in reader.pages]
    except Exception:  # noqa: BLE001
        return []


def _pypdf_metadata(pdf_path: str | Path) -> dict[str, str]:
    try:
        from pypdf import PdfReader
        raw = PdfReader(str(pdf_path)).metadata or {}
    except Exception:  # noqa: BLE001
        return {}
    meta: dict[str, str] = {}
    for key, label in _PYPDF_META_MAP.items():
        val = raw.get(key)
        if val is not None:
            text = str(val).strip()
            if text:
                meta[label] = text
    return meta


def _pypdf_page_count(pdf_path: str | Path) -> int | None:
    try:
        from pypdf import PdfReader
        return len(PdfReader(str(pdf_path)).pages)
    except Exception:  # noqa: BLE001
        return None


def page_texts(pdf_path: str | Path) -> list[str]:
    """Text layer per page (index 0 is page 1). Uses pdftotext, falling back to pypdf."""
    key = _cache_key(pdf_path)
    if key is not None and key in _TEXT_CACHE:
        return list(_TEXT_CACHE[key])
    pages: list[str] = []
    try:
        completed = subprocess.run(
            ["pdftotext", "-enc", "UTF-8", str(pdf_path), "-"],
            capture_output=True, check=False,
        )
        if completed.returncode == 0:
            pages = completed.stdout.decode("utf-8", "replace").split("\f")
            if pages and not pages[-1].strip():
                pages = pages[:-1]
    except FileNotFoundError:
        pages = []
    if not pages:
        pages = _pypdf_page_texts(pdf_path)
    if key is not None:
        _TEXT_CACHE[key] = list(pages)
    return pages


def pdf_metadata(pdf_path: str | Path) -> dict[str, str]:
    """Document properties from pdfinfo (Title, Author, Creator, ...), falling back to pypdf."""
    key = _cache_key(pdf_path)
    if key is not None and key in _META_CACHE:
        return dict(_META_CACHE[key])
    meta: dict[str, str] = {}
    try:
        completed = subprocess.run(["pdfinfo", str(pdf_path)], capture_output=True, check=False)
        if completed.returncode == 0:
            for line in completed.stdout.decode("utf-8", "replace").splitlines():
                match = re.match(r"^([A-Za-z ]+):[ \t]*(.*)$", line)
                if match:
                    meta[match.group(1).strip()] = match.group(2).strip()
    except FileNotFoundError:
        meta = {}
    if not meta:
        meta = _pypdf_metadata(pdf_path)
    if key is not None:
        _META_CACHE[key] = dict(meta)
    return meta


def pdf_page_count(pdf_path: str | Path) -> int | None:
    """Total page count via pdfinfo, falling back to pypdf."""
    key = _cache_key(pdf_path)
    if key is not None and key in _PAGES_CACHE:
        return _PAGES_CACHE[key]
    pages: int | None = None
    try:
        completed = subprocess.run(
            ["pdfinfo", str(pdf_path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if completed.returncode == 0:
            match = re.search(r"^Pages:\s+(\d+)\s*$", completed.stdout or "", re.MULTILINE)
            if match:
                pages = int(match.group(1))
    except FileNotFoundError:
        pages = None
    if pages is None:
        pages = _pypdf_page_count(pdf_path)
    if key is not None:
        _PAGES_CACHE[key] = pages
    return pages


def pdf_landscape_pages(pdf_path: str | Path) -> list[int]:
    """1-based page numbers whose rendered orientation is landscape, via pypdf."""
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(pdf_path))
    except Exception:  # noqa: BLE001
        return []
    landscape: list[int] = []
    for index, page in enumerate(reader.pages, start=1):
        box = page.mediabox
        w, h = float(box.width), float(box.height)
        rot = int(page.get("/Rotate", 0) or 0) % 360
        if (w > h) != (rot in (90, 270)):
            landscape.append(index)
    return landscape
