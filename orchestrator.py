# orchestrator.py
# Main entry point for GNGD Weekly data collection pipeline.
#
# 4-step pipeline:
#   1. Fetch CSVs from 2 weekly source URLs (RLM + SLP)
#   2. Parse pivoted CSVs (years as columns, weeks as rows), map to column codes
#   3. Update master (incremental, forward-only — only adds new weeks)
#   4. Generate output files (XLS DATA, META, ZIP)

import sys
import logging
import config
from logger_setup import setup_logging
from scraper import GNGDScraper
from parser import GNGDParser
from file_generator import GNGDFileGenerator

logger = logging.getLogger(__name__)


def run():
    """Execute the full GNGD Weekly data collection pipeline."""

    # Initialize logging
    log_filepath = setup_logging()

    logger.info("=" * 70)
    logger.info("GNGD WEEKLY DATA COLLECTION PIPELINE")
    logger.info("=" * 70)
    logger.info(f"Run timestamp: {config.RUN_TIMESTAMP}")
    logger.info(f"Run date: {config.RUN_DATE}")
    logger.info(f"Sources: {list(config.SOURCE_URLS.keys())}")
    logger.info(f"Master file: {config.MASTER_DATA_FILE}")

    # =========================================================================
    # STEP 1: FETCH CSV DATA
    # =========================================================================

    logger.info("\n" + "=" * 70)
    logger.info("STEP 1: FETCHING CSV DATA")
    logger.info("=" * 70)

    scraper = GNGDScraper()
    fetched_data = scraper.fetch_data()

    if fetched_data is None:
        logger.error("PIPELINE FAILED: Could not fetch CSV data")
        return False

    logger.info(f"Step 1 complete: fetched {len(fetched_data)} CSV files")

    # =========================================================================
    # STEP 2: PARSE CSV FILES
    # =========================================================================

    logger.info("\n" + "=" * 70)
    logger.info("STEP 2: PARSING CSV FILES")
    logger.info("=" * 70)

    parser = GNGDParser()
    parsed_data = parser.parse_all_files(fetched_data)

    if parsed_data is None:
        logger.error("PIPELINE FAILED: Could not parse CSV data")
        return False

    logger.info(f"Step 2 complete: parsed {len(parsed_data)} week entries")

    # =========================================================================
    # STEP 3: UPDATE MASTER DATA
    # =========================================================================

    logger.info("\n" + "=" * 70)
    logger.info("STEP 3: UPDATING MASTER DATA")
    logger.info("=" * 70)

    header_lines, data_rows = parser.update_master(parsed_data)

    if header_lines is None:
        logger.error("PIPELINE FAILED: Could not update master data")
        return False

    logger.info(f"Step 3 complete: master has {len(data_rows)} rows")

    # =========================================================================
    # STEP 4: GENERATE OUTPUT FILES
    # =========================================================================

    logger.info("\n" + "=" * 70)
    logger.info("STEP 4: GENERATING OUTPUT FILES")
    logger.info("=" * 70)

    generator = GNGDFileGenerator()
    output_files = generator.generate_files(header_lines, data_rows)

    if output_files is None:
        logger.error("PIPELINE FAILED: Could not generate output files")
        return False

    logger.info(f"Step 4 complete: generated {len(output_files)} files")

    # =========================================================================
    # PIPELINE COMPLETE
    # =========================================================================

    logger.info("\n" + "=" * 70)
    logger.info("PIPELINE COMPLETE - SUCCESS")
    logger.info("=" * 70)
    logger.info(f"Master: {config.MASTER_DATA_FILE}")
    logger.info(f"Output: {config.OUTPUT_DIR}")
    logger.info(f"Latest: {config.LATEST_OUTPUT_DIR}")
    logger.info(f"Log: {log_filepath}")

    for file_type, filepath in output_files.items():
        if filepath:
            logger.info(f"  {file_type}: {filepath}")

    return True


if __name__ == '__main__':
    success = run()
    sys.exit(0 if success else 1)
