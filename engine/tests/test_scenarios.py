from types import SimpleNamespace

import pytest

from kubedryrun import Problem
from kubedryrun.exams import load_exam
from kubedryrun.scenarios import affected, find, groups, load_scenarios, read_checks


def test_scenarios_know_their_place_and_files(exams):
    scenarios = {s.name: s for s in load_scenarios(load_exam("demo", exams))}
    assert sorted(scenarios) == ["boil-water", "pour-water", "serve-tea"]
    boil = scenarios["boil-water"]
    assert (boil.exam, boil.domain, boil.skills, boil.namespace, boil.points) == ("demo", "kettle", ["heating"], "kettle", 4)
    assert [p.name for p in boil.solutions] == ["solution.sh"]
    assert [p.name for p in boil.wrong] == ["wrong-lukewarm.sh"]


def test_the_expected_solution_comes_first(exams):
    for name in ("solution-a.sh", "solution-b.sh"):
        (exams / "demo/kettle/boil-water" / name).write_text("true\n")
    assert [p.name for p in find("boil-water", exams).solutions] == ["solution.sh", "solution-a.sh", "solution-b.sh"]


@pytest.mark.parametrize("name", ["boil-water", "demo/kettle/boil-water", "exams/demo/kettle/boil-water/"])
def test_a_scenario_is_found_by_name_or_path(exams, name):
    assert find(name, exams).name == "boil-water"


def test_a_typo_suggests_the_closest_name(exams):
    with pytest.raises(Problem, match="There is no scenario 'boil-watr'. Did you mean 'boil-water'?"):
        find("boil-watr", exams)


@pytest.mark.parametrize(
    "old, new, expected",
    [
        ("namespace: kettle\n", "", "meta.yaml: 'namespace' is missing"),
        ("minutes: 3", "minutes: 3\ncolour: red", r"meta.yaml:\d+: unknown key 'colour'"),
        ("namespace: kettle", "namespace: Kettle One", r"meta.yaml:\d+: 'Kettle One' is not a valid namespace"),
        ("namespace: kettle", "namespace: kube-system", r"meta.yaml:\d+: 'kube-system' belongs to the cluster"),
        ("skills: [heating]", "skills: []", r"meta.yaml:\d+: 'skills' must not be empty"),
        ("skills: [heating]", "skills: [steaming]", r"meta.yaml:\d+: 'steaming' is not a skill of this exam"),
    ],
)
def test_a_mistake_in_meta_names_file_line_and_key(exams, change, old, new, expected):
    change("demo/kettle/boil-water/meta.yaml", old, new)
    with pytest.raises(Problem, match=expected):
        find("boil-water", exams)


@pytest.mark.parametrize("name", ["question.md", "solution.sh", "check.sh"])
def test_a_missing_file_is_named(exams, name):
    (exams / "demo/kettle/boil-water" / name).unlink()
    with pytest.raises(Problem, match=f"boil-water: {name} is missing"):
        find("boil-water", exams)


def test_a_folder_that_is_not_a_domain_is_an_error(exams):
    (exams / "demo/kettle").rename(exams / "demo/kitchen")
    with pytest.raises(Problem, match=r"demo/kitchen: not a domain of this exam. Its domains are: kettle, cups"):
        load_scenarios(load_exam("demo", exams))


def test_one_broken_scenario_does_not_hide_the_others(exams):
    (exams / "demo/kettle/boil-water/check.sh").unlink()
    problems = []
    names = [s.name for s in load_scenarios(load_exam("demo", exams), problems.append)]
    assert sorted(names) == ["pour-water", "serve-tea"]
    assert "check.sh is missing" in str(problems[0])


def test_checks_are_read_without_running_them():
    checks = read_checks(
        "helper() {\n  true\n}\n"
        'check 1 "Plain" kubectl get pods\n'
        'WITHIN=60 check 2 "Over two lines" \\\n  helper a b\n'
        "check 3 'With $dollar' bash -c '\ncheck 9 \"in quotes\" x\n'\n"
        'cat <<X\ncheck 9 "in a heredoc" x\nX\n'
        'check 1 "One" a; check 1 "Two" b\n'
    )
    assert [(c.points, c.title, c.line) for c in checks] == [
        (1, "Plain", 4),
        (2, "Over two lines", 5),
        (3, "With $dollar", 7),
        (1, "One", 13),
        (1, "Two", 13),
    ]


@pytest.mark.parametrize(
    "script",
    [
        'if true; then\n  check 1 "a" b\nfi',
        'for i in 1 2; do\n  check 1 "a" b\ndone',
        'f() {\n  check 1 "a" b\n}',
        'true\ncheck 1 "a" b || true',
        'true\ncheck 1 "a" b && true',
        'true\ncheck 1 "a" b | cat',
        'true\ncheck 1 "a" b &',
        'true\ncheck 1 "a" b > /dev/null',
        'true\n( check 1 "a" b )',
        'true\nx=$(check 1 "a" b)',
    ],
)
def test_a_check_must_stand_on_its_own(script):
    with pytest.raises(Problem, match="must stand on its own") as problem:
        read_checks(script)
    assert problem.value.line == 2


@pytest.mark.parametrize("script", ['check "a" b', "check 1", 'check 1 "a"', 'check two "a" b', 'check 0 "a" b'])
def test_a_check_needs_points_a_title_and_a_command(script):
    with pytest.raises(Problem, match="A check needs points, a title and a command"):
        read_checks(script)


@pytest.mark.parametrize(
    "paths, expected",
    [
        (["README.md", "docs/design.md", ".github/ISSUE_TEMPLATE/scenario.yml"], []),
        (["exams/demo/kettle/boil-water/check.sh"], ["boil-water"]),
        (["exams/demo/kettle/pour-water/files/a/b.txt", "README.md"], ["pour-water"]),
        (["exams/demo/kettle/gone/check.sh"], []),
        (["versions.env"], ["serve-tea", "boil-water", "pour-water"]),
        (["images.txt"], ["serve-tea", "boil-water", "pour-water"]),
        (["images.lock"], ["serve-tea", "boil-water", "pour-water"]),
        (["engine/checks.sh"], ["serve-tea", "boil-water", "pour-water"]),
        (["images/node/Dockerfile"], ["serve-tea", "boil-water", "pour-water"]),
        (["clusters/single-node/kind.yaml"], ["serve-tea", "boil-water", "pour-water"]),
        (["exams/demo/exam.yaml"], ["serve-tea", "boil-water", "pour-water"]),
        (["engine/tests/test_lint.py", "tests/wrapper.sh"], []),
        ([".github/workflows/ci.yml"], ["serve-tea", "boil-water", "pour-water"]),
        ([], []),
    ],
)
def test_which_scenarios_a_change_affects(exams, paths, expected):
    assert [scenario.name for scenario in affected(paths, exams)] == expected


def some(names: str, exam="demo", own=False) -> list:
    return [SimpleNamespace(name=name, exam=exam, own_cluster=own) for name in names]


def test_scenarios_are_split_into_groups_of_about_the_same_size():
    assert groups(some("abcdefghi")) == [list("acegi"), list("bdfh")]
    assert groups(some("a")) == [["a"]]
    assert groups([]) == []


def test_all_scenarios_of_a_group_use_the_same_cluster():
    assert groups(some("ab") + some("cd", exam="other") + some("e") + some("f", own=True)) == [["a", "b", "e"], ["c", "d"], ["f"]]


def test_scenarios_that_break_their_cluster_take_longer_so_their_groups_are_smaller():
    assert groups(some("abcdefgh", own=True)) == [list("aceg"), list("bdfh")]
