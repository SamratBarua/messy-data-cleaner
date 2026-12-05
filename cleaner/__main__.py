"""Command line: python -m cleaner INPUT.csv --schema SCHEMA.json --out OUTDIR"""
import argparse
import sys

from .pipeline import run


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="cleaner", description="Clean a messy CSV and write a data-quality report.")
    p.add_argument("input", help="CSV file to clean")
    p.add_argument("--schema", required=True, help="JSON file mapping columns to rule types")
    p.add_argument("--out", default="output", help="folder for clean.csv, needs_review.csv, quality_report.md")
    args = p.parse_args(argv)
    res = run(args.input, args.schema, args.out)
    print(f"Read {res.rows_in} rows -> {len(res.clean_rows)} clean, {len(res.review_rows)} to review, "
          f"{res.exact_duplicates + res.key_duplicates} duplicates removed.")
    print(f"Wrote {args.out}/clean.csv, needs_review.csv, quality_report.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
