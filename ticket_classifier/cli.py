from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Iterable

from .classifier import TicketClassifier


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def read_jsonl(path: Path) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                value = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON on line {line_number}: {exc}") from exc
            if not isinstance(value, dict):
                raise ValueError(f"JSONL line {line_number} must be an object")
            rows.append({str(key): "" if val is None else str(val) for key, val in value.items()})
    return rows


def classify_rows(
    rows: Iterable[dict[str, str]],
    subject_field: str,
    body_field: str,
    tier_field: str | None,
) -> list[dict[str, str]]:
    classifier = TicketClassifier()
    output: list[dict[str, str]] = []

    for row in rows:
        result = classifier.classify(
            row.get(subject_field),
            row.get(body_field),
            row.get(tier_field) if tier_field else None,
        )
        output.append(
            {
                **row,
                "category": result.category,
                "priority": result.priority,
                "confidence": f"{result.confidence:.2f}",
                "matched_keywords": ", ".join(result.matched_keywords),
                "reason": result.reason,
            }
        )

    return output


def write_csv(rows: list[dict[str, str]], path: Path | None) -> None:
    if not rows:
        return
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)

    if path:
        handle = path.open("w", newline="", encoding="utf-8")
    else:
        import sys

        handle = sys.stdout

    with handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_jsonl(rows: list[dict[str, str]], path: Path | None, pretty: bool) -> None:
    lines = [
        json.dumps(row, ensure_ascii=False, indent=2 if pretty else None)
        for row in rows
    ]
    content = "\n".join(lines) + ("\n" if lines else "")
    if path:
        path.write_text(content, encoding="utf-8")
    else:
        print(content, end="")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Classify support tickets by category and priority.")
    parser.add_argument("input", type=Path, help="Input CSV or JSONL file")
    parser.add_argument("--output", type=Path, help="Output file path. Defaults to stdout.")
    parser.add_argument("--format", choices=["csv", "jsonl"], default="csv", help="Output format")
    parser.add_argument("--subject-field", default="subject", help="Input field containing ticket subject")
    parser.add_argument("--body-field", default="body", help="Input field containing ticket body")
    parser.add_argument("--tier-field", default="customer_tier", help="Input field containing customer tier")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON output")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    suffix = args.input.suffix.casefold()
    if suffix == ".jsonl":
        rows = read_jsonl(args.input)
    else:
        rows = read_csv(args.input)

    classified = classify_rows(
        rows,
        subject_field=args.subject_field,
        body_field=args.body_field,
        tier_field=args.tier_field,
    )

    if args.format == "jsonl":
        write_jsonl(classified, args.output, pretty=args.pretty)
    else:
        write_csv(classified, args.output)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
