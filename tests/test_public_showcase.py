from pathlib import Path

from backend.public_showcase import resolve_showcase_asset


def test_resolves_existing_showcase_asset(tmp_path: Path):
    root = tmp_path / "showcase"
    root.mkdir()
    asset = root / "index.html"
    asset.write_text("ok", encoding="utf-8")
    assert resolve_showcase_asset(root, "index.html") == asset.resolve()


def test_rejects_path_traversal(tmp_path: Path):
    root = tmp_path / "showcase"
    root.mkdir()
    secret = tmp_path / "secret.txt"
    secret.write_text("private", encoding="utf-8")
    assert resolve_showcase_asset(root, "../secret.txt") is None


def test_missing_asset_returns_none(tmp_path: Path):
    root = tmp_path / "showcase"
    root.mkdir()
    assert resolve_showcase_asset(root, "missing.js") is None
