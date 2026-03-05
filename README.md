# GNGD Weekly Runbook

Automated data pipeline for collecting **weekly** German natural gas consumption data (industry and households) from the Federal Network Agency (Bundesnetzagentur).

## Data Sources

| Source | URL | Column |
|--------|-----|--------|
| Gas Consumption RLM (Industry) | [GasverbrauchRLM](https://www.bundesnetzagentur.de/DE/Gasversorgung/aktuelle_gasversorgung/_svg/GasverbrauchRLM_woechentlich/Gasverbrauch_RLM_W_2023_2.html?nn=375550) | GNGD.GASCONSIND.W |
| Gas Consumption SLP (Households) | [GasverbrauchSLP](https://www.bundesnetzagentur.de/DE/Gasversorgung/aktuelle_gasversorgung/_svg/GasverbrauchSLP_woechentlich/Gasverbrauch_SLP_W_2023.html?nn=375550) | GNGD.GASCONHOUSE.W |

**Total: 2 timeseries columns** | Unit: GWh per day | Frequency: Weekly (YYYY-WW)

## Pipeline

```
python orchestrator.py
```

4-step pipeline:
1. **Fetch** - Selenium browser navigates to 2 URLs, clicks "Daten als CSV-Datei herunterladen" to download CSVs
2. **Parse** - Pivoted CSVs (years as columns, week numbers as rows) are unpivoted into YYYY-WW keyed data
3. **Update Master** - New weeks appended to master CSV (forward-only, never overwrites existing data)
4. **Generate Output** - XLS DATA, XLS META, and ZIP files created

## CSV Format

The weekly CSVs have a **pivoted** structure unlike the daily CSVs:

```
          .;2025;2026;2024;Durchschnittlicher...;Minimum...;Maximum...
1;1708;1760;1551;1877;1725;2257
2;1977;2352;2251;2074;1927;2317
```

- Rows = week numbers (1-52)
- Columns = years (2024, 2025, 2026, etc.) + avg/min/max reference columns (dropped)
- The parser identifies year columns dynamically and pivots to YYYY-WW format

## Project Structure

```
GNGD_Runbook_Weekly/
  config.py           - Configuration (URLs, column mappings, META rows, paths)
  logger_setup.py     - Dual file + console logging
  scraper.py          - Selenium-based CSV downloader
  parser.py           - Pivoted CSV parsing, week-key mapping, master update
  file_generator.py   - XLS DATA/META/ZIP generation
  orchestrator.py     - Main entry point (4-step pipeline)
  requirements.txt    - Python dependencies
  Master_Data/
    Master_GNGD_DATA_WEEKLY.csv   - Cumulative master (2-row header + data)
  output/
    {timestamp}/       - Timestamped output per run
    latest/            - Always contains most recent output
  downloads/
    {timestamp}/       - Raw downloaded CSVs per run
  logs/
    {timestamp}/       - Log files per run
```

## Output Files

| File | Description |
|------|-------------|
| `GNGD_DATA_WEEKLY_{date}.xls` | Data file (2-row header + all data rows, 3 columns) |
| `GNGD_META_WEEKLY_{date}.xls` | Metadata file (18 columns incl. WEEKLY_FRQ_ENDDATE, 2 timeseries rows) |
| `GNGD_WEEKLY_{date}.zip` | ZIP containing both XLS files |

## Requirements

```
pip install -r requirements.txt
```

- Python 3.8+
- Google Chrome (for Selenium)
- `undetected-chromedriver`, `selenium`, `xlwt`, `requests`, `beautifulsoup4`

## Master Update Rules

- Only weeks **after** the last week in the master are added
- Only weeks with **both** columns (RLM and SLP) having data are added
- Existing data is never modified or overwritten
