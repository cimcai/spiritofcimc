"""Load floor plan from YAML. Used by perception and Moltbot plugins/skills."""
import os
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

DEFAULT_PATH = Path(__file__).parent / "floor_plan.yaml"


def load_floor_plan(path: os.PathLike | str | None = None) -> dict:
    path = path or DEFAULT_PATH
    path = Path(path)
    if not path.exists():
        return {"rooms": {}, "walls": []}
    if yaml is None:
        raise ImportError("PyYAML required: pip install pyyaml")
    with open(path) as f:
        return yaml.safe_load(f) or {"rooms": {}, "walls": []}


def get_rooms_with_mics(floor_plan: dict | None = None) -> list[str]:
    fp = floor_plan or load_floor_plan()
    return [r for r, data in fp.get("rooms", {}).items() if data.get("mic_id")]
