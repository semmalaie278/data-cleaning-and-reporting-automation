# DataClean Pro — Data Cleaning & Reporting Automation

A full-stack web application that automatically cleans raw datasets and generates professional analysis reports with interactive visualizations.

## Features

- **Upload** CSV or Excel (.xlsx/.xls) files up to 50 MB
- **Automated Cleaning**: Missing values, duplicates, text standardization, dtype conversion, outlier detection
- **Preprocessing**: Date formatting, normalization, categorical encoding, string trimming
- **Interactive Charts**: Histograms, box plots, bar charts, pie charts, scatter plots, line charts, correlation heatmaps (Plotly)
- **Full Report**: Statistical summary, missing value analysis, dtype summary, key insights
- **Export**: Cleaned CSV, styled Excel, multi-sheet Excel summary, PDF report

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.8+ / Flask |
| Data Processing | Pandas, NumPy, SciPy |
| Visualization | Plotly |
| File I/O | OpenPyXL, XlsxWriter |
| PDF | ReportLab |
| Frontend | Bootstrap 5, Plotly.js, Vanilla JS |

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the app

```bash
python app.py
```

### 3. Open in browser

```
http://localhost:5000
```

## Project Structure

```
├── app.py                  # Flask entry point
├── config.py               # Configuration
├── requirements.txt        # Python dependencies
├── sample_data.csv         # Test file with data quality issues
│
├── core/
│   ├── cleaner.py          # Data cleaning pipeline
│   ├── preprocessor.py     # Data preprocessing
│   ├── reporter.py         # Statistical analysis & insights
│   ├── visualizer.py       # Plotly chart generation
│   └── exporter.py         # CSV / Excel / PDF export
│
├── uploads/                # Temp uploaded files
├── exports/                # Generated exports
│
└── frontend/
    ├── index.html          # SPA shell
    ├── css/styles.css      # Premium dark theme
    └── js/
        ├── main.js         # App controller
        ├── upload.js       # File upload & preview
        ├── cleaning.js     # Cleaning options & API calls
        ├── charts.js       # Plotly chart rendering
        └── report.js       # Report display
```

## Usage

1. **Upload** your CSV or Excel file — see an instant data preview
2. **Configure** which cleaning operations to apply
3. **Review** the cleaned data, interactive charts, and full analysis report
4. **Export** as cleaned CSV, Excel, Excel summary, or PDF report

## Sample Data

A `sample_data.csv` file is included with intentional data quality issues:
- Mixed case names and genders ("male", "MALE", "Male")
- Missing values in salary, join_date, performance, gender
- Duplicate rows
- Outliers in age (200) and salary (-5000)

Use it to quickly test all features.
