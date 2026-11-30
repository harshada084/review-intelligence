# AI Customer Review Intelligence

Turns customer review text into complaint categories and priority actions.

![Dashboard](docs/dashboard.png)

## Business question
What are customers complaining about, and what should the company look at first?

## How it works
1. `prepare_data.py` joins reviews with order data and takes a repeatable sample of 600 commented reviews.
2. `make_label_sheet.py` creates a sheet of 100 reviews for hand labelling.
3. `classify.py` asks Gemini to place each review (in Portuguese) into one of 7 categories.
4. `evaluate.py` compares the AI with the hand labels.
5. `analyse.py` answers business questions with SQL (DuckDB) and exports dashboard data.
6. A Power BI dashboard shows the results.

**Tools:** Python, SQL, DuckDB, Gemini API, Power BI

## Accuracy
| Measure | Result |
|---|---|
| AI agreed with hand labels | 80/100 |
| Baseline (always guess "positive") | 60/100 |
| Agreement on non-positive reviews | 22/40 |
| After merging `quality` and `wrong_or_damaged` into `product_issue` | 88/100 |

The merge was decided after seeing the results, so 80/100 is the original score.

## Findings (600 commented reviews)
234 reviews (39%) were complaints.

| Problem | Complaints | Rated 1-2 stars |
|---|---|---|
| Product issue | 113 | 65 |
| Not received | 63 | 47 |
| Late delivery | 30 | 18 |
| Service or refund | 28 | 23 |

Complaint rate was 81.6% for late orders (40 of 49) and 32.5% for on-time orders (170 of 523).

## Recommendations
1. Check listing accuracy, packaging and seller quality.
2. Investigate tracking and missing items.
3. Flag orders at risk of missing the estimated date.
4. Track response and resolution time for service and refund cases.

## Limitations
- Results describe a sample of commented reviews, not all customers
- One labeller, using machine-translated text
- Categories come from AI and contain errors; service/refund was especially weak (1 of 4 AI picks matched)
- Late orders and product categories have small samples
- A link between lateness and complaints does not prove cause
- Product category uses only the first item in each order
- Some comments have no meaningful text, such as a single full stop

## Data
[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

## Run (Windows)
Put the CSV files in `data/raw/` and create a `.env` file containing `GEMINI_API_KEY=your_key`.
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python src/prepare_data.py
python src/make_label_sheet.py
python src/classify.py
python src/evaluate.py
python src/analyse.py
```
`evaluate.py` needs hand labels in `data/labels/my_labels.csv`. AI results may differ between runs.
