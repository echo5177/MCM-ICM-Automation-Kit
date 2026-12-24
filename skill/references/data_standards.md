# Data And Source Standards

Use this reference in **Hours 2–16** when auditing official contest datasets, sourcing external public data, building parameter tables, or documenting a no-dataset engineering/policy pipeline.

---

## 1. Official Contest Dataset Audit (Run Before Equation 1)

Whenever COMAP ships data (especially Track C, and data-rich B/D/E prompts), run a **forensic data audit** before fitting a single model:

1. **Problem-defined validity rules first, statistical outliers second.** Check domain/rule boundaries explicitly stated in the prompt (valid date ranges, scoring caps, elimination/withdrawal rules, physical limits, active roster status) *before* running IQR or Z-score outlier filters. A record that looks statistically extreme (e.g., a finalist or viral outlier) is often the exact phenomenon the prompt asks you to explain, whereas an invalid record (impossible score, non-competing week) must be separated structurally.
2. **Audit multi-sheet workbooks completely (`.xlsx` / `.xls`).** Never call `pd.read_excel(path)` on sheet 0 blindly. Programmatically inspect:
   - every sheet name (including **hidden sheets** and metadata/notes tabs);
   - hidden rows/columns, merged multi-row headers, cell comments/footnotes;
   - formula cells vs. cached values (verify formulas evaluate cleanly and are not stale or `#REF!`/`#VALUE!`).
3. **Separate structural zeros from true missingness & reshape cleanly.** In wide-format panel/contest files (e.g., `week1_score ... week11_score`), explicitly distinguish `0` meaning *"eliminated / not active"* from `N/A` meaning *"judge absent / week not held"* or *"withdrew."* Reshape wide-to-long early and log exact counts of anomalous events (withdrawals, non-elimination rounds, multi-elimination rounds, finales, score-scale shifts).
4. **Guard data types, string joins, and raw CSV typos.**
   - Inspect IDs (leading zeros), dates, durations (`mm:ss` vs. `hh:mm`), and mixed decimal/percentage columns on load (`utf-8-sig` safe).
   - **Never join entities on fuzzy substrings** — always normalize and verify exact 1-to-1 keys and exclude summary rows (`"Team Totals"`, `"League Average"`). Even 2026 O papers suffered from `"Seth Curry"` inheriting `"Stephen Curry"`'s score and `"Team Totals"` being plotted as a player because of unchecked joins!
   - Spot-check extreme rows for raw CSV typos (e.g., decimal shifts or duplicate entries) and document any repair transparently.
5. **Enforce strict anti-lookahead alignment on external time series.** Whenever merging external series (Google Trends, news volume, weather, financial indices) with contest timelines, align strictly to **pre-event / pre-broadcast windows** so future outcomes never leak backwards into predictors.

---

## 2. Reconstructible Preprocessing Attrition Log

Document every cleaning and filtering step in a compact table (or script output saved in `reports/`) so any reader can reconstruct your final modeling sample from the raw file:

| Step | Action & Rule (Domain vs. Statistical) | Rows Before | Rows Dropped / Imputed | Rows After | Attrition Bias Check |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | Raw official file loaded | — | — | $N_0$ | Verify checksum & schema |
| 1 | Remove non-competing structural zeros / summary rows | $N_0$ | $-\Delta_1$ | $N_1$ | Structural, no bias |
| 2 | Handle missing values (state exact method: listwise / group mean / model-based) | $N_1$ | $\Delta_2$ | $N_2$ | Check whether missingness correlates with target/era |
| 3 | Deduplicate / repair documented raw typos | $N_2$ | $\Delta_3$ | $N_3$ | List exact repaired keys |

Never drop $>5\%$ of records silently without checking whether dropped rows systematically differ from retained rows.

---

## 3. Source Role Classification (Strict Separation)

Classify every source in `reports/data_source_manifest.csv` by one exact role (`source_role_checker` enforces this):

| Role | Meaning | Allowed Paper Claim |
| --- | --- | --- |
| `official_problem` | Contest prompt constants or official attached datasets | Primary problem ground truth |
| `true_dataset` | Real external data downloaded and parsed directly in computation | Empirical data / calibration / validation |
| `parameter_source` | Engineering datasheet, agency report, or peer-reviewed paper supplying specific constants | Cited physical/economic parameter |
| `documentation_source` | Background methodology, API docs, or policy context | Contextual citation only |
| `validation_source` | Independent external benchmark or historical analog held out from fitting | External sanity / validation check |
| `scenario_assumption` | Team-defined stress scenario or policy envelope | Transparent assumption + sensitivity |

**Hard rule:** Never let a `documentation_source` or local markdown source card masquerade as a `true_dataset`.

---

## 4. External Data Acquisition Workflow

1. Write `reports/external_data_needs.md` (seeded by `templates/external_data_needs.template.md`) *before* searching: name each needed variable, units, granularity, and fallback if unavailable.
2. Prefer primary, official, public, stable, citable sources (government agencies: BLS, O\*NET, EIA, NOAA, EPA, NASA; international bodies: UN, World Bank, IPCC, OECD, UNESCO; peer-reviewed datasets & manufacturer datasheets). Obey contest-window blocked-host rules (`competition_operations.md`).
3. Record rejected candidate sources and why if the selection is non-obvious.
4. Save the actual downloaded data/evidence locally with SHA-256 hash, URL, access date, license/terms, local path, role, and where it is used in `reports/data_source_manifest.csv`.
5. Parse all raw files via reproducible scripts (`src/`); never hand-edit CSVs in Excel without logging the transformation.

---

## 5. Parameter Tables & Provenance (`reports/param_ledger.csv`)

Every parameter placed into code must be logged in `reports/param_ledger.csv` (and exported cleanly to LaTeX via `scripts/export_ledger_tables.py` so prose, code, and tables never drift). Each parameter table in the paper must specify:

- **Symbol & Name** (matching Notation and code exactly);
- **Value & Unit** (explicitly verify unit conversions such as `3600` s/h, `$/kWh`, `%` vs. decimal);
- **Origin / Provenance Level** (`L0` Assumed+sensitivity, `L1` Estimated from residuals, `L2` Identified from data structure, `L3` Derived from first-principles mechanism — see `modeling_methods.md`);
- **Source ID or Derivation** (concrete citation, regression equation, or prompt clause — never vague filler like *"source-justified modeling assumption"*);
- **Uncertainty / Sensitivity Range** used in stress tests;
- **Where Used** (equation or module).

**Lab-to-Target Physics Scaling:** When transferring constants from a reference specimen/system (e.g., an 18650 laboratory cell scaled to a smartphone pouch battery, or a reference city scaled to a campus building), write the explicit physical scaling law ($R \propto 1/k,\; C \propto k$) and flag any geometric or regime mismatch in Limitations.

---

## 6. When No Real Dataset Ships (and Proprietary-Data Upgrade Paths)

Many Track A, B, E, and F prompts ship **zero datasets**. Winning papers still refuse arbitrary guesses:

1. **Parameter Triangulation:** Cross-check key constants across $\ge 2$ independent authoritative sources (datasheets, agencies, benchmarks) and verify order-of-magnitude realism (e.g., commercial electricity `~$0.10–0.15/kWh`, carbon factor `~0.4 kg CO2/kWh`, launch cost regressions).
2. **State proxy limits honestly:** If public data forces an ordinal proxy or yields a weak empirical fit (e.g., commercial stickiness $\rho = 0.11$), report the real fit transparently rather than fabricating $R^2$.
3. **Provide a Proprietary-Data Upgrade Path:** Write the exact calibration/econometric equation the decision-maker should run once internal records (e.g., ticket demand logs, internal P&L, proprietary telemetry) are plugged into your model, turning a data constraint into an executive strength.

Related: `modeling_methods.md` (L0–L3 provenance & anti-leakage audits), `model_semantic_audit.md` (proxy validity), `problem_playbook.md` (track-specific data sources).
