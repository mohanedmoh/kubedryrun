import subprocess

import pytest

from kubedryrun import Problem, cli, proxy, store

from fakes import COMPANY, PARTNER


def test_without_a_proxy_there_are_no_settings(way_out):
    assert proxy.settings() == {} and proxy.certificates() == ""
    way_out(NO_PROXY="intern.example")
    assert proxy.settings() == {}


@pytest.mark.parametrize("name", ["HTTPS_PROXY", "https_proxy"])
def test_programs_find_the_proxy_in_capital_and_in_small_letters(way_out, name):
    way_out(**{name: "http://proxy:3128"})
    direct = "localhost,127.0.0.0/8,::1"
    wanted = {"HTTPS_PROXY": "http://proxy:3128", "NO_PROXY": direct}
    assert proxy.settings() == wanted | {name.lower(): value for name, value in wanted.items()}


def test_what_is_on_the_node_itself_never_goes_to_the_proxy(way_out, monkeypatch):
    way_out(HTTP_PROXY="http://proxy:3128", NO_PROXY="intern.example, localhost")
    assert proxy.settings()["NO_PROXY"] == "intern.example,localhost,127.0.0.0/8,::1"
    seen = []
    monkeypatch.setitem(cli.COMMANDS, "probe", cli.Command([("probe", "")], lambda args: seen.append(proxy.os.environ["no_proxy"])))
    assert cli.main(["probe"]) == 0
    assert seen == [proxy.settings()["NO_PROXY"]]  # also when it is asked again with its own answer


def test_a_file_may_have_several_certificates_and_other_text(way_out):
    way_out(certificates=f"# Unser Schlüssel\n{COMPANY}\n# and a partner\n{PARTNER}")
    assert COMPANY in proxy.certificates() and PARTNER in proxy.certificates()


def test_the_certificate_of_a_single_website_is_refused(way_out):
    website = ["openssl", "req", "-x509", "-newkey", "ed25519", "-nodes", "-keyout", "/dev/null", "-subj", "/CN=shop.example"]
    made = subprocess.run([*website, "-addext", "basicConstraints=critical,CA:FALSE"], capture_output=True, text=True)
    way_out(certificates=made.stdout)
    with pytest.raises(Problem, match="no certificate of a CA"):
        proxy.certificates()


@pytest.mark.parametrize("text", ["nothing", COMPANY.replace("MII", "MIX", 1), COMPANY + PARTNER[:300]])
def test_a_damaged_file_is_refused(way_out, text):
    way_out(certificates=text)
    with pytest.raises(Problem, match="damaged"):
        proxy.certificates()


def test_the_login_for_a_proxy_is_hidden(way_out):
    way_out(HTTP_PROXY="me:secret@proxy:3128", HTTPS_PROXY="http://me:other%40secret@proxy:3128")
    text = "-e HTTP_PROXY=me:secret@proxy:3128 -e HTTPS_PROXY=http://me:other%40secret@proxy:3128 and me@example.com"
    assert proxy.hide_login(text) == "-e HTTP_PROXY=...@proxy:3128 -e HTTPS_PROXY=http://...@proxy:3128 and me@example.com"


def test_an_address_with_an_empty_login_changes_nothing(way_out):
    way_out(HTTP_PROXY="http://@proxy:3128")
    assert proxy.hide_login("me@proxy and http://@proxy:3128") == "me@proxy and http://@proxy:3128"


def test_a_name_without_a_password_is_only_hidden_in_the_address_of_the_proxy(way_out):
    way_out(HTTP_PROXY="http://me@proxy:3128/")
    assert proxy.hide_login("me@tea.example, http://me@proxy:3128") == "me@tea.example, http://...@proxy:3128"


def test_what_the_engine_keeps_for_the_learner_stays_as_it_is(way_out, monkeypatch, tmp_path):
    way_out(HTTP_PROXY="http://me:secret@proxy:3128")
    monkeypatch.setattr(store, "STORE", tmp_path)
    question = "Write http://me:secret@proxy:3128 into the file"
    assert store.save("exam.json", question).read_text() == question
