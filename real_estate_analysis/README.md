# Real Estate Market Analysis — Greater Boston / NH Coast

Automated market analysis pipeline for residential sales in:
**Amesbury · Newburyport · Andover · Winchester · Lynnfield, MA**

Data source: MLS historical sold records (CSV exports)

---

## File Structure

```
real_estate_analysis/
├── config.py            # Paths and market definitions
├── utils.py             # Shared CSV parsing & aggregation helpers
├── generate_charts.py   # All chart generation (EN + CN versions)
├── generate_report.py   # PDF report builder (Chinese)
└── README.md
```

## Requirements

```bash
pip install matplotlib numpy reportlab pillow
```

## Usage

### 1. Update `config.py`
Set `DATA_DIR` to the folder containing your CSV files.

### 2. Generate charts
```bash
python generate_charts.py
```
Produces PNG files in `DATA_DIR`:
- `Amesbury_vs_Newburyport_*.png` (EN + CN)
- `5market_*.png` (EN + CN)

### 3. Generate PDF report
```bash
python generate_report.py
```
Produces `市场分析报告_2026.pdf` in `DATA_DIR`.

---

## CSV Format Expected

Each market CSV should be a standard MLS export with at minimum:

| Column | Description |
|---|---|
| `SETTLED_DATE` | Closing date (MM/DD/YYYY) |
| `SALE_PRICE` | Final sale price |
| `SOLD_PRICE_PER_SQFT` | Price per square foot at sale |
| `MARKET_TIME` | Days on market |
| `SaleToList` | Sale-to-list price ratio (%) |
| `LIST_PRICE` | Original list price |
| `SQUARE_FEET` | Above-grade living area |
| `NO_BEDROOMS` | Bedroom count |
| `STYLE_SF` | Property style (Colonial, Cape, etc.) |

## Charts Generated

| Chart | Description |
|---|---|
| Median Sale Price Trend | Quarterly + annual median, YoY arrows |
| Price per Sqft Trend | Same format — controls for home size mix |
| Days on Market Trend | With 30-day seller's market threshold line |
| Amesbury vs Newburyport | Side-by-side comparison, all 3 metrics |
| 5-Market Comparison | All 5 markets on one chart, YoY table |

All charts generated in both **English** and **Chinese (中文)**.
