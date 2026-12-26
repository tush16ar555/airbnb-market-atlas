"""Compare a rebuilt listings.json and names.json with an earlier version, column by column.

    python pipeline/compare.py OLD_FOLDER [NEW_FOLDER]

Used to prove that moving from the original script to the pipeline changed
only what it was meant to change.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.export import unpack  # noqa: E402


def compare(old_dir: Path, new_dir: Path) -> dict[str, int]:
    """Number of listings that differ in each column, and of differing reference lists."""
    old, new = (json.loads((d / "listings.json").read_text()) for d in (old_dir, new_dir))
    diffs = {
        col: int((unpack(old["c"][col], old["w"][col]) != unpack(new["c"][col], new["w"][col])).sum())
        for col in old["c"]
    }
    diffs |= {f"meta.{k}": int(old["meta"][k] != new["meta"][k]) for k in old["meta"]}
    old_names, new_names = (json.loads((d / "names.json").read_text()) for d in (old_dir, new_dir))
    diffs |= {f"names.{k}": sum(a != b for a, b in zip(old_names[k], new_names[k], strict=True))
              for k in old_names}
    return diffs


if __name__ == "__main__":
    old_dir = Path(sys.argv[1])
    new_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parents[1] / "dashboard"
    result = compare(old_dir, new_dir)
    changed = {k: v for k, v in result.items() if v}
    print(f"{len(result) - len(changed)} of {len(result)} columns and lists are identical")
    for name, count in changed.items():
        print(f"  {name}: {count:,} differ")
