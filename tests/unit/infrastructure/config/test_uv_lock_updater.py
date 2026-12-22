from pathlib import Path

import pytest

from bumper.infrastructure.config.uv_lock_updater import UvLockUpdater


def test_ignores_a_project_without_a_lock_file(tmp_path: Path) -> None:
    UvLockUpdater().update(tmp_path)

    assert not (tmp_path / "uv.lock").exists()


def test_reports_a_failed_lock(tmp_path: Path) -> None:
    (tmp_path / "uv.lock").write_text("")  # But no pyproject.toml to lock.

    with pytest.raises(ValueError, match="uv lock failed"):
        UvLockUpdater().update(tmp_path)
