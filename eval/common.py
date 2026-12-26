"""What the evaluation scripts share."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESULTS = ROOT / "eval/results"

sys.path.insert(0, str(ROOT / "scripts"))
import hb_lint  # noqa: E402, F401


def save(name, data):
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / name).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
