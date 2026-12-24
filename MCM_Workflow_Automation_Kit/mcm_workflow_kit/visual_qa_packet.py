"""Visual-QA packet.

ProbA passed every deterministic check while looking bad on the page. No node ever
forced the PDF to be *seen*. This node renders the PDF pages (and lists critical
figures, including user-imported flowcharts) into a folder, stitches a full-page
contact sheet so whitespace and sparse float pages stand out at a glance, and writes
a checklist.

It is a producer, not an aesthetic judge: rendering success = pass, missing PDF = fail,
missing renderer = warn. The aesthetic verdict is recorded by the judge_review_gate.
"""

from __future__ import annotations

import math
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from .config import WorkflowConfig, resolve_project_path
from .figure_render_qa import load_render_qa_receipts
from .pdf_text import pdf_page_count
from .reporting import CheckMessage, status_from_messages, write_markdown_report


VISUAL_CHECKLIST = [
    "Does page 1 look like a credible MCM Summary Sheet (not a generic title page)?",
    "Are there colored/red link boxes around the ToC or references?",
    "Are figures legible, with readable labels, axes, and units, and zero missing-glyph tofu boxes?",
    "Does any diagnostic plot show clusters, bands, or failure regions that the model failed to address?",
    "Are tables full and aligned, without large empty regions?",
    "On the full-page contact sheet, is any non-ToC page half-empty or float-stranded?",
    "Is the first workflow/model figure information-dense, not boxes-and-arrows?",
]


@dataclass(frozen=True)
class VisualQAResult:
    messages: list[CheckMessage]
    rendered_pages: list[str] = field(default_factory=list)
    critical_figures: list[str] = field(default_factory=list)
    contact_sheet: str = ""
    render_qa_receipts: list[str] = field(default_factory=list)

    @property
    def status(self) -> str:
        return status_from_messages(self.messages)


def _clear_stale_page_pngs(out_dir: Path) -> None:
    if not out_dir.is_dir():
        return
    for old in out_dir.glob("page*.png"):
        if old.is_file():
            old.unlink()


def render_pdf_pages(pdf_path: Path, out_dir: Path, pages: int | None = None) -> list[Path]:
    """Render PDF pages to PNG using poppler's pdftoppm (all pages when pages is None or <= 0)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    _clear_stale_page_pngs(out_dir)
    prefix = out_dir / "page"
    cmd = ["pdftoppm", "-png", "-r", "100"]
    if pages is not None and pages > 0:
        cmd.extend(["-f", "1", "-l", str(pages)])
    cmd.extend([str(pdf_path), str(prefix)])
    subprocess.run(
        cmd,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return sorted(out_dir.glob("page*.png"))


def build_contact_sheet(
    page_images: list[Path],
    out_path: Path,
    *,
    cols: int = 5,
    thumb_width: int = 320,
    pad: int = 16,
    label_height: int = 24,
) -> Path | None:
    """Tile rendered page PNGs into a single contact sheet to expose sparse/blank pages."""
    if not page_images:
        return None
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return None

    thumbs: list[tuple[str, Image.Image]] = []
    max_h = 0
    for idx, img_path in enumerate(page_images, start=1):
        with Image.open(img_path) as im:
            rgb = im.convert("RGB")
            scale = thumb_width / max(1, rgb.width)
            resized = rgb.resize((thumb_width, max(1, round(rgb.height * scale))))
            max_h = max(max_h, resized.height)
            thumbs.append((f"p.{idx}", resized))

    cols = max(1, min(cols, len(thumbs)))
    rows = math.ceil(len(thumbs) / cols)
    cell_w = thumb_width + pad
    cell_h = max_h + label_height + pad
    sheet = Image.new("RGB", (cols * cell_w + pad, rows * cell_h + pad), (242, 244, 247))
    draw = ImageDraw.Draw(sheet)

    for idx, (label, thumb) in enumerate(thumbs):
        row, col = divmod(idx, cols)
        x = pad + col * cell_w
        y = pad + row * cell_h
        draw.rectangle(
            [x - 1, y - 1, x + thumb.width, y + thumb.height],
            outline=(180, 186, 194),
            width=1,
        )
        sheet.paste(thumb, (x, y))
        draw.text((x + 4, y + thumb.height + 4), label, fill=(40, 45, 55))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)
    return out_path


def run_visual_qa(
    project_root: str | Path,
    config: WorkflowConfig,
) -> VisualQAResult:
    root = Path(project_root).resolve()
    pdf_path = resolve_project_path(root, config.paper_pdf)
    out_dir = resolve_project_path(root, config.visual_qa_dir)

    messages: list[CheckMessage] = []
    rendered: list[str] = []
    critical: list[str] = []
    sheet_rel = ""
    receipt_rels: list[str] = []

    # Check any render-time Matplotlib QA receipts written by figure_style.save_figure().
    fig_dirs = [resolve_project_path(root, d) for d in config.figures_dirs]
    for receipt_path, data in load_render_qa_receipts(fig_dirs):
        rel = receipt_path.relative_to(root).as_posix() if receipt_path.is_relative_to(root) else receipt_path.as_posix()
        receipt_rels.append(rel)
        fig_label = str(data.get("figure") or receipt_path.name)
        if data.get("parse_error"):
            messages.append(CheckMessage("warn", f"Render QA receipt unreadable ({rel}): {data['parse_error']}"))
            continue
        glyphs = data.get("glyph_warnings") or []
        if glyphs:
            messages.append(
                CheckMessage(
                    "fail",
                    f"Render QA ({fig_label}): {len(glyphs)} missing-glyph/font warning(s) — e.g. {glyphs[0]}",
                )
            )
        for key, label in (
            ("out_of_bounds_texts", "clipped text"),
            ("tick_overlaps", "overlapping tick labels"),
            ("text_collisions", "overlapping annotation/legend/axis-label"),
            ("signal_range_warnings", "crushed signal range"),
        ):
            items = data.get(key) or []
            if items:
                messages.append(
                    CheckMessage("warn", f"Render QA ({fig_label}): {len(items)} {label} issue(s) — e.g. {items[0]}")
                )

    # Critical figures: both Kit-rendered PNGs and user-imported flowchart PDFs.
    for source in config.diagram_sources:
        for key in ("png", "pdf"):
            rel = str(source.get(key, "")).strip()
            if rel and resolve_project_path(root, rel).exists() and rel not in critical:
                critical.append(rel)

    if not pdf_path.exists():
        messages.append(CheckMessage("fail", f"PDF missing; cannot render for visual QA: {config.paper_pdf}"))
        return VisualQAResult(
            messages=messages,
            rendered_pages=rendered,
            critical_figures=critical,
            render_qa_receipts=receipt_rels,
        )

    if shutil.which("pdftoppm") is None:
        messages.append(
            CheckMessage(
                "warn",
                "pdftoppm not found; render the PDF manually and inspect every page.",
            )
        )
        return VisualQAResult(
            messages=messages,
            rendered_pages=rendered,
            critical_figures=critical,
            render_qa_receipts=receipt_rels,
        )

    # Render all pages when building a full contact sheet, else up to visual_qa_pages.
    total = pdf_page_count(pdf_path) if config.visual_qa_contact_sheet else None
    render_limit = total if (config.visual_qa_contact_sheet and total) else config.visual_qa_pages
    pages = render_pdf_pages(pdf_path, out_dir, render_limit)
    if not pages:
        messages.append(CheckMessage("warn", "Renderer produced no page images."))
    else:
        rendered = [p.relative_to(root).as_posix() if p.is_absolute() else p.as_posix() for p in pages]
        if config.visual_qa_contact_sheet:
            sheet = build_contact_sheet(pages, out_dir / "contact_sheet.png")
            if sheet is not None:
                sheet_rel = sheet.relative_to(root).as_posix()
        sheet_note = f" and contact sheet ({sheet_rel})" if sheet_rel else ""
        receipt_note = f"; checked {len(receipt_rels)} render-QA receipt(s)" if receipt_rels else ""
        messages.append(
            CheckMessage(
                "pass",
                f"Rendered {len(pages)} PDF page(s){sheet_note} and {len(critical)} critical figure(s) for inspection{receipt_note}.",
            )
        )
    return VisualQAResult(
        messages=messages,
        rendered_pages=rendered,
        critical_figures=critical,
        contact_sheet=sheet_rel,
        render_qa_receipts=receipt_rels,
    )


def render_visual_qa_markdown(result: VisualQAResult) -> list[str]:
    lines = [
        f"- Status: {result.status}",
        f"- Contact sheet: {result.contact_sheet or '(not built)'}",
        "",
        "## Messages",
        "",
    ]
    lines.extend(f"- {m.level.upper()}: {m.message}" for m in result.messages)
    lines.extend(["", "## Rendered PDF pages", ""])
    if result.rendered_pages:
        lines.extend(f"- {p}" for p in result.rendered_pages)
    else:
        lines.append("- (none)")
    lines.extend(["", "## Critical figures", ""])
    if result.critical_figures:
        lines.extend(f"- {p}" for p in result.critical_figures)
    else:
        lines.append("- (none)")
    lines.extend(["", "## Render-time figure QA receipts", ""])
    if result.render_qa_receipts:
        lines.extend(f"- {p}" for p in result.render_qa_receipts)
    else:
        lines.append("- (none found; use figure_style.save_figure() to emit .render_qa.json receipts)")
    lines.extend(["", "## Inspection checklist", ""])
    lines.extend(f"- [ ] {item}" for item in VISUAL_CHECKLIST)
    return lines


def write_visual_qa_report(
    project_root: str | Path,
    config: WorkflowConfig,
) -> VisualQAResult:
    result = run_visual_qa(project_root, config)
    reports_dir = resolve_project_path(project_root, config.workflow_reports_dir)
    write_markdown_report(
        reports_dir / "visual_qa_report.md",
        "Visual QA Packet",
        render_visual_qa_markdown(result),
    )
    return result
