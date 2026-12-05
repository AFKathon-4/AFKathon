"""Build the service catalog from public datasets (no AI generation).

  metacademy  <metacademy-content clone>   → backend/app/knowledge/data/metacademy.json (CC BY-SA 3.0, committed)
  mooccubex   <math.json> [<cs.json> ...]  → datasets/processed/mooccubex.json (license unconfirmed, NOT committed)

Usage (repository root):
  git clone https://github.com/metacademy/metacademy-content.git datasets/raw/metacademy
  git -C datasets/raw/metacademy checkout 2654877392cea3857e9fa91ddf896a4a2f5361c8
  python3 datasets/build_catalog.py metacademy datasets/raw/metacademy --revision 2654877392cea3857e9fa91ddf896a4a2f5361c8

  curl -fL https://lfs.aminer.cn/misc/moocdata/data/mooccube2/prerequisites/math.json -o datasets/raw/mooccubex-math.json
  curl -fL https://lfs.aminer.cn/misc/moocdata/data/mooccube2/prerequisites/cs.json -o datasets/raw/mooccubex-cs.json
  python3 datasets/build_catalog.py mooccubex datasets/raw/mooccubex-math.json datasets/raw/mooccubex-cs.json
"""

import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METACADEMY_URL = "https://github.com/metacademy/metacademy-content"
MOOCCUBEX_URL = "https://github.com/THU-KEG/MOOCCubeX"
PAGES = re.compile(r"pages?\s+(\d+)(?:\s*[-–]\s*(\d+))?", re.IGNORECASE)
DEFAULT_MINUTES = 20


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip() if path.exists() else ""


def records(text: str) -> list[dict[str, list[str]]]:
    """Metacademy's 'key: value' blocks separated by blank lines (keys may repeat)."""
    out = []
    for block in re.split(r"\n\s*\n", text):
        item: dict[str, list[str]] = {}
        for line in block.splitlines():
            if line.startswith("#") or ":" not in line:
                continue
            key, value = line.split(":", 1)
            item.setdefault(key.strip(), []).append(value.strip())
        if item:
            out.append(item)
    return out


def bullets(text: str) -> list[str]:
    return [re.sub(r"\"([^\"]+)\":\S+", r"\1", line[1:].strip()) for line in text.splitlines() if line.startswith("*")]


def minutes_from(resources: list[dict]) -> tuple[int, str]:
    """Estimate from the page count of the shortest core textbook section (≈4 min/page, 10–60 min)."""
    best = None
    for r in resources:
        if not r["core"]:
            continue
        for loc in r["locations"]:
            for m in PAGES.finditer(loc):
                pages = (int(m.group(2)) - int(m.group(1)) + 1) if m.group(2) else 1
                if pages > 0 and (best is None or pages < best[0]):
                    best = (pages, f"{r['title']} {loc}")
    if best is None:
        return DEFAULT_MINUTES, "default"
    return max(10, min(60, round(best[0] * 4 / 5) * 5)), f"{best[0]} pages: {best[1]}"


def metacademy(path: Path, revision: str) -> dict:
    catalog = {r["key"][0]: r for r in records(read(path / "resources.txt")) if "key" in r}
    concepts = []
    for folder in sorted((path / "concepts").iterdir()):
        if not folder.is_dir() or folder.name == "ANNOTATED_EXAMPLE":
            continue
        deps = []
        for rec in records(read(folder / "dependencies.txt")):
            if "tag" in rec:
                tag = rec["tag"][0].replace("-", "_")
                if tag not in [d["tag"] for d in deps]:
                    deps.append({"tag": tag, "reason": " ".join(rec.get("reason", []))})
        resources = []
        for rec in records(read(folder / "resources.txt")):
            key = rec.get("source", [""])[0]
            meta = catalog.get(key, {})
            resources.append({
                "source": key,
                "title": meta.get("title", [key])[0],
                "url": meta.get("url", [""])[0],
                "locations": rec.get("location", []),
                "core": rec.get("core", ["0"])[0] == "1",
                "free": meta.get("free", ["0"])[0] == "1",
            })
        minutes, basis = minutes_from(resources)
        concepts.append({
            "tag": folder.name,
            "title": read(folder / "title.txt") or folder.name.replace("_", " "),
            "summary": read(folder / "summary.txt"),
            "goals": bullets(read(folder / "goals.txt")),
            "questions": bullets(read(folder / "questions.txt")),
            "dependencies": deps,
            "resources": resources[:6],
            "estimated_minutes": minutes,
            "minutes_basis": basis,
        })
    known = {c["tag"] for c in concepts}
    for c in concepts:  # drop dependencies on tags that have no concept folder
        c["dependencies"] = [d for d in c["dependencies"] if d["tag"] in known]
    return {
        "dataset": "metacademy",
        "source": METACADEMY_URL,
        "revision": revision,
        "license": "CC BY-SA 3.0 (https://creativecommons.org/licenses/by-sa/3.0/)",
        "attribution": "Content from Metacademy (metacademy.org) contributors, adapted (fields extracted, not modified).",
        "concepts": concepts,
    }


def mooccubex(paths: list[Path]) -> dict:
    """Keep only human-annotated positive pairs (ground_truth == 1). Direction: c1 is a prerequisite of c2."""
    pairs, digests = {}, {}
    for p in paths:
        domain = p.stem.split("-")[-1]
        digests[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
        with p.open(encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                row = json.loads(line)
                if int(row.get("ground_truth", 0)) != 1:
                    continue
                a, b = row["c1"].strip(), row["c2"].strip()
                if a and b and a != b:
                    pairs[(a, b)] = domain
    return {
        "dataset": "mooccubex",
        "source": MOOCCUBEX_URL,
        "license": "GPL-3.0 repository; separate download terms unconfirmed — do not redistribute",
        "input_sha256": digests,
        "pairs": [{"prerequisite": a, "concept": b, "domain": d} for (a, b), d in sorted(pairs.items())],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dataset", choices=["metacademy", "mooccubex"])
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--revision", default="unknown")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.dataset == "metacademy":
        data = metacademy(args.inputs[0], args.revision)
        out = args.output or ROOT / "backend/app/knowledge/data/metacademy.json"
        count = len(data["concepts"])
    else:
        data = mooccubex(args.inputs)
        out = args.output or ROOT / "datasets/processed/mooccubex.json"
        count = len(data["pairs"])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{args.dataset}: {count} records → {out}")


if __name__ == "__main__":
    main()
