"""Runs the helpers in real Bash. Only kubectl is a fake: a script that each test writes."""

import os
import subprocess
import time

import pytest

from kubedryrun import ROOT, Problem
from kubedryrun.grade import read_results
from kubedryrun.scenarios import read_checks


@pytest.fixture
def run(tmp_path):
    def run_checks(script, kubectl="exit 1", wait=0, limit=10, times=1):
        fake = tmp_path / "kubectl"
        fake.write_text(f"#!/bin/bash\n{kubectl}\n")
        fake.chmod(0o755)
        env = {"PATH": f"{tmp_path}:{os.environ['PATH']}", "WAIT": str(wait), "LIMIT": str(limit), "TRIES": f"{tmp_path}/tries"}
        done = subprocess.run(["bash", "-c", f". {ROOT}/engine/checks.sh\n{script}"], env=env, capture_output=True, text=True)
        return read_results(done.stdout, read_checks(script))

    return run_checks


def one(results):
    assert len(results) == 1
    return results[0]


def test_a_check_passes_when_its_command_works(run):
    result = one(run('check 2 "Works" true'))
    assert (result.passed, result.points, result.title, result.reason) == (True, 2, "Works", "")


def test_the_login_of_a_proxy_is_not_in_the_reason(run, way_out):
    """The reason is on the page and in the kept report, and somebody may paste it into an issue."""
    way_out(HTTPS_PROXY="http://me:secret@proxy:3128")
    result = one(run("""check 2 "Uses http://me:secret@proxy:3128" bash -c 'echo "no way to http://me:secret@proxy:3128"; exit 1'"""))
    assert result.reason == "no way to http://...@proxy:3128"
    assert result.title == "Uses http://me:secret@proxy:3128"  # that is from check.sh, and the same for everybody


def test_any_failing_line_fails_the_check_and_is_named(run):
    result = one(run('both() {\n  test 1 = 2\n  true\n}\ncheck 2 "Both" both'))
    assert not result.passed
    assert result.reason == "this command failed: test 1 = 2"


def test_the_reason_is_what_the_command_said(run):
    result = one(run('check 1 "Exists" kubectl get pod web', kubectl='echo "pods \\"web\\" not found" >&2; exit 1'))
    assert result.reason == 'pods "web" not found'


def test_field_compares_exactly(run):
    script = """check 1 "Memory" field quota/q '{.spec.hard.memory}' 2Gi"""
    assert one(run(script, kubectl="echo -n 2Gi")).passed
    assert one(run(script, kubectl="echo -n 2G")).reason == "quota/q {.spec.hard.memory}: expected 2Gi, found 2G"
    assert one(run(script, kubectl="true")).reason == "quota/q {.spec.hard.memory}: expected 2Gi, found nothing"


def test_field_takes_stars_literally(run):
    script = """check 1 "Schedule" field cronjob/c '{.spec.schedule}' '*/2 * * * *'"""
    assert one(run(script, kubectl="echo -n '*/2 * * * *'")).passed
    assert not one(run(script, kubectl="echo -n '1/2 0 0 0 0'")).passed


def test_prints_says_what_it_expected_also_after_a_long_output(run):
    result = one(run("""check 1 "Green" prints 'nginx/1.29' kubectl logs web""", kubectl="seq 100"))
    assert result.reason == "expected output like 'nginx/1.29', but it ended with:\n97\n98\n99\n100"


def test_prints_looks_for_a_pattern(run):
    script = """check 1 "Greets" prints '^hello' kubectl logs web"""
    assert one(run(script, kubectl="echo hello world")).passed
    assert one(run(script, kubectl="echo goodbye")).reason == "expected output like '^hello', got: goodbye"
    assert one(run(script, kubectl="echo no such pod; exit 1")).reason == "no such pod"


def test_ready_shows_the_state_of_a_pod(run):
    pod = 'case "$*" in *jsonpath*) echo -n {} ;; *) echo "web 0/1 CrashLoopBackOff 3 1m" ;; esac'
    assert one(run('check 1 "Runs" ready pod/web', kubectl=pod.format("True"))).passed
    result = one(run('check 1 "Runs" ready pod/web', kubectl=pod.format("False")))
    assert result.reason == "pod/web is not ready: web 0/1 CrashLoopBackOff 3 1m"


def test_ready_asks_for_the_rollout_of_everything_else(run):
    result = one(run('check 1 "Runs" ready deployment/web', kubectl='echo "$*"; exit 1'))
    assert result.reason == "rollout status deployment/web --timeout=1s"


def test_a_check_waits_until_it_is_true(run):
    ready_on_third_try = 'echo x >> "$TRIES"; [ "$(wc -l < "$TRIES")" -ge 3 ]'
    assert one(run('check 1 "Soon" kubectl get pod', kubectl=ready_on_third_try, wait=5)).passed


def test_all_checks_share_one_wait(run):
    start = time.monotonic()
    results = run("\n".join(f'check 1 "Never {n}" false' for n in range(5)), wait=2)
    assert [r.passed for r in results] == [False] * 5
    assert time.monotonic() - start < 4


def test_one_check_can_wait_longer(run):
    ready_after_two_seconds = '[ -e "$TRIES" ] || date +%s > "$TRIES"; [ $(($(date +%s) - $(cat "$TRIES"))) -ge 2 ]'
    assert one(run('WITHIN=5 check 1 "Later" kubectl get pod', kubectl=ready_after_two_seconds, wait=1)).passed


def test_a_check_that_hangs_does_not_stop_the_next_one(run):
    first, second = run('forever() { while :; do sleep 1; done; }\ncheck 1 "Hangs" forever\ncheck 1 "Next" true', limit=1)
    assert first.reason == "took longer than 1 seconds"
    assert second.passed


def test_functions_and_variables_of_the_script_can_be_used(run):
    assert one(run('name=web\nis_web() { [[ $name == "$1" ]]; }\ncheck 1 "Name" is_web web')).passed


def test_a_failing_check_fails_even_inside_an_if():
    # lint refuses this, but in plain Bash it would pass by accident
    script = f'. {ROOT}/engine/checks.sh\nboth() {{ false; true; }}\nif check 1 "Both" both; then :; fi'
    done = subprocess.run(["bash", "-c", script], env={**os.environ, "WAIT": "0"}, capture_output=True, text=True)
    assert "\tfailed\t" in done.stdout


@pytest.mark.parametrize(
    "kubectl, passed, reason",
    [
        ("echo 'wget: download timed out'; echo 'command terminated with exit code 1' >&2; exit 1", True, ""),
        ("echo '<html>'", False, "should have failed but worked: kubectl exec other -- wget api"),
        ("echo 'Error from server (NotFound): pods \"other\" not found' >&2; exit 1", False,
         'could not be tested: Error from server (NotFound): pods "other" not found'),
        ("echo 'The connection to the server 10.0.0.1:6443 was refused - did you specify the right host or port?' >&2; exit 1",
         False, "could not be tested: The connection to the server 10.0.0.1:6443 was refused - did you specify the right host or port?"),
    ],
)  # fmt: skip
def test_must_fail_tells_blocked_from_broken(run, kubectl, passed, reason):
    result = one(run('check 1 "Blocked" must_fail kubectl exec other -- wget api', kubectl=kubectl))
    assert (result.passed, result.reason) == (passed, reason)


def test_must_fail_needs_a_cluster_that_answers(run):
    script = 'check 1 "Not allowed" must_fail kubectl auth can-i delete pods'
    assert one(run(script, kubectl="echo no; exit 1")).passed
    down = "echo 'The connection to the server localhost:8080 was refused' >&2; exit 1"
    assert one(run(script, kubectl=down)).reason.startswith("could not be tested")


def test_odd_characters_come_back_unchanged(run):
    title = """It's "50 %" \t ü \\n $HOME ; | &"""
    quoted = "'" + title.replace("'", "'\\''") + "'"
    result = one(run(f"check 1 {quoted} bash -c 'echo \"grüße\t%s\"; echo two; exit 1'"))
    assert (result.title, result.reason) == (title, "grüße\t%s\ntwo")


def test_output_without_a_line_break_does_not_hide_a_check(run):
    assert one(run('printf "no line break"\ncheck 1 "Seen" true')).passed


def test_a_script_that_stops_early_is_an_error_and_not_a_score(run):
    with pytest.raises(Problem, match="stopped after 2 of 3 checks"):
        run('check 1 "a" true\ncheck 1 "b" true\nexit 0\ncheck 1 "c" true')


def test_must_fail_finds_exec_after_other_options(run):
    result = one(run(
        'check 1 "Blocked" must_fail kubectl -n shop exec other -- wget api',
        kubectl="echo 'Error from server (NotFound): pods \"other\" not found' >&2; exit 1",
    ))  # fmt: skip
    assert result.reason.startswith("could not be tested")


def test_must_fail_accepts_what_a_blocked_program_says(run):
    says = "echo 'dial tcp 10.0.0.1:80: i/o timeout'; echo 'command terminated with exit code 1' >&2; exit 1"
    assert one(run('check 1 "Blocked" must_fail kubectl exec other -- client api', kubectl=says)).passed


@pytest.mark.parametrize("code", [126, 127])
def test_must_fail_needs_a_program_that_exists(run, code):
    says = f"echo 'sh: curl: not found'; echo 'command terminated with exit code {code}' >&2; exit {code}"
    result = one(run('check 1 "Blocked" must_fail kubectl exec other -- sh -c "curl api"', kubectl=says))
    assert (result.passed, result.reason) == (
        False,
        f"could not be tested: command terminated with exit code {code}",
    )


def test_a_silent_command_without_a_function_is_named(run):
    assert one(run('check 1 "Saved" grep -q "two words" /dev/null')).reason == "this command failed: grep -q two words /dev/null"


def test_an_untouched_cluster_is_checked_once_without_waiting(run):
    begin = time.monotonic()
    assert not one(run('WITHIN=9 check 1 "Later" false', wait=0)).passed
    assert time.monotonic() - begin < 2
