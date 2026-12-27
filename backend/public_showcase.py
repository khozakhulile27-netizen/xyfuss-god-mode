"""Safe static-file resolution for the public XYFUSS project showcase."""
from pathlib import Path


def resolve_showcase_asset(showcase_root: str | Path, relative_path: str) -> Path | None:
    """Return an existing file contained inside showcase_root, otherwise None."""
    root = Path(showcase_root).resolve()
    candidate = (root / relative_path).resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        return None
    return candidate if candidate.is_file() else None
