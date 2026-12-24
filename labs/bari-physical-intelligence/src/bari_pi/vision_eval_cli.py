"""Command-line interface for reproducible BARI PI detector evaluation."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .vision_eval import evaluate_manifest


MAX_MANIFEST_BYTES = 25 * 1024 * 1024


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bari-pi-eval-vision",
        description="Evaluate exported object detections against normalized ground-truth boxes.",
    )
    parser.add_argument("--input", required=True, type=Path, help="Versioned JSON evaluation manifest")
    parser.add_argument("--output", type=Path, help="Write the JSON report to this path (default: stdout)")
    parser.add_argument("--iou-threshold", type=float, default=0.50, help="One-to-one match threshold (0, 1]")
    parser.add_argument("--minimum-confidence", type=float, default=0.0, help="Exclude predictions below this confidence [0, 1]")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        input_path = args.input.expanduser()
        if not input_path.is_file():
            raise ValueError("input manifest must be an existing regular file")
        size = input_path.stat().st_size
        if size > MAX_MANIFEST_BYTES:
            raise ValueError(f"input manifest exceeds {MAX_MANIFEST_BYTES} bytes")
        document = json.loads(input_path.read_text(encoding="utf-8"))
        report = evaluate_manifest(
            document,
            iou_threshold=args.iou_threshold,
            minimum_confidence=args.minimum_confidence,
        )
        rendered = json.dumps(report.to_dict(), indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.output:
            output_path = args.output.expanduser()
            output_path.write_text(rendered, encoding="utf-8")
        else:
            sys.stdout.write(rendered)
        return 0
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"vision evaluation failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
