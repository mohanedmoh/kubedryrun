"""Follows docs/adding-a-scenario.md word for word, so the guide always works."""

import re
import shutil

from kubedryrun import ROOT, cli, exams as exams_module, store
from kubedryrun.new import new
from kubedryrun.scenarios import find

GUIDE = (ROOT / "docs/adding-a-scenario.md").read_text()


def test_the_guide_works_word_for_word(host, tmp_path, monkeypatch, capsys):
    shutil.copytree(ROOT / "exams/ckad", tmp_path / "ckad")
    monkeypatch.setattr(exams_module, "EXAMS", tmp_path)
    monkeypatch.setattr(store, "STORE", tmp_path / "store")  # an exam of your own must not stop this test
    monkeypatch.setattr("kubedryrun.hosts.ensure", lambda exam, name: host)

    folder = new(re.search(r"^\./dryrun new (\S+)$", GUIDE, re.M)[1])
    files = re.findall(r"^`([\w.-]+)`:\n\n```\w+\n(.*?)^```$", GUIDE, re.M | re.S)
    assert len(files) == 7
    for name, text in files:
        (folder / name).write_text(text)
    (folder / re.search(r"Remove `([\w.-]+)`", GUIDE)[1]).unlink()

    code = cli.main(["test", folder.name])
    out = capsys.readouterr().out
    shown = re.search(rf"^```\n({folder.name}\n.*?)^```$", GUIDE, re.M | re.S)[1]
    assert (code, out) == (0, shown)
    assert find(folder.name).points == 4
