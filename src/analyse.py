
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
INPUT = ROOT / "data" / "processed" / "classified_reviews.csv"
OUTPUT = ROOT / "data" / "processed" / "dashboard_data.csv"

# One clean table that every question below uses
PREPARE = """
CREATE TABLE reviews AS
SELECT
    review_id,
    CAST(review_score AS INTEGER) AS review_score,
    coalesce(nullif(category, ''), 'unknown') AS product_category,
    order_status,
    CASE
        WHEN order_status <> 'delivered' OR coalesce(is_late, '') = '' THEN 'Unknown'
        WHEN lower(is_late) = 'true' THEN 'Late'
        ELSE 'On time'
    END AS delivery,
    ai_category,
    -- two overlapping categories merged (decided after the accuracy test)
    CASE WHEN ai_category IN ('quality', 'wrong_or_damaged') THEN 'product_issue'
         ELSE ai_category END AS issue_group,
    summary
FROM source
"""

# a complaint is anything except 'positive' and 'other'
QUESTIONS = {
    "1. Which problems are most common, and how badly are they rated?": """
        SELECT issue_group,
               COUNT(*) AS complaints,
               ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS percent_of_complaints,
               ROUND(AVG(review_score), 2) AS avg_stars,
               COUNT(*) FILTER (WHERE review_score <= 2) AS low_ratings
        FROM reviews
        WHERE issue_group NOT IN ('positive', 'other')
        GROUP BY issue_group
        ORDER BY complaints DESC
    """,
    "2. Do late orders get more complaints?": """
        SELECT delivery,
               COUNT(*) AS reviews,
               COUNT(*) FILTER (WHERE issue_group NOT IN ('positive', 'other')) AS complaints,
               ROUND(100.0 * COUNT(*) FILTER (WHERE issue_group NOT IN ('positive', 'other'))
                     / COUNT(*), 1) AS complaint_percent,
               ROUND(AVG(review_score), 2) AS avg_stars
        FROM reviews
        GROUP BY delivery
        ORDER BY delivery
    """,
    "3. Which product categories have the highest complaint rate? (15+ reviews)": """
        SELECT product_category,
               COUNT(*) AS reviews,
               COUNT(*) FILTER (WHERE issue_group NOT IN ('positive', 'other')) AS complaints,
               ROUND(100.0 * COUNT(*) FILTER (WHERE issue_group NOT IN ('positive', 'other'))
                     / COUNT(*), 1) AS complaint_percent
        FROM reviews
        GROUP BY product_category
        HAVING COUNT(*) >= 15
        ORDER BY complaint_percent DESC, reviews DESC
        LIMIT 8
    """,
}


def main():
    if not INPUT.exists():
        raise SystemExit("Run src/classify.py first.")

    con = duckdb.connect()
    path = str(INPUT).replace("'", "''")
    con.execute(f"CREATE VIEW source AS SELECT * FROM read_csv('{path}', "
                "header=true, all_varchar=true, delim=',', quote='\"', escape='\"')")
    con.execute(PREPARE)

    print(f"Reviews analysed: {con.execute('SELECT COUNT(*) FROM reviews').fetchone()[0]}")
    for title, query in QUESTIONS.items():
        print(f"\n{title}")
        result = con.execute(query)
        header = [d[0] for d in result.description]
        rows = [[str(v) for v in row] for row in result.fetchall()]
        widths = [max(len(r[i]) for r in [header] + rows) for i in range(len(header))]
        for row in [header] + rows:
            print("  ".join(value.ljust(width) for value, width in zip(row, widths)))

    target = str(OUTPUT).replace("'", "''")
    con.execute(f"COPY reviews TO '{target}' (HEADER, DELIMITER ',')")
    print(f"\nDashboard data saved to {OUTPUT}")


if __name__ == "__main__":
    main()