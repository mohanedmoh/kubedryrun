from kubedryrun import Problem, cli


def test_without_a_command_all_commands_are_listed(capsys):
    assert cli.main([]) == 0
    out = capsys.readouterr().out
    assert cli.COMMANDS
    for name in cli.COMMANDS:
        assert f"./dryrun {name}" in out


def test_a_typo_suggests_the_closest_command(capsys):
    assert cli.main(["unti"]) == 2
    assert "Did you mean 'unit'?" in capsys.readouterr().err


def test_a_problem_is_one_sentence_and_not_a_traceback(capsys, monkeypatch):
    def broken(args):
        raise Problem("The file is not there.")

    monkeypatch.setitem(cli.COMMANDS, "broken", cli.Command([("broken", "")], broken))
    assert cli.main(["broken"]) == 1
    assert capsys.readouterr().err == "The file is not there.\n"


def test_ctrl_c_ends_quietly(capsys, monkeypatch):
    def interrupted(args):
        raise KeyboardInterrupt

    monkeypatch.setitem(cli.COMMANDS, "long", cli.Command([("long", "")], interrupted))
    assert cli.main(["long"]) == 130
    assert "Traceback" not in capsys.readouterr().err
