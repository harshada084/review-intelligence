 
import csv
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUTPUT = ROOT / "data" / "processed" / "sample_reviews.csv"
SAMPLE_SIZE = 600

FILES = {
    "reviews": "olist_order_reviews_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "items": "olist_order_items_dataset.csv",
    "products": "olist_products_dataset.csv",
    "translation": "product_category_name_translation.csv",
}

QUERY = """
WITH commented AS (
    -- keep reviews that have written text, one row per review_id
    SELECT review_id, order_id, review_score,
           trim(review_comment_message) AS comment
    FROM reviews
    WHERE regexp_matches(review_comment_message, '\\S')
    QUALIFY row_number() OVER (PARTITION BY review_id ORDER BY order_id) = 1
),
first_item AS (
    -- an order can have many items; use the first one for the category
    SELECT order_id, product_id FROM items WHERE order_item_id = 1
)
SELECT
    c.review_id,
    c.order_id,
    c.review_score,
    t.product_category_name_english AS category,
    o.order_status,
    CAST(o.order_delivered_customer_date AS DATE)
        > CAST(o.order_estimated_delivery_date AS DATE) AS is_late,
    c.comment
FROM commented c
JOIN orders o ON c.order_id = o.order_id
LEFT JOIN first_item f ON c.order_id = f.order_id
LEFT JOIN products p ON f.product_id = p.product_id
LEFT JOIN translation t ON p.product_category_name = t.product_category_name
-- hash gives a mixed-up but repeatable order: same sample every run
ORDER BY hash(c.review_id)
"""


def main():
    missing = [f for f in FILES.values() if not (RAW / f).exists()]
    if missing:
        raise SystemExit("Missing files in data/raw:\n  " + "\n  ".join(missing))

    con = duckdb.connect()  # temporary database in memory
    for name, filename in FILES.items():
        path = str(RAW / filename).replace("'", "''")
        con.execute(f"CREATE VIEW {name} AS SELECT * FROM read_csv_auto('{path}', header=true)")

    total = con.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
    result = con.execute(QUERY)
    columns = [d[0] for d in result.description]
    rows = result.fetchall()
    sample = rows[:SAMPLE_SIZE]

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    # utf-8-sig lets Excel show Portuguese letters correctly
    with open(OUTPUT, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(columns)
        writer.writerows(sample)

    print(f"All review rows:        {total:,}")
    print(f"Reviews with comments:  {len(rows):,}")
    print(f"Sample saved:           {len(sample):,}")
    low = sum(r[2] <= 2 for r in sample)
    print(f"Low ratings (1-2) in sample: {low:,}")
    print(f"Saved to {OUTPUT}")


if __name__ == "__main__":
    main()
