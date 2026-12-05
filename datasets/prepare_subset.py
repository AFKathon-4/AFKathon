"""Extract review candidates from locally downloaded public datasets."""

import argparse
import hashlib
import json
from pathlib import Path

METACADEMY_ROOT = "https://github.com/metacademy/metacademy-content"


def mooccubex(path: Path, concepts: set[str], allow_partial_last_line: bool):
    with path.open("rb") as source:
        for line in source:
            if allow_partial_last_line and not line.endswith(b"\n"):
                break
            if not line.strip():
                continue
            row = json.loads(line)
            if concepts.intersection((row["c1"], row["c2"])):
                yield {
                    "c1": row["c1"],
                    "c2": row["c2"],
                    "ground_truth": row["ground_truth"],
                    "text_predict": row["text_predict"],
                    "graph_predict": row["graph_predict"],
                }


def metacademy(path: Path, tags: set[str], revision: str):
    available = {entry.name for entry in (path / "concepts").iterdir() if entry.is_dir()}
    if missing := tags - available:
        raise ValueError(f"Unknown Metacademy tags: {', '.join(sorted(missing))}")
    for tag in sorted(tags):
        folder = path / "concepts" / tag
        dependency_file = folder / "dependencies.txt"
        dependencies = []
        if dependency_file.exists():
            for line in dependency_file.read_text(encoding="utf-8").splitlines():
                if line.startswith("tag:"):
                    dependencies.append(line.removeprefix("tag:").strip())
        yield {
            "tag": tag,
            "source_id": (folder / "id.txt").read_text(encoding="utf-8").strip(),
            "title": (folder / "title.txt").read_text(encoding="utf-8").strip(),
            "dependency_tags": list(dict.fromkeys(dependencies)),
            "source": f"{METACADEMY_ROOT}/tree/{revision}/concepts/{tag}",
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", choices=["metacademy", "mooccubex"])
    parser.add_argument("input", type=Path)
    parser.add_argument("terms", nargs="+")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source", required=True, help="Upstream URL for this input")
    parser.add_argument("--revision", required=True, help="Upstream ref or download identifier")
    parser.add_argument("--partial-last-line", action="store_true", help="Skip an incomplete byte-range record")
    args = parser.parse_args()

    if args.dataset == "metacademy":
        candidates = list(metacademy(args.input, set(args.terms), args.revision))
        license_status = "CC-BY-SA-3.0-US"
        checksum = None
    else:
        candidates = list(mooccubex(args.input, set(args.terms), args.partial_last_line))
        license_status = "GPL-3.0 repository; separate download terms require confirmation"
        with args.input.open("rb") as source:
            checksum = hashlib.file_digest(source, "sha256").hexdigest()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({
        "source": args.source,
        "revision": args.revision,
        "license": license_status,
        "input_sha256": checksum,
        "candidates": candidates,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{args.dataset}: {len(candidates)} candidates")


if __name__ == "__main__":
    main()
