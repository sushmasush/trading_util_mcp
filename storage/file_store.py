import json
import csv
import os
from datetime import datetime
from pathlib import Path


DATA_DIR = Path(os.getenv("DATA_DIR", "data"))


def _ensure_dir(subdir: str) -> Path:
    path = DATA_DIR / subdir
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_json(subdir: str, filename: str, data: dict | list) -> str:
    dir_path = _ensure_dir(subdir)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_path = dir_path / f"{filename}_{ts}.json"
    with open(file_path, "w") as f:
        json.dump(data, f, indent=2, default=str)
    return str(file_path)


def save_csv(subdir: str, filename: str, rows: list[dict]) -> str:
    if not rows:
        return ""
    dir_path = _ensure_dir(subdir)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_path = dir_path / f"{filename}_{ts}.csv"
    with open(file_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    return str(file_path)


def list_reports(subdir: str = "") -> list[dict]:
    base = DATA_DIR / subdir if subdir else DATA_DIR
    if not base.exists():
        return []
    files = []
    for f in sorted(base.rglob("*"), key=lambda x: x.stat().st_mtime, reverse=True):
        if f.is_file():
            files.append({
                "path": str(f),
                "name": f.name,
                "source": f.parent.name,
                "size_kb": round(f.stat().st_size / 1024, 2),
                "modified": datetime.fromtimestamp(f.stat().st_mtime).isoformat(),
            })
    return files


def read_report(file_path: str) -> dict | list | str:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Report not found: {file_path}")
    if path.suffix == ".json":
        with open(path) as f:
            return json.load(f)
    with open(path) as f:
        return f.read()
