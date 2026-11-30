
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "data" / "processed" / "sample_reviews.csv"
SHEET = ROOT / "data" / "labels" / "label_sheet.csv"
HOW_MANY = 100


def main():
    if not SAMPLE.exists():
        raise SystemExit("Run src/prepare_data.py first.")
    # never overwrite labels you have already typed
    if SHEET.exists():
        raise SystemExit(f"{SHEET} already exists, so nothing was changed.")

    with open(SAMPLE, encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))[:HOW_MANY]

    SHEET.parent.mkdir(parents=True, exist_ok=True)
    with open(SHEET, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["no", "review_id", "comment", "english", "my_category"])
        for number, row in enumerate(rows, start=1):
            # keep each comment on one line so it is easy to read
            comment = " ".join(row["comment"].split())
            writer.writerow([number, row["review_id"], comment, "", ""])

    print(f"Created {SHEET} with {len(rows)} reviews")


if __name__ == "__main__":
    main()