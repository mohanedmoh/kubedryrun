import pytest

from kubedryrun import cli, exams as exams_module
from kubedryrun.lint import lint
from kubedryrun.scenarios import find


@pytest.fixture(autouse=True)
def folder(exams, monkeypatch):
    monkeypatch.setattr(exams_module, "EXAMS", exams)
    return exams


def test_a_new_scenario_has_nothing_to_complain_about(folder, capsys):
    assert cli.main(["new", "demo/cups/wash-cups"]) == 0
    out = capsys.readouterr().out
    assert "demo/cups/wash-cups" in out and "./dryrun test wash-cups" in out
    assert lint([]) == []
    scenario = find("wash-cups")
    assert (scenario.namespace, scenario.skills) == ("wash-cups", ["serving"])
    assert scenario.wrong
    assert "NAMESPACE" not in "".join(text for _, text in scenario.texts())


@pytest.mark.parametrize(
    "path, message",
    [
        ("wash-cups", "./dryrun new <exam>/<domain>/<name>"),
        ("demo/cup/wash-cups", "Did you mean 'cups'?"),
        ("deno/cups/wash-cups", "Did you mean 'demo'?"),
        ("demo/cups/Wash_Cups", "small letters, digits and dashes"),
        ("demo/cups/boil-water", "There is already a scenario 'boil-water'"),
        ("demo/cups/kettle-two", "the namespace 'kettle' of boil-water"),
        ("demo/cups/../../../x", "./dryrun new <exam>/<domain>/<name>"),
    ],
)
def test_a_wrong_path_says_what_is_right(folder, capsys, path, message):
    before = sorted(folder.rglob("*"))
    assert cli.main(["new", path]) == 1
    assert message in capsys.readouterr().err
    assert sorted(folder.rglob("*")) == before
