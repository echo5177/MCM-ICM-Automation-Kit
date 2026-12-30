import shutil

import pytest

from scripts.rehearse_handoff import rehearse


@pytest.mark.skipif(not all(shutil.which(x) for x in ("git", "pdflatex")),
                    reason="offline drill requires Git and TeX")
def test_disposable_handoff(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert len(rehearse()) == 64
    assert not list(tmp_path.iterdir())
