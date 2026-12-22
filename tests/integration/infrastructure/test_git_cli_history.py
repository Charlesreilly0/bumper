from pathlib import Path

import pytest

from bumper.infrastructure.release.git_cli_history import GitCliHistory
from tests.integration.conftest import GitRepo


def test_refuses_a_shallow_clone(
    repo: GitRepo, tmp_path_factory: pytest.TempPathFactory
) -> None:
    repo.commit("feat: a")
    repo.commit("feat: b")
    clone = tmp_path_factory.mktemp("clone") / "shallow"
    repo.git("clone", "--quiet", "--depth=1", repo.path.as_uri(), str(clone))

    with pytest.raises(ValueError, match="shallow clone"):
        GitCliHistory().commits(Path(clone), since=None)
