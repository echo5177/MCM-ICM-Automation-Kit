# Figure Standards — Composition, Visual Hierarchy, Vector Engineering & QA

This file governs **figure roles across the paper, conceptual/workflow diagram architecture, teammate flowchart import, vector engineering defaults, and Visual QA**. For selecting specific quantitative chart types and avoiding per-chart traps, see `chart_types.md`. For empirical O-corpus figure densities, see `award_patterns.md`.

---

## 1. How Many Figures & Anti-Bloat Discipline

- **Empirical reference (`award_patterns.md`):** Across 156 measured O papers, numbered figures per counted page sit at **P10 = 0.28**, **P25 = 0.42**, **median = 0.58**, and **P75 = 0.71** (with Track A/C highest at `0.64–0.69` and Track E/F at `0.47–0.49`).
- **Kit gate threshold:** `mcm_format_checker` warns below **0.30 numbered figures per counted page** — never as a quota to pad with filler, only as a prompt to verify whether key derivations, validation diagnostics, or sensitivity responses are stated solely in words. Conversely, sparse-visual analytical O papers (e.g., 2026 D `2631725` with 3 figures) succeed when exact closed-form theorems and compact tables carry the proof.
- **Anti-bloat filter:** Before creating any figure, answer one question: **"What would a judge misunderstand or fail to believe without this figure?"** If you cannot answer concretely, cut the figure. Follow **"one claim, one figure"**, and never draw flowcharts for textbook algorithms (standard GA, K-means, AHP) unless you substantially modified the algorithm.

---

## 2. Seven-Role Figure Composition Taxonomy

Balance the paper's visual suite across complementary functional roles rather than repeating line plots end to end:

| Role | Purpose | Typical Placement & Tips |
| --- | --- | --- |
| `framework` | End-to-end "Our Work" architecture linking tasks, data, models, audits, and deliverables | **Mandatory on pp. 3–4**; full `\textwidth` |
| `flowchart` | Custom algorithmic loop, closed-loop crisis/governance swimlane, or decision tree | Only for bespoke pipelines or managerial trigger workflows |
| `model-diagram` | Mathematical coupling diagram (e.g., coupled ODE state-space, graphical HMM/SMC, econometric-to-OR coupling) | Opening of the core model section |
| `algorithm-diagram` | Custom solver/discretization/search innovation (e.g., differentiable soft-rank, rolling horizon window) | Only when the algorithm itself is a contribution |
| `definition-schematic` | High-ROI visual disentangling easily confused constructs (e.g., baseline practice vs. our framework; Rank vs. Percent transfer function; 4-quadrant strategic map) | Early in Task 1 or before introducing composite indices |
| `mechanism-schematic` | Physical/spatial/system geometry (e.g., Earth–Apex–Moon trajectory, solar incidence/shading ray geometry, 2RC thermal circuit) | Immediately beside governing equations |
| `data-plot` | Quantitative evidence: EDA, calibration/residuals, trajectories, Pareto frontiers, heatmaps, sensitivity/UQ | Governed by `chart_types.md` |

---

## 3. First Workflow / Framework Figure — Visual Hierarchy

The opening "Our Work" figure (pp. 3–4) is one of the highest-leverage artifacts in an MCM/ICM paper: a triage judge should grasp your entire data → model → audit → decision pipeline in 15 seconds.

### Content Layers to Include
- Problem inputs, official/external data, and parameter calibration;
- Preprocessing / feature construction / forensic audit steps;
- State variables, decision variables, and named core equations or mechanisms;
- Solver / optimization / simulation loop;
- **Explicit validation, sensitivity, and rework feedback branches** (proving self-checking is built in);
- Concrete quantitative outputs and stakeholder deliverables (Letter / Memo / Policy Blueprint).

### Visual Hierarchy Mechanics (Avoid Flat Box-Chains)
- **Role lightness contrast:** Separate structural roles by CIE $L^*$ lightness spread of **25–40** (e.g., deep saturated header/anchor banners, light neutral grouping bands, clean white inner cards) rather than painting every box the same flat pastel.
- **Dual-channel encoding:** Use **hue** to encode module or sub-problem (Tasks 1–4) and **lightness/border weight** to encode role (input vs. core model vs. audit vs. deliverable).
- **Grouped bands, not spreadsheet grids:** Keep row heights aligned while letting box widths adapt naturally to label content.
- **Tiered arrows & orthogonal routing:** Use thick solid arrows for primary data/model flow, thinner solid arrows for validation/audit checks, and dashed arrows for feedback/rework loops. Route orthogonally with minimal crossings.
- **Embedded real-data micro-plots:** Top 2026 O papers (Tracks B, D, E) embed tiny real thumbnail previews (mini Pareto curve, mini heatmap, mini trajectory) inside phase panels so the diagram carries immediate quantitative credibility.
- **The 40%-Zoom Two-Second Test:** Zoom the rendered PDF page to **40%**. Within two seconds you should still read the phase hierarchy, flow direction, and anchor titles cleanly; if it collapses into grey mush, simplify boxes and boost contrast.
- **Editable source required:** Store structured source (`figures/concept_src/<name>.json`, SVG, draw.io, or `.pptx`) alongside the exported vector PDF and register it in `diagram_sources` in `workflow_config.json`.

---

## 4. A Flowchart a Teammate Drew (`import_flowchart.py`)

Late in the contest a teammate often hands over a workflow drawn in PowerPoint, draw.io, or Visio. Request it early and ingest it consistently:

1. **Require vector source:** `.pptx`, `.svg`, or vector `.pdf`. Refuse screenshots and low-DPI PNGs (they blur on scaling).
2. **Import via the Kit:**
   ```bash
   python MCM_Workflow_Automation_Kit/import_flowchart.py flowchart.pptx --out figures/concept/workflow.pdf
   ```
   The script exports, crops whitespace, strips identifying PDF metadata (`Author`, `Creator` — mandatory for COMAP anonymity), checks effective font size at letter text width, writes a hash receipt, and prints the exact LaTeX block + `diagram_sources` entry (`"origin": "user"`).
3. **Portrait only — never landscape:** Place at `\textwidth` (or narrower if tall) on a standard portrait page. **Zero** of 188 O papers use a landscape page (`paper_hygiene_checker` warns).
4. **Slide sizing & font legibility:** US Letter text width is **17.1 cm**. Scaling a 16:9 slide (`33.9 cm` wide) down to `17.1 cm` halves every font size (`8 pt` becomes `4 pt`). Set slide width near `17–20 cm` with $\ge 9\text{ pt}$ text (receipt warns below `7 pt` rendered).
5. **Re-import after every edit:** `diagram_checker` compares the source SHA-256 against the receipt and fails if the source changed without re-importing. Never patch the exported PDF directly.

---

## 5. Engineering & Typography Defaults (US Letter, 17.1 cm Width)

Use `templates/figure_style.template.py` (copied into `src/figure_style.py` by `new_problem.py`) so every script emits publication-grade, uniform figures:

- **Dual export (vector + raster preview):** Save every plot as both **vector `.pdf`** (embedded by LaTeX) and **300-DPI `.png`** (for quick inspection and Visual QA). Write **extensionless** `\includegraphics{fig_name}` paired with `\DeclareGraphicsExtensions{.pdf,.png,.jpg}` so LaTeX prefers crisp vectors automatically.
- **TrueType fonts & clean cropping:** Set `pdf.fonttype = 42` (editable TrueType, avoids Type 3 bitmap fonts), `savefig.bbox = "tight"`, `savefig.pad_inches = 0.05`.
- **Sizing for US Letter (`17.1 cm` = `6.73 in` text width):**
  - Full-width single/multi-panel figure: `width = 6.5 in` (`~16.5 cm`), height `3.2–4.5 in`.
  - Half-width / side-by-side `minipage` figure: `width = 3.2 in` (`~8.1 cm`), height `2.4–3.0 in`.
  - Final printed typography: panel titles `9.5–11 pt`, axis labels `9–10 pt`, tick & legend labels `8–9 pt` (never below `7 pt` rendered).
- **Colorblind- & grayscale-safe palettes:** Use Okabe–Ito / Paul Tol / muted scientific palettes; pair color with a **redundant channel** (linestyle, marker shape, hatching, or direct text label) so every curve remains distinguishable in black-and-white print. Use `viridis`/`cividis` for sequential and `RdBu_r`/`coolwarm` centered at 0 for diverging scales.
- **Structural missingness / infeasible zones exit the colorbar:** Never paint infeasible regions, zero-activity cells, or missing values with the darkest sequential color (which visually reads as "low valid value"). Mask them (`np.ma.masked_where`) and render them in a neutral off-scale grey (`cmap.set_bad("#E5E7EB")`, `PALETTE["infeasible"]`) or hatching clearly labeled outside the colorbar.
- **Effective signal-to-axis-range rule:** Never truncate bar-chart $y$-axes, **and** never let an oversized linear $y$-axis crush the decision-critical interval into $<5\%$ of the plot height (where conclusions disappear visually). When a signal spans $<5\%$ of an axis, add an inset zoom panel, switch to log/symlog/broken scale, or focus the window cleanly.
- **Automated render-time QA (`figure_render_qa.py`):** Export every matplotlib figure through `src/figure_style.py`'s `save_figure(fig, ...)` (seeded by `templates/figure_style.template.py`). It forces an in-memory PNG/PDF draw to check (1) **missing-glyph tofu warnings** (`Glyph ... missing from` → `FAIL`), (2) **clipped out-of-bounds text** (`window_extent` vs. canvas → `WARN`), (3) **rotated-aware tick-label overlap** (`> 1 px` → `WARN`), (4) **text collisions** (annotation vs. legend/axis-label/tick, pairwise annotations, and **cross-axes/inset overlaps** → `WARN`), and (5) **crushed signal range** (`< 5%` → `WARN`), saving `<stem>.render_qa.json` which `visual_qa_packet` audits automatically.
- **Anti-AI-Look & Anti-Box Typography (Mandatory for Academic Credibility):**
  - **No top super-title, subtitle, or cartoon icon above data charts:** In a LaTeX contest paper, `\caption{...}` below the figure already carries the title and takeaway. Putting a dashboard-style banner title, subtitle, or decorative icon above a Matplotlib plot immediately reads as AI-generated infographic output. Use only concise subplot headers such as `(a) Top 12 Projections` and `(b) Largest Movers`.
  - **Break the "rounded-box everywhere" habit:** Repetitive 4-sided rounded rectangles around formulas, legend pills, stat callouts, or diagram headers are the strongest visual tell of AI-generated figures. Replace closed boxes with varied, restrained academic typography: **open whitespace + 2 pt top or left accent rules** (`add_open_callout(..., style="top_rule" | "left_bar" | "underline")`), **delicate dotted leader lines + endpoint dots**, **frameless legends (`frameon=False`)** or **direct end-of-line labels (`label_line_ends`)**, and **ultra-faint zebra tracks or translucent regime bands** (`#F8FAFC`).
- **Strictly banned distortions:** No `jet`/rainbow colormaps, no red-green diverging contrasts, no dual $y$-axes with arbitrary relative scales, no truncated bar-chart $y$-axes, no 3D bar charts or 3D pies.

---

## 6. Opening Context Visual & Pragmatic Boundary on AI-Generated Graphics

Code-first vector plots and structured diagrams (`matplotlib`, vector SVG/PDF, or teammate-drawn `.pptx`/draw.io imported via `import_flowchart.py`) are the **default** for every analytical plot, architecture diagram, and technical schematic.

In 2026 O papers, many winners in tangible domains (Tracks A, B, C, E; ~48% of recent O papers) anchor Section 1.1 with **at most one opening context illustration** (a clean flat-vector schematic or problem-framing visual — preferred over mismatched web photos). If a team uses an AI image generator strictly for such an illustrative visual:

1. **Text-free AI artwork + programmatic anti-box vector callouts:** Generate the flat-vector illustration with **zero text, zero numbers, and zero trademark logos** on a pure white background, then overlay all annotations programmatically in Matplotlib/LaTeX using open accent-rule callouts (`add_open_callout`, never heavy 4-sided card boxes) so typography matches the paper 100% with zero garbled words.
2. **Never analytical:** An AI-generated graphic may never depict quantitative results, data curves, tables, or mathematical proofs.
3. **Explicit disclosure & tagging:** Log the tool, model version, prompt, and figure number in `reports/ai_use_log.csv` and state explicitly in the **Report on Use of AI** that the graphic is purely illustrative and generated no numerical results.
4. **Zero-gibberish 100% zoom audit:** Inspect every pixel at 100% zoom — fix visual logic flaws (e.g., mismatched podium heights/colors) and confirm zero artifacts or missing-glyph boxes (`□□`).

---

## 7. Figure Planning & Visual QA Checklist

Draft a compact figure plan before coding plots (`figure_id | section | role | claim proven | data source | chart type | caption takeaway | trap avoided`). After compiling the PDF, inspect the rendered **contact sheet** (`visual_qa_packet` outputs `contact_sheet.png` + individual pages + critical figures) and verify:

- [ ] Every label, tick, legend, and colorbar is crisp and legible ($\ge 7\text{–}8\text{ pt}$ rendered); zero overlapping labels or clipped margins;
- [ ] Zero missing-glyph tofu boxes (`□□`), garbled text, or unedited template labels (`"Emergency Planning Committee"`);
- [ ] Every axis carries name + physical unit; every curve/band defines CI vs. PI or SD vs. SEM;
- [ ] Before/After comparative heatmaps share identical colorbar scales; same entity keeps the same color paper-wide;
- [ ] Captions match the actual embedded image (zero duplicate or mismatched captions) and state what the figure shows;
- [ ] Plotted endpoints match headline numbers in the Summary Sheet, body prose, and tables;
- [ ] Every diagnostic scatter/heatmap has been checked for visible clusters, bands, or failure pockets that the model ignored;
- [ ] Every figure adds verifiable evidence — zero decorative filler, zero landscape pages.

Related: `chart_types.md` (exact chart-type selection & pitfalls), `award_patterns.md` (corpus figure metrics), `paper_standards.md` (float placement & layout).
