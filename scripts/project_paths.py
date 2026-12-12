"""Find which project a media file belongs to (projects/<name>/...)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJECTS = ROOT / "projects"


def project_dir(path: Path) -> Path | None:
    """Return projects/<name> for a file anywhere inside it, else None."""
    p = path.resolve()
    for parent in p.parents:
        if parent.parent == PROJECTS:
            return parent
    return None


def require_project(path: Path, flag: str) -> Path:
    proj = project_dir(path)
    if proj is None:
        sys.exit(
            f"{path} is not inside a project folder (projects/<name>/…).\n"
            f"Move it into projects/<name>/raw/ (bash scripts/new-project.sh <name>) or pass {flag}."
        )
    return proj
