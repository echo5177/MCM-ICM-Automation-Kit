# Chart Types — Claim-to-Visual Lookup & Per-Chart Pitfalls

`figure_standards.md` governs **what roles figures play across the whole paper** (and how to design conceptual/workflow diagrams). This reference governs **which chart type to pick for a specific quantitative `data-plot`**, what makes it publication-grade, and which traps ruin it.

---

## 1. Choose by the Property Your Claim Depends On

Never start from *"what looks impressive."* Start from **"what data property must the reader verify to believe this sentence?"**

| Property the claim depends on | Use this chart | Do NOT use |
| --- | --- | --- |
| Distribution shape, skew, multimodality, outliers | Histogram (explicit bin rule) / KDE / Boxplot + jitter / Violin + box | Bar chart (categories, not distributions) |
| Bivariate relationship & strength | Scatter + regression/LOWESS fit + CI band | Line chart (implies ordered continuous $x$) |
| Pairwise correlations across many variables | Clustered correlation heatmap (diverging colormap centered at 0) | Grid of tiny pairwise scatter plots |
| Temporal trend, volatility & forecast horizon | Time-series line (solid history / dashed forecast) + shaded CI/PI | Vertical bars |
| Serial correlation / lag memory | ACF / PACF with significance bands | None (no substitute) |
| Whether residuals behave like white noise | Residual vs. fitted scatter + zero line + Q-Q plot | Reporting $R^2$ alone |
| Composition shares over time or groups | 100% stacked area / stacked proportional horizontal bars | Side-by-side pie charts |
| Algorithm convergence & optimality gap | Convergence curve **with a baseline curve** (log-$y$ if wide range) | Reporting only the final value |
| Which single parameter matters most | Horizontal Tornado chart (sorted descending) or Sobol $S_1$/$S_T$ bar | Stack of 6 separate 1D line plots |
| Interaction or regime switch across 2 parameters | 2D parameter sweep heatmap / contour phase map | Two separate 1D line plots |
| Multi-objective trade-off & chosen operating point | 2D Pareto frontier with marked knee/elbow & infeasible/red zone | Single arbitrary weighted-sum bar |
| Strategic positioning across 2 diagnostic axes | 2D 4-quadrant decision/portfolio scatter with threshold crosshairs | Unsorted multi-column table |
| Multi-criteria comparison of a few schemes ($\le 4$) | Normalized radar ($\le 8$ axes) or grouped sorted horizontal bars | Bold numbers in a dense table |
| Directional effect across competing targets (e.g., Judges vs. Fans) | Diverging butterfly / dumbbell / forest plot (with 95% CIs) or SHAP beeswarm | Separate unaligned bar charts |
| Spatiotemporal intensity (e.g., 365 days × 24 hours; season × week) | 2D matrix heatmap on shared before/after colorbar | Averaged 1D summary curve |
| Sampler convergence (MCMC / SMC) | Multi-chain trace plots + autocorrelation + $\hat{R}$ / ESS labels | Posterior mean alone |
| Natural grouping / taxonomy | Dendrogram + hierarchically reordered heatmap | Arbitrary cluster ID labels |
| Time-to-event / threshold survival / classification | Kaplan–Meier step curve + risk table; ROC + PR curve (if imbalanced) | Mean survival time; raw accuracy alone |
| Task/resource schedule or capacity flow | Gantt chart (critical path highlighted); capacity-capped Sankey | Dense schedule/flow table |
| Geographic pattern | Choropleth / point map with projection & source (see §3 below) | Table (or use ranked bar if geography is incidental) |

**One claim, one figure — never downgrade an analysis, and Upgrade = Replace (never Append).**
- If you already computed ROC/AUC, plot the ROC (and PR) curve rather than downgrading AUC scores to a plain bar chart; if you ran survival/first-passage analysis, plot a Kaplan–Meier curve; if you ran multi-parameter sensitivity, plot a Tornado/Sobol chart.
- **Upgrade means replacing a weaker plot, never appending a second plot for the same conclusion.** Empirical self-tests showed that chasing "chart variety" blindly produces duplicate figures repeating the same claim under different encodings. Chart richness is a consequence of rich analyses, never a target by itself.

---

## 2. Per-Chart Standards: Drawn Right / Common Trap / Switch When

### Distributions: Histogram / KDE / Boxplot / Violin
- **Drawn right:** State the histogram bin rule (Freedman–Diaconis or Sturges) — changing bin width can flip unimodal to bimodal. Boxplot whiskers follow Tukey's **1.5×IQR** with outliers plotted as points. Annotate effect size or summary stats (median, IQR, Cohen's $d$) when comparing groups.
- **Common trap:** Comparing boxplots across groups with wildly different sample sizes $n$ using identical box widths. Fix by scaling width by $\sqrt{n}$ or overlaying semi-transparent raw points (`alpha=0.5–0.7`).
- **Switch when:** $n < 8$ per group → plot individual points + mean/median bar directly. Multimodal distribution → switch from boxplot (which hides modes) to violin + embedded boxplot or ridge/KDE plots.

### Bivariate Relationships: Scatter + Fit
- **Drawn right:** **Always keep raw data points visible** — plotting only a smooth curve replaces evidence with conclusion. For dense datasets, use transparency (`alpha=0.4–0.7`) or hexbin density. Attach a shaded confidence interval; if using LOWESS/splines, state `frac` or degrees of freedom in prose or caption.
- **Common trap:** Over-smoothing until inconvenient bends vanish, or fitting one global line across distinct visible clusters/bands (a classic alignment red flag — model the clusters!).
- **Switch when:** $x$ is ordinal/categorical rather than continuous → switch to grouped boxplots or point-range plots.

### Pairwise Correlation & Spatiotemporal Matrices: Heatmaps
- **Drawn right:** Always include a labeled colorbar with units or correlation type (Pearson $r$ vs. Spearman $\rho$). Use a **diverging colormap** (`RdBu_r`, `coolwarm`) centered strictly at `0` for signed values (`[-1, 1]` or before/after deltas), and a **perceptually uniform sequential colormap** (`viridis`, `cividis`, `YlGnBu`) for non-negative quantities. When showing Before vs. After heatmaps (e.g., 365×24 energy/heat-gain grids), **lock both panels to the exact same colorbar range**. Reorder large correlation matrices by hierarchical clustering to expose block structure.
- **Common trap:** Using `jet`/rainbow colormaps (creates false visual boundaries and breaks in grayscale), using red-green diverging scales (fails deuteranopia), treating correlation as causality, or printing cell text below 7–8 pt.
- **Switch when:** $>20$ variables make cell annotations illegible → drop cell numbers and pair the color matrix with a dendrogram.

### Time Series, Forecasts & ACF/PACF
- **Drawn right:** Distinguish **historical observations (solid line)** from **model forecasts (dashed line)** starting cleanly at the forecast origin with a vertical divider. Always pair forecasts with uncertainty bands and state explicitly whether the band is a **Confidence Interval (CI for the mean)** or a **Prediction Interval (PI for future observations)**. Include significance bands ($\pm 1.96/\sqrt{N}$) on ACF/PACF plots.
- **Common trap:** Plotting history and forecast with the same linestyle, or hiding regime shifts/outliers behind wide moving averages.
- **Switch when:** $>5$ series overlap into spaghetti → switch to small multiples (faceted grid with shared $y$-axis).

### Model Diagnostics: Residuals & Q-Q Plots
- **Drawn right:** Residuals vs. fitted scatter with a horizontal zero line (optionally highlighting $\pm 2\sigma$ or bias band) paired beside a normal Q-Q plot with 45° reference line. Place these in the **main body** where validation is argued, not buried in an appendix — they prove the model was given a chance to fail.
- **Common trap:** Reporting only $R^2$ while residuals show curved nonlinearity, heteroscedasticity funneling, or strong autocorrelation.

### Proportions & Mode Shifts: Stacked Area / Proportional Bars
- **Drawn right:** Use pie/donut charts *only* for mutually exclusive, exhaustive compositions with $\le 5$ slices and explicit `%` labels. For composition changes over time or across regimes (e.g., Manual / Co-pilot / Autopilot task shares; SES vs. Rocket transport share), use 100% stacked area or grouped horizontal proportional bars with fixed layer order and direct percentage labels.
- **Common trap:** Placing 3 pie charts side by side to show change over time (human eyes compare lengths accurately, not wedge angles), or putting overlapping multi-label counts into a pie chart.
- **Switch when:** $>5$ categories → switch to a horizontal bar chart sorted by magnitude.

### Optimization: Convergence Curves & Pareto Frontiers
- **Drawn right:**
  - *Convergence curves:* $x$-axis = iterations or wall-clock time, $y$-axis = objective or optimality gap (log scale if spanning orders of magnitude), **always including at least one baseline curve** (greedy / naive / heuristic) and dual encoding (color + linestyle).
  - *Pareto frontiers:* Plot all feasible evaluated solutions faintly in the background, draw the non-dominated frontier boldly, explicitly annotate the **chosen operating point** (knee/elbow, minimax-regret point, or constrained optimum), and shade any **infeasible / red-line exclusion zone**.
- **Common trap:** Showing only your own algorithm's convergence with no baseline, or picking a point on a Pareto curve without naming the selection rule.

### Sensitivity & Regime Discovery: Tornado / Dumbbell / 2D Phase Maps
- **Drawn right:**
  - *Tornado / Sobol / Dumbbell charts:* Sort parameters **descending by total impact** (largest at top); mark the baseline vertical line and exact perturbation size ($\pm 10\%$, $\pm 20\%$); separate positive vs. negative shifts (or Spearman promoter vs. inhibitor direction) with contrasting colors. For **dual-regime sensitivity** (e.g., 25°C vs. −10°C), place two side-by-side panels with aligned $y$-axes to expose rank flips immediately.
  - *2D Phase / Interaction Contour Maps:* Use when two parameters interact or trigger a phase transition (capacity wall, survival cliff, safe operation area). Draw the explicit boundary/threshold contour boldly and label the named regimes directly inside the plot.
- **Common trap:** Plotting 6 separate flat 1D sensitivity lines and concluding "the model is robust." Every sensitivity chart must point to a **consequence, knee point, threshold, or limitation** (`modeling_methods.md`).
- **Switch when:** $>8\text{–}10$ parameters clutter a Tornado plot → plot the top 8 drivers and move the rest to a compact table.

### Strategic Quadrants & Diverging Attribution Charts
- **Drawn right:**
  - *2D Strategic Quadrants:* Draw explicit threshold crosshairs (justify every threshold!), lightly tint or label the 4 named quadrants directly in the corners, and label key entities cleanly without overlapping text (`adjustText` or manual offsets).
  - *Diverging Forest / Butterfly / SHAP Beeswarm:* Align competing targets (e.g., Judges vs. Fans) on a shared central zero axis, include 95% CIs on coefficients, and sort features by magnitude of divergence.
- **Common trap:** Arbitrary unlabelled quadrant splits or colliding entity labels.

### Multi-Criteria Comparison: Radar / Grouped Bars
- **Drawn right:** Normalize every radar axis to the same direction (outward = better) and scale (`[0, 1]`), stating the normalization in the caption; limit to **$\le 8$ axes and $\le 4$ series**.
- **Common trap:** Treating a radar polygon's **area** as a composite score — radar area depends on axis ordering and is mathematically meaningless. If a composite score is needed, compute and report it separately.
- **Switch when:** $>8$ dimensions → parallel coordinates; $>4$ alternatives → sorted grouped horizontal bars.

### Bayesian / Sampling Diagnostics: MCMC Trace & Calibration
- **Drawn right:** Overlay **multiple chains** (a single chain hides non-convergence), annotate $\hat{R}$ and effective sample size (ESS), and pair posterior calibration curves (predicted probability vs. empirical frequency with 45° line) with posterior CI-width distributions across strata (e.g., eliminated vs. surviving).
- **Common trap:** Plotting only one chain or hiding wide posterior intervals behind point estimates.

### Clustering, Survival & Classification: Dendrogram / KM / ROC-PR
- **Drawn right:** Dendrograms mark the cut height and resulting cluster count, stating distance metric and linkage in the caption. Kaplan–Meier plots use step functions, vertical tick marks for censored observations, and an aligned at-risk table underneath. ROC curves include the $y=x$ diagonal and descending AUC legend; for imbalanced classes, **always pair ROC with a Precision–Recall (PR) curve**.
- **Common trap:** Picking $k$ arbitrarily and drawing a dendrogram after the fact, or reporting a single accuracy number on imbalanced data.

### Schedules & Flows: Gantt & Sankey
- **Drawn right:** Gantt charts sort tasks by start time, group shared resources on one row, highlight the critical path, and use color to encode resource/phase. Sankey diagrams label exact flow volumes and explicitly mark capacity caps on bottleneck nodes.
- **Common trap:** Using rainbow colors decoratively without encoding resource or status.

### 3D Surfaces & Contours
- **Rule of thumb:** **Prefer 2D heatmaps or contour plots whenever possible** — 3D perspective distorts height comparison and hides back-slope values.
- **Drawn right (when 3D truly clarifies a topological ridge/cliff):** Always pair the 3D surface with a **2D contour projection** on the base plane (or a companion 2D panel), include a labeled colorbar, fix a clean elevation/azimuth angle that avoids occlusion, and verify matplotlib's painter-algorithm z-order (never use `bar3d` where overlapping pillars occlude each other).
- **Strictly banned:** **3D bar charts and 3D pie charts** (pure visual distortion, zero information gain).

---

## 3. Geographic Maps — Neutral Hygiene

- Whenever geographic coordinates genuinely carry the argument (e.g., global climate zones, launch-site latitudes, spatial market fields), use a standard projection appropriate to scale (e.g., Robinson/Equal Earth for global maps, Albers/Lambert for regional), cite the map/basemap source in the caption or data manifest, and avoid overlapping callout boxes.
- **If geography is merely a label for regional values** (comparing 10 countries or 8 cities without spatial interaction), **use a sorted horizontal bar chart instead** — it is far easier to read accurately and eliminates basemap/border clutter.

---

## 4. Cross-Paper Visual Consistency

Every `data-plot` in a submission must look like it came from one coherent design system:

- **One entity, one color across the entire paper:** Define a shared palette and entity-to-color mapping in `src/figure_style.py` (seeded by `templates/figure_style.template.py`) and import it in every plotting script. If "Hybrid Strategy" is navy in Figure 4, it must stay navy in Figures 9 and 14.
- **No top super-title, no cartoon icons, no repetitive boxes:** Let LaTeX `\caption{...}` carry the figure title below the plot; keep only concise panel labels `(a) ...`, `(b) ...`. Use the built-in anti-box body helpers in `src/figure_style.py` directly:
  - `plot_stacked_interval_bars` (zebra reading tracks + stacked components + 80%/95% PI whiskers + hollow diamond historical anchors);
  - `plot_diverging_lollipop` (sorted diverging stems/dots + frameless high-contrast typographic shift labels);
  - `plot_polar_small_multiples` (shared-scale Nightingale polar profiles with open top accent rules instead of boxed cards);
  - `plot_narrative_regime_panel` & `label_line_ends` (zero-legend direct end labels + soft area fills + shaded regime ribbons + frameless stat rules);
  - `add_open_callout` (open `top_rule` / `left_bar` / `underline` callouts + hairline leaders instead of closed rounded rectangles).
- **Uniform widths & font hierarchy:** Export figures sized for US Letter text width (`17.1 cm` full width, `8.2 cm` half width) so fonts are never shrunk to illegibility when scaled in LaTeX (`title > axis label > tick label >= 8 pt final`).
- **Banned distortions & range hygiene:** No dual $y$-axes with arbitrary scaling, no truncated $y$-axes on bar charts (bars encode length from zero), no 3D bars/pies, no `jet`/rainbow colormaps, no unlabeled axes or missing units. Conversely, do not let an oversized linear range crush the decision-critical signal into $<5\%$ of axis height (use inset zoom or log/broken axes), and render structural missingness / infeasible zones in neutral off-scale grey (`cmap.set_bad("#E5E7EB")`) outside the colorbar.

See `figure_standards.md` for figure composition roles, workflow diagram hierarchy, matplotlib export defaults (`pdf.fonttype = 42`, PDF+PNG), and Visual QA rules.
