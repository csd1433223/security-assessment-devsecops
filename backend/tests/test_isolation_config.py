from pathlib import Path


def test_compose_declares_non_networked_read_only_fixture_boundary() -> None:
    compose = (Path(__file__).resolve().parents[2] / "isolation-compose.yaml").read_text(encoding="utf-8")

    assert "network_mode: none" in compose
    assert "read_only: true" in compose
    assert "- ALL" in compose
    assert "no-new-privileges:true" in compose
    assert "docker.sock" not in compose
    assert "/workspace/source:ro" in compose
    assert "cpus: 1.0" in compose
    assert "mem_limit: 1g" in compose
    assert "noexec,nosuid" in compose
