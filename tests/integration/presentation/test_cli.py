import pytest


def test_next_does_not_write(repo, run_cli, write_pyproject):
    config = write_pyproject("0.0.0")
    repo.commit("feat: a")

    assert run_cli("next") == (0, "0.1.0", "")
    assert 'version = "0.0.0"' in config.read_text()


@pytest.mark.parametrize(
    ("before", "output"),
    [
        ("0.0.0", "0.0.0 -> 0.1.0"),
        ("0.1.0-rc.1", "0.1.0-rc.1 -> 0.1.0"),
        ("0.1.0", "0.1.0 is already up to date"),
    ],
)
def test_apply(repo, run_cli, write_pyproject, before, output):
    config = write_pyproject(before)
    repo.commit("feat: a")

    assert run_cli("apply") == (0, output, "")
    assert 'version = "0.1.0"' in config.read_text()


def test_apply_never_lowers_the_version(repo, run_cli, write_pyproject):
    config = write_pyproject("0.5.0")
    repo.commit("update stuff")

    code, out, err = run_cli("apply")

    assert (code, out) == (1, "")
    assert "lower than 0.5.0" in err
    assert 'version = "0.5.0"' in config.read_text()


def test_apply_without_config(repo, run_cli):
    repo.commit("feat: a")

    code, _, err = run_cli("apply")

    assert code == 1
    assert "bumper: error:" in err
