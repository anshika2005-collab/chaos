# Kirana10 Analytics Challenge 2026: Round 1

Analysis of Kirana10, a 10-minute grocery app, for the Hack4Hack Analytics Challenge 2026. It covers orders, margin, retention, delivery, refunds, app conversion, the FEST50 campaign and marketing from 1 April to 30 November 2026.

- **Team name:** chaos


## Part A answers

All months and dates are in IST.

| Q | Question | Answer |
|---|---|---|
| A1 | Clean delivered orders | 473,660 |
| A2 | October 2026 net revenue | ₹2,44,41,777 |
| A3 | Contribution margin per order: September · November | ₹14.47 · −₹69.92 |
| A4 | July cohort size · 30-day repeat rate | 7,297 · 71.50% |
| A5 | 30-day repeat rate: late · on-time first order | 58.52% · 71.75% |
| A6 | Store · first week with late share above 25% | B03 · 2026-09-07 |
| A7 | Rider IDs · accounts · amount refunded | RD1598, RD8567, RD9255, RD6214 · 123 · ₹20,30,496 |
| A8 | Conversion v4.9 · v5.0 · within-city difference · verdict | 10.227% · 7.731% · +0.736 pp · better |
| A9 | FEST50 orders by existing customers · average GMV Aug–Sep · Oct–Nov | 67.31% · ₹419.95 · ₹386.36 |
| A10 | CAC, October: Google · Meta · Referral · Influencer | ₹224.82 · ₹181.06 · ₹115.74 · ₹3,711.42 |

Cheapest channel: referral. Most expensive: influencer.

## Method

**Cleaning**

- Remove exact duplicate rows.
- Remove QA accounts (IDs starting with `QA`) and the lab store `S000`.
- Express every amount in rupees.
- Use delivered orders unless a question says otherwise.
- Convert UTC timestamps to IST once. Values already marked `+05:30` are not converted again.

**Definitions**

- Net revenue = GMV − discount + delivery fee
- Contribution margin = net revenue − cost of goods (76% of GMV) − rider payout (₹32 + ₹1.50 × delivered minutes) − packaging (₹6) − payment gateway (1.8% of net revenue, UPI and card only) − refunds
- Late delivery: delivered minutes > promised minutes + 5
- CAC = October spend ÷ non-QA accounts that signed up in October through that channel

## Project files

```text
├── part_a_answers.py   Part A answers and margin bridge, from the raw files
├── dashboard.py        Streamlit dashboard
├── data/raw/           The six challenge CSVs (not shared)
├── notebooks/          Cleaned CSVs read by the dashboard (not shared)
└── README.md
```

The dataset is not included, because the challenge rules do not allow sharing it before results are announced.

## Reproduce the answers

Requires Python 3 with pandas 2.0 or later.

```bash
pip install pandas numpy
python part_a_answers.py data/raw
```

`data/raw/` must contain `orders.csv`, `customers.csv`, `refunds.csv`, `stores.csv`, `marketing_spend.csv` and `app_sessions_daily.csv`.

The script writes three files to `outputs/`:

| File | Contents |
|---|---|
| `part_a_answers.csv` | Each answer calculated from the data, beside the value in our report |
| `margin_bridge.csv` | September to November change in margin per order, by cost line |
| `monthly_clean.csv` | Clean delivered orders and GMV by month |

### Two judgement calls

- **Billing units:** store-days where the typical value per item is more than 20 times normal are treated as paise and divided by 100.
- **Refund abuse (A7):** riders with at least 30 orders and a refund rate above both 10% and three times the median are flagged. An account is included if it has at least two refunded orders through those riders and at least 30% of its orders were refunded.

## Run the dashboard

```bash
pip install streamlit pandas numpy plotly
streamlit run dashboard.py
```

The dashboard reads these files from `notebooks/`: `orders_cleaned.csv`, `customers_cleaned.csv`, `refunds_cleaned.csv`, `stores_cleaned.csv`, `app_sessions_daily_cleaned.csv` and `marketing_spend_cleaned.csv`.

## Tools

Python, pandas, NumPy, Streamlit and Plotly.
