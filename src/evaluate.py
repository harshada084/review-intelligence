
import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LABELS = ROOT / "data" / "labels" / "my_labels.csv"
AI = ROOT / "data" / "processed" / "classified_reviews.csv"
MISMATCHES = ROOT / "data" / "labels" / "mismatches.csv"
VALID = ["not_received", "late_delivery", "wrong_or_damaged", "quality",
         "service_refund", "positive", "other"]


def read_csv(path):
    if not path.exists():
        raise SystemExit(f"File not found: {path}")
    with open(path, encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def main():
    labels = read_csv(LABELS)
    ai = {row["review_id"]: row for row in read_csv(AI)}

    pairs, problems = [], []
    for line, row in enumerate(labels, start=2):  # row 1 is the header
        mine = (row.get("my_category") or "").strip().lower()
        if mine not in VALID:
            problems.append(f"Row {line}: label is blank or misspelt: '{mine}'")
        elif row.get("review_id") not in ai:
            problems.append(f"Row {line}: review_id not found in AI results")
        else:
            pairs.append((mine, ai[row["review_id"]], row))

    if problems:
        print("Fix these first:\n  " + "\n  ".join(problems[:20]))
        raise SystemExit(f"{len(problems)} problem row(s). No score calculated.")
    if not pairs:
        raise SystemExit("No labelled reviews found.")

    total = len(pairs)
    correct = sum(mine == result["ai_category"] for mine, result, _ in pairs)
    my_counts = Counter(mine for mine, _, _ in pairs)
    ai_counts = Counter(result["ai_category"] for _, result, _ in pairs)
    hits = Counter(m for m, result, _ in pairs if m == result["ai_category"])
    common, common_count = my_counts.most_common(1)[0]

    print(f"Reviews compared: {total}")
    print(f"AI agrees with my labels: {correct}/{total} ({correct / total:.0%})")
    print(f"Baseline (always guess '{common}'): {common_count / total:.0%}\n")

    # found = share of my labels the AI caught
    # right = share of the AI's picks that matched mine
    print(f"{'category':<18}{'mine':>6}{'AI':>6}{'both':>6}{'found':>8}{'right':>8}")
    for name in VALID:
        found = f"{hits[name] / my_counts[name]:.0%}" if my_counts[name] else "-"
        right = f"{hits[name] / ai_counts[name]:.0%}" if ai_counts[name] else "-"
        print(f"{name:<18}{my_counts[name]:>6}{ai_counts[name]:>6}"
              f"{hits[name]:>6}{found:>8}{right:>8}")

    with open(MISMATCHES, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["review_id", "my_category", "ai_category", "english", "ai_summary"])
        for mine, result, row in pairs:
            if mine != result["ai_category"]:
                writer.writerow([row["review_id"], mine, result["ai_category"],
                                 row.get("english", ""), result["summary"]])
    print(f"\n{total - correct} disagreements saved to {MISMATCHES}")


if __name__ == "__main__":
    main()