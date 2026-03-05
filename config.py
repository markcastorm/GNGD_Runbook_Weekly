# config.py
# GNGD - German Natural Gas Data (Weekly) Configuration

import os
from datetime import datetime

# =============================================================================
# DATA SOURCE CONFIGURATION
# =============================================================================

PROVIDER_NAME = 'Federal Network Agency (Bundesnetzagentur)'
DATASET_NAME = 'GNGD'

# URLs for the 2 weekly data sources
SOURCE_URLS = {
    'rlm': 'https://www.bundesnetzagentur.de/DE/Gasversorgung/aktuelle_gasversorgung/_svg/GasverbrauchRLM_woechentlich/Gasverbrauch_RLM_W_2023_2.html?nn=375550',
    'slp': 'https://www.bundesnetzagentur.de/DE/Gasversorgung/aktuelle_gasversorgung/_svg/GasverbrauchSLP_woechentlich/Gasverbrauch_SLP_W_2023.html?nn=375550',
}

# The text of the CSV download link to find on each page
CSV_DOWNLOAD_LINK_TEXT = 'Daten als CSV-Datei herunterladen'

# =============================================================================
# COLUMN MAPPING: Source key -> Master column code
# =============================================================================
# Each weekly CSV has year columns (e.g. 2024, 2025, 2026) and week-number rows.
# We map each source key to its single master column code.

SOURCE_COLUMN_MAP = {
    'rlm': 'GNGD.GASCONSIND.W',
    'slp': 'GNGD.GASCONHOUSE.W',
}

# Master column order (must match existing master CSV exactly)
OUTPUT_COLUMN_CODES = [
    'GNGD.GASCONSIND.W',
    'GNGD.GASCONHOUSE.W',
]

OUTPUT_COLUMN_DESCRIPTIONS = [
    'Gas consumption industry',
    'Gas consumption households and businesses',
]

# Columns in the source CSV to SKIP (not year data)
# These are German text headers for average/min/max reference columns
SKIP_COLUMN_PATTERNS = [
    'Durchschnittlicher',
    'Minimum',
    'Maximum',
]

# =============================================================================
# DATE FORMATS
# =============================================================================

# Weekly date format for master CSV: YYYY-WW (e.g. 2025-06)
WEEKLY_DATE_FORMAT = '{year}-{week:02d}'

# =============================================================================
# TIMESTAMPED FOLDERS CONFIGURATION
# =============================================================================

RUN_TIMESTAMP = datetime.now().strftime('%Y%m%d_%H%M%S')
RUN_DATE = datetime.now().strftime('%Y%m%d')
USE_TIMESTAMPED_FOLDERS = True

# =============================================================================
# DIRECTORY CONFIGURATION
# =============================================================================

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

# Master data file
MASTER_DATA_DIR = os.path.join(PROJECT_ROOT, 'Master_Data')
MASTER_DATA_FILE = os.path.join(MASTER_DATA_DIR, 'Master_GNGD_DATA_WEEKLY.csv')

# Downloads directory (timestamped subfolders)
BASE_DOWNLOADS_DIR = os.path.join(PROJECT_ROOT, 'downloads')
if USE_TIMESTAMPED_FOLDERS:
    DOWNLOADS_DIR = os.path.join(BASE_DOWNLOADS_DIR, RUN_TIMESTAMP)
else:
    DOWNLOADS_DIR = BASE_DOWNLOADS_DIR

# Output directory
BASE_OUTPUT_DIR = os.path.join(PROJECT_ROOT, 'output')
if USE_TIMESTAMPED_FOLDERS:
    OUTPUT_DIR = os.path.join(BASE_OUTPUT_DIR, RUN_TIMESTAMP)
else:
    OUTPUT_DIR = BASE_OUTPUT_DIR

# Latest output directory
LATEST_OUTPUT_DIR = os.path.join(BASE_OUTPUT_DIR, 'latest')

# Log directory
BASE_LOG_DIR = os.path.join(PROJECT_ROOT, 'logs')
if USE_TIMESTAMPED_FOLDERS:
    LOG_DIR = os.path.join(BASE_LOG_DIR, RUN_TIMESTAMP)
else:
    LOG_DIR = BASE_LOG_DIR

# =============================================================================
# FILE NAMING PATTERNS
# =============================================================================

DATA_FILE_PATTERN = 'GNGD_DATA_WEEKLY_{date}.xls'
META_FILE_PATTERN = 'GNGD_META_WEEKLY_{date}.xls'
ZIP_FILE_PATTERN = 'GNGD_WEEKLY_{date}.zip'
LOG_FILE_PATTERN = 'gngd_weekly_{timestamp}.log'

# =============================================================================
# BROWSER CONFIGURATION
# =============================================================================

USE_BROWSER = True
HEADLESS_MODE = False

WAIT_TIMEOUT = 30
PAGE_LOAD_DELAY = 5
DOWNLOAD_WAIT_TIMEOUT = 30

# =============================================================================
# HTTP / SCRAPER CONFIGURATION
# =============================================================================

REQUEST_TIMEOUT = 30
MAX_RETRIES = 3
RETRY_DELAY = 5.0

# =============================================================================
# LOGGING CONFIGURATION
# =============================================================================

DEBUG_MODE = True
LOG_LEVEL = 'DEBUG' if DEBUG_MODE else 'INFO'
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
LOG_DATE_FORMAT = '%Y-%m-%d %H:%M:%S'
LOG_TO_CONSOLE = True
LOG_TO_FILE = True

# =============================================================================
# META FILE CONFIGURATION
# =============================================================================
# Weekly META has 18 columns (includes WEEKLY_FRQ_ENDDATE that daily doesn't)

META_COLUMNS = [
    'CODE', 'CODE_MNEMONIC', 'DESCRIPTION', 'FREQUENCY', 'WEEKLY_FRQ_ENDDATE',
    'MULTIPLIER', 'AGGREGATION_TYPE', 'UNIT_TYPE', 'DATA_TYPE', 'DATA_UNIT',
    'SEASONALLY_ADJUSTED', 'ANNUALIZED', 'PROVIDER_MEASURE_URL',
    'PROVIDER', 'SOURCE', 'SOURCE_DESCRIPTION', 'COUNTRY', 'DATASET',
]

_RLM_PROVIDER_URL = 'https://www.bundesnetzagentur.de/DE/Fachthemen/ElektrizitaetundGas/Versorgungssicherheit/aktuelle_gasversorgung_/_svg/GasverbrauchRLM_woechentlich/Gasverbrauch_RLM_W.html?nn=1059464'
_SLP_PROVIDER_URL = 'https://www.bundesnetzagentur.de/DE/Fachthemen/ElektrizitaetundGas/Versorgungssicherheit/aktuelle_gasversorgung_/_svg/GasverbrauchSLP_woechentlich/Gasverbrauch_SLP_W.html?nn=1059464'

META_ROWS = [
    {
        'CODE': 'GNGD.GASCONSIND.W',
        'CODE_MNEMONIC': 'GNGD.GASCONSIND',
        'DESCRIPTION': 'Gas consumption industry',
        'FREQUENCY': 'W',
        'WEEKLY_FRQ_ENDDATE': 'W4',
        'MULTIPLIER': 0,
        'AGGREGATION_TYPE': 'AVERAGE',
        'UNIT_TYPE': 'FLOW',
        'DATA_TYPE': 'UNITS',
        'DATA_UNIT': 'GWh per day',
        'SEASONALLY_ADJUSTED': 'NSA',
        'ANNUALIZED': 'False',
        'PROVIDER_MEASURE_URL': _RLM_PROVIDER_URL,
        'PROVIDER': 'AfricaAI',
        'SOURCE': 'FNA',
        'SOURCE_DESCRIPTION': 'Federal Network Agency',
        'COUNTRY': 'DEU',
        'DATASET': 'GNGD',
    },
    {
        'CODE': 'GNGD.GASCONHOUSE.W',
        'CODE_MNEMONIC': 'GNGD.GASCONHOUSE',
        'DESCRIPTION': 'Gas consumption households and businesses',
        'FREQUENCY': 'W',
        'WEEKLY_FRQ_ENDDATE': 'W4',
        'MULTIPLIER': 0,
        'AGGREGATION_TYPE': 'AVERAGE',
        'UNIT_TYPE': 'FLOW',
        'DATA_TYPE': 'UNITS',
        'DATA_UNIT': 'GWh per day',
        'SEASONALLY_ADJUSTED': 'NSA',
        'ANNUALIZED': 'False',
        'PROVIDER_MEASURE_URL': _SLP_PROVIDER_URL,
        'PROVIDER': 'AfricaAI',
        'SOURCE': 'FNA',
        'SOURCE_DESCRIPTION': 'Federal Network Agency',
        'COUNTRY': 'DEU',
        'DATASET': 'GNGD',
    },
]

# =============================================================================
# ERROR HANDLING
# =============================================================================

CONTINUE_ON_ERROR = True
