"""Expand the published three-wave archive into a browser replay bundle."""
import argparse
import gzip
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

HERE = Path(__file__).resolve().parent
AUDIT = HERE.parent / "audit" / "three_waves"


def unpack(source, summaries, output):
    summary = json.loads(summaries.read_text(encoding="utf-8"))["wave3_final_11seats"]
    temp = None
    count = 0
    try:
        with (
            gzip.open(source, "rt", encoding="utf-8") as archive,
            NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=output.parent, delete=False
            ) as bundle,
        ):
            temp = Path(bundle.name)
            bundle.write('window.TOURNAMENT_BUNDLE = {"summary":')
            json.dump(summary, bundle, ensure_ascii=False, separators=(",", ":"))
            bundle.write(',"featured_matches":[')
            for line_no, line in enumerate(archive, start=1):
                if not line.strip():
                    continue
                match = json.loads(line)
                if not isinstance(match, dict) or not match.get("match_id") or not match.get("frames"):
                    raise ValueError(f"Missing match_id or frames at archive line {line_no}")
                if count:
                    bundle.write(",")
                # Preserve the archived JSON bytes without re-encoding frame data.
                bundle.write(line.strip())
                count += 1
            if not count:
                raise ValueError("The published replay archive is empty")
            bundle.write("]};\n")
        temp.replace(output)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE / "demo_bundle_full.js")
    args = parser.parse_args()
    output = args.output.resolve()
    count = unpack(AUDIT / "all_unique_matches.jsonl.gz", AUDIT / "all_waves_summary.json", output)
    print(f"Wrote {count} unique matches into {output}")


if __name__ == "__main__":
    main()
