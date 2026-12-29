"""Offline two-role drill in disposable Git clones. No team approvals are recorded."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import subprocess
import tempfile


def rehearse() -> str:
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               GIT_TERMINAL_PROMPT="0", SOURCE_DATE_EPOCH="1704067200")

    def run(cwd, *args, conflict=False):
        proc = subprocess.run(args, cwd=cwd, env=env, capture_output=True, timeout=60)
        if proc.returncode != int(conflict):
            raise RuntimeError(f"{args[0]} {args[1]} failed: "
                               + (proc.stdout + proc.stderr)[-1000:].decode(errors="replace"))
        return proc.stdout

    def git(cwd, *args, **kwargs):
        return run(cwd, "git", "-c", "user.name=Rehearsal " + cwd.name,
                   "-c", "user.email=drill@example.invalid", "-c", "core.autocrlf=false",
                   *args, **kwargs)

    def compile_paper(cwd):
        run(cwd, "pdflatex", "-no-shell-escape", "-interaction=nonstopmode",
            "-halt-on-error", "paper.tex")
        data = (cwd / "paper.pdf").read_bytes()
        if not data.startswith(b"%PDF-"):
            raise RuntimeError("Compilation did not produce a PDF")
        return hashlib.sha256(data).hexdigest()

    with tempfile.TemporaryDirectory(prefix="handoff-") as sandbox:
        root = Path(sandbox)
        a, b = root / "capacity", root / "demand"
        a.mkdir()
        git(a, "init", "-b", "main")
        (a / "paper.tex").write_text(
            "\\documentclass{article}\n\\begin{document}\n\\input{choice.tex}\n\\end{document}\n",
            encoding="ascii")
        (a / "choice.tex").write_text("Pending.\n", encoding="ascii")
        git(a, "add", "paper.tex", "choice.tex")
        git(a, "commit", "-m", "common source")
        git(root, "clone", "--no-local", str(a), str(b))

        # Both roles start at the same commit. Their independent claims overlap.
        for cwd, value in ((a, 8 * 12), (b, 65 + 35)):
            git(cwd, "switch", "-c", "work/" + cwd.name)
            (cwd / (cwd.name + ".txt")).write_text(f"{value}\n", encoding="ascii")
            (cwd / "choice.tex").write_text(f"{cwd.name} {value} units.\n", encoding="ascii")
            git(cwd, "add", "choice.tex", cwd.name + ".txt")
            git(cwd, "commit", "-m", cwd.name)
        git(a, "fetch", str(b), "work/demand")
        git(a, "merge", "--no-edit", "FETCH_HEAD", conflict=True)
        if git(a, "diff", "--name-only", "--diff-filter=U").strip() != b"choice.tex":
            raise RuntimeError("Expected exactly one unresolved decision")

        # Resolve the decision from both ledgers. Neither branch wins by default.
        def value(cwd, name):
            return int((cwd / (name + ".txt")).read_text(encoding="ascii"))

        gap = value(a, "demand") - value(a, "capacity")
        (a / "choice.tex").write_text(f"Reserve {gap} additional units.\n", encoding="ascii")
        git(a, "add", "choice.tex")
        git(a, "commit", "-m", "resolve capacity shortfall")
        digest = compile_paper(a)
        git(a, "add", "paper.pdf")
        git(a, "commit", "-m", "freeze simulated artifact")
        git(a, "tag", "drill-reviewed")
        git(b, "fetch", "origin", "tag", "drill-reviewed")
        git(b, "switch", "--detach", "drill-reviewed")
        for cwd, other, expected in ((a, "demand", sum([60, 5, 30, 5])),
                                     (b, "capacity", sum([12] * 8))):
            if value(cwd, other) != expected or gap != 4:
                raise RuntimeError(f"{cwd.name} rejected the other ledger")
            for name in ("paper.pdf", "choice.tex"):
                (cwd / name).write_bytes(b"damaged")
            git(cwd, "restore", "--source=drill-reviewed", "--", "paper.pdf", "choice.tex")
            if hashlib.sha256((cwd / "paper.pdf").read_bytes()).hexdigest() != digest:
                raise RuntimeError("Frozen PDF differs after restore")
            if b"Reserve 4 additional units." not in (cwd / "choice.tex").read_bytes():
                raise RuntimeError("Wrong decision after restore")
            # Recompilation tests source readiness, independently of binary recovery.
            compile_paper(cwd)
        return digest


if __name__ == "__main__":
    restored = rehearse()
    print("Simulation only: one conflict, reserve 4, two cross-checks, two restores and builds.")
    print("Recovered SHA-256:", restored)
