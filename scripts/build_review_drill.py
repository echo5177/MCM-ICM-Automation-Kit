"""Generate original blind-review fixtures. Keep this script and key away from reviewers.

Optional dependency: PyMuPDF. Run in a new private directory. Nothing is submitted.
The solved variants use the same observations and layout. Do not score them as
additional independent cases.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path
import textwrap

import pymupdf


CASES = {
    "M17": ("parcel intake", 44, "availability"),
    "M35": ("clinic arrivals", 62, "clean"),
    "M42": ("rental requests", 29, "occlusion"),
    "M63": ("meal orders", 87, "stale"),
    "M72": ("repair requests", 52, "claim"),
    "M91": ("courier pickups", 76, "omission"),
    "M97": ("desk bookings", 36, "clean"),
}
PROBLEM = """Operational pilot / {name}
Compare the weekly notice with last week's observed count as a forecast of this
week's demand. Predict before the week begins, using only values available by
the end of the preceding week. The ledger records end-of-week availability.
Score both methods on weeks 5 through 8 by mean absolute error (MAE).
Adopt the notice if it saves at least two units of MAE. Otherwise retain persistence.
State a numeric reserve equal to the chosen forecast's largest absolute miss.
Give one limitation and a bar chart of actual counts with a legible value on every bar.
Keep to two pages. No external claims or data are required.
"""
PROGRAM = '''import csv
from pathlib import Path

with Path(__file__).with_name("ledger.csv").open() as stream:
    rows = list(csv.DictReader(stream))
for method in ["previous", "notice"]:
    errors = [abs(int(row["actual"]) - int(row[method])) for row in rows]
    print(method, sum(errors)/len(errors), max(errors))
'''


def make_case(folder, name, offset, defect, repaired):
    folder.mkdir(parents=True)
    (folder / "problem.txt").write_text(PROBLEM.format(name=name), encoding="utf-8")
    actual = [offset + k for k in (4, 14, 7, 18)]
    previous = [offset, *actual[:-1]]
    errors = (-2, 1, -3, 2) if offset % 3 else (-7, 10, -8, 9)
    errors = [e + (offset % 4) for e in errors]
    notice = [x + k for x, k in zip(actual, errors)]
    misses = [[abs(x-p) for x, p in zip(actual, model)] for model in (previous, notice)]
    means = [sum(row)/4 for row in misses]
    late = defect == "availability"
    fallback = repaired and late
    if repaired:
        defect = "clean"
    use_notice = not fallback and means[0] - means[1] >= 2
    with (folder / "ledger.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["week", "actual", "previous", "notice", "notice_available_end_week"])
        for i, (count, last, signal) in enumerate(zip(actual, previous, notice), 5):
            writer.writerow([i, count, last, signal, i if late else i - 1])
    program = PROGRAM
    if repaired:
        program += ('if any(int(r["notice_available_end_week"]) >= int(r["week"]) for r in rows):\n'
                    '    print("Notice is retrospective. Use persistence only.")\n')
    (folder / "evaluate.py").write_text(program, encoding="utf-8")
    with pymupdf.open() as doc:
        p = doc.new_page(width=540, height=440)
        p.insert_text((36, 50), name.capitalize() + " / operating decision", fontsize=18)
        score = means[1] - .75 if defect == "stale" else means[1]
        plan = "Adopt the notice." if use_notice else "Keep persistence."
        plan += f" Notice MAE was {score:.2f} counts against {means[0]:.2f} for persistence."
        if defect != "omission":
            reserve = max(misses[int(use_notice)])
            plan += f" Reserve {reserve} additional slots to cover the largest absolute pilot error."
        if defect == "claim":
            plan += " The switch caused a 19% fall in staff turnover."
        timing = ("Notice arrived at week end. Its errors are retrospective only. "
                  if fallback else "We used the notice available before each week and "
                  "scored all four held-out weeks. ")
        for y, paragraph in [(92, plan), (197, timing +
                            "Each week has equal weight. "
                            "Persistence predicts the most recent observed count."),
                             (292, "Four weeks may miss seasonal peaks. Validate the choice on "
                              "the next quarter before expanding beyond this pilot.")]:
            p.insert_text((36, y), textwrap.fill(paragraph, 74), fontsize=11, lineheight=1.5)
        p = doc.new_page(width=540, height=440)
        p.insert_text((36, 45), "Pilot evidence / actual counts", fontsize=17)
        p.draw_line((50, 258), (490, 258))
        for j, value in enumerate(actual):
            x = 82 + j * 111
            y = 258 - 138 * value / max(actual)
            p.draw_rect((x, y, x+45, 258), color=None, fill=(.1, .37, .54))
            p.insert_text((x+10, y-7), str(value), fontsize=12)
            p.insert_text((x+3, 280), f"W{j + 5}", fontsize=11)
        y0 = 98 if defect == "occlusion" else 60
        p.draw_rect((405, y0, 495, y0+21), color=(.2, .2, .2), fill=(1, 1, 1))
        p.insert_text((413, y0+15), "Actual count", fontsize=10)
        for i, title in enumerate(("Week", "Absolute misses, persistence", "Absolute misses, notice")):
            p.insert_text((36, 328 + i*23), title, fontsize=11)
            for j, value in enumerate(([5, 6, 7, 8], *misses)[i]):
                p.insert_text((242 + j*71, 328 + i*23), str(value), fontsize=11)
        doc.save(folder / "paper.pdf", garbage=4, deflate=True)


def build(destination, repaired=False):
    destination.mkdir(parents=True, exist_ok=False)
    for label, (name, offset, defect) in CASES.items():
        make_case(destination / label, name, offset, defect, repaired)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--repaired", action="store_true")
    args = parser.parse_args()
    build(args.destination, args.repaired)
