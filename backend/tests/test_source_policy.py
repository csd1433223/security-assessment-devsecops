from pathlib import Path

import pytest

from app.source_policy import SourcePolicyError, validate_authorized_source


def test_registered_demo_source_returns_manifest(tmp_path: Path) -> None:
    fixture = tmp_path / "fixture"
    fixture.mkdir()
    (fixture / "settings.py").write_text("DEBUG = True\n", encoding="utf-8")

    manifest = validate_authorized_source("demo_source", "demo_source", fixture)

    assert manifest.file_count == 1
    assert manifest.size_bytes > 0
    assert len(manifest.fingerprint) == 64


def test_path_outside_allowed_root_is_rejected(tmp_path: Path) -> None:
    allowed = tmp_path / "allowed"; allowed.mkdir()
    outside = tmp_path / "outside"; outside.mkdir()

    with pytest.raises(SourcePolicyError, match="source_path_outside_allowed_root"):
        validate_authorized_source("local_path", str(outside), allowed)
