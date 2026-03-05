# parser.py
# Parser for GNGD Weekly - Parse downloaded CSVs and update master data

import os
import logging
import config

logger = logging.getLogger(__name__)


class GNGDParser:
    """Parses Bundesnetzagentur weekly CSV data and updates the master CSV"""

    def __init__(self):
        self.logger = logger

    def parse_csv_file(self, source_key, content):
        """
        Parse a single downloaded weekly CSV file from Bundesnetzagentur.

        CSV format (semicolon-separated, pivoted):
            Row 0: header with year columns
                   e.g. "                    .;2025;2026;2024;Durchschnittlicher...;Minimum...;Maximum..."
            Row 1+: data rows (week number ; value_year1 ; value_year2 ; ...)
                   e.g. "1;1708;1760;1551;1877;1725;2257"

        We need to pivot this: extract (year, week) -> value pairs
        and convert to YYYY-WW format for the master.

        Args:
            source_key: 'rlm' or 'slp'
            content: Raw CSV content string

        Returns:
            dict: {week_key: value} e.g. {'2025-06': 2094, '2026-01': 1760}
                  or None on failure
        """

        self.logger.info(f"Parsing CSV: {source_key}")

        col_code = config.SOURCE_COLUMN_MAP.get(source_key)
        if col_code is None:
            self.logger.error(f"No column mapping for source: {source_key}")
            return None

        try:
            lines = content.strip().split('\n')
            if len(lines) < 2:
                self.logger.error(f"CSV too short ({len(lines)} lines): {source_key}")
                return None

            # Parse header row to identify year columns
            header_parts = [h.strip() for h in lines[0].split(';')]
            self.logger.info(f"  Header columns ({len(header_parts)}): {header_parts}")

            # Identify which columns are year data (numeric year headers)
            # Skip columns matching SKIP_COLUMN_PATTERNS (avg, min, max)
            year_columns = {}  # col_index -> year (int)
            for idx, col_name in enumerate(header_parts):
                if idx == 0:
                    continue  # Skip week-number column

                # Check if this is a skip column (avg/min/max)
                skip = False
                for pattern in config.SKIP_COLUMN_PATTERNS:
                    if pattern in col_name:
                        skip = True
                        break
                if skip:
                    continue

                # Check if column header is a year number
                try:
                    year = int(col_name)
                    year_columns[idx] = year
                    self.logger.info(f"  Found year column: index {idx} -> {year}")
                except ValueError:
                    self.logger.debug(f"  Skipping non-year column: '{col_name}'")

            if not year_columns:
                self.logger.error(f"No year columns found in {source_key} CSV")
                return None

            # Parse data rows: each row is a week number with values per year
            week_values = {}  # {YYYY-WW: value}

            for line_num, line in enumerate(lines[1:], start=2):
                line = line.strip()
                if not line:
                    continue

                parts = line.split(';')
                if len(parts) < 2:
                    continue

                # First column is the week number
                try:
                    week_num = int(parts[0].strip())
                except ValueError:
                    self.logger.debug(f"  Skipping non-numeric week on line {line_num}: '{parts[0]}'")
                    continue

                # Extract values for each year column
                for col_idx, year in year_columns.items():
                    if col_idx >= len(parts):
                        continue

                    value_str = parts[col_idx].strip()
                    if not value_str:
                        continue  # Empty cell — no data for this year/week

                    try:
                        value = int(value_str)
                    except ValueError:
                        try:
                            value = float(value_str)
                        except ValueError:
                            continue

                    # Build YYYY-WW key
                    week_key = config.WEEKLY_DATE_FORMAT.format(year=year, week=week_num)
                    week_values[week_key] = value

            self.logger.info(f"  Extracted {len(week_values)} week entries from {source_key}")
            if week_values:
                keys_sorted = sorted(week_values.keys())
                self.logger.info(f"  Range: {keys_sorted[0]} to {keys_sorted[-1]}")

            return week_values

        except Exception as e:
            self.logger.error(f"Error parsing {source_key}: {e}")
            return None

    def parse_all_files(self, fetched_data):
        """
        Parse all fetched CSV files and merge into a unified week-indexed structure.

        Args:
            fetched_data: dict {source_key: csv_content} from scraper

        Returns:
            dict: {week_key: {col_code: value, ...}} or None on failure
        """

        self.logger.info(f"\n{'='*70}")
        self.logger.info("PARSING CSV FILES")
        self.logger.info(f"{'='*70}")

        merged_data = {}

        for source_key in config.SOURCE_URLS.keys():
            content = fetched_data.get(source_key)
            if content is None:
                self.logger.error(f"No content for: {source_key}")
                return None

            col_code = config.SOURCE_COLUMN_MAP[source_key]
            week_values = self.parse_csv_file(source_key, content)

            if week_values is None:
                return None

            # Merge into unified structure: {week_key: {col_code: value}}
            for week_key, value in week_values.items():
                if week_key not in merged_data:
                    merged_data[week_key] = {}
                merged_data[week_key][col_code] = value

        # Summary
        total_weeks = len(merged_data)
        complete_weeks = sum(
            1 for cols in merged_data.values()
            if len(cols) == len(config.OUTPUT_COLUMN_CODES)
        )

        self.logger.info(f"\nMerged data: {total_weeks} total weeks, {complete_weeks} complete (both columns)")

        return merged_data

    def load_master_data(self):
        """
        Load master CSV file, preserving the 2-row header structure.

        Master format:
            Row 0: ,GNGD.GASCONSIND.W,GNGD.GASCONHOUSE.W,
            Row 1: ,Gas consumption industry,Gas consumption households and businesses,
            Row 2+: YYYY-WW,val,val,

        Returns:
            tuple: (header_lines, data_rows) or (None, None) on failure
        """

        if not os.path.exists(config.MASTER_DATA_FILE):
            self.logger.warning(f"Master file not found: {config.MASTER_DATA_FILE}")
            self.logger.info("Will create new master file")
            header1 = ',' + ','.join(config.OUTPUT_COLUMN_CODES) + ','
            header2 = ',' + ','.join(config.OUTPUT_COLUMN_DESCRIPTIONS) + ','
            return [header1, header2], []

        try:
            with open(config.MASTER_DATA_FILE, 'r', encoding='utf-8') as f:
                lines = f.readlines()

            if len(lines) < 2:
                self.logger.error("Master file has fewer than 2 header lines")
                return None, None

            # First 2 lines are headers
            header_lines = [lines[0].rstrip('\n'), lines[1].rstrip('\n')]

            # Remaining lines are data
            data_rows = []
            for line in lines[2:]:
                line = line.strip()
                if not line:
                    continue
                # Split but handle trailing comma (master has trailing comma)
                parts = line.split(',')
                # Remove trailing empty element from trailing comma
                if parts and parts[-1] == '':
                    parts = parts[:-1]
                data_rows.append(parts)

            self.logger.info(f"Loaded master data: {len(data_rows)} rows")
            if data_rows:
                self.logger.info(f"  Week range: {data_rows[0][0]} to {data_rows[-1][0]}")

            return header_lines, data_rows

        except Exception as e:
            self.logger.error(f"Error loading master data: {e}")
            return None, None

    def save_master_data(self, header_lines, data_rows):
        """
        Save master CSV file with the 2-row header structure.
        Preserves trailing comma to match existing master format.

        Args:
            header_lines: [header_line1, header_line2]
            data_rows: list of [week_key, val1, val2]
        """

        try:
            os.makedirs(os.path.dirname(config.MASTER_DATA_FILE), exist_ok=True)

            with open(config.MASTER_DATA_FILE, 'w', encoding='utf-8', newline='') as f:
                f.write(header_lines[0] + '\n')
                f.write(header_lines[1] + '\n')

                for row in data_rows:
                    # Trailing comma to match existing master format
                    f.write(','.join(str(v) for v in row) + ',\n')

            self.logger.info(f"Saved master data: {len(data_rows)} rows")

        except Exception as e:
            self.logger.error(f"Error saving master data: {e}")

    def update_master(self, parsed_data):
        """
        Update master CSV with new data from parsed CSV files.
        Only adds weeks AFTER the last week in the master (forward-only).
        Never adds old/historical weeks backwards. Never overwrites existing data.

        Args:
            parsed_data: dict {week_key: {col_code: value, ...}} from parse_all_files

        Returns:
            tuple: (header_lines, data_rows) with updated data, or (None, None) on failure
        """

        self.logger.info(f"\n{'='*70}")
        self.logger.info("UPDATING MASTER DATA")
        self.logger.info(f"{'='*70}")

        # Load existing master
        header_lines, data_rows = self.load_master_data()
        if header_lines is None:
            return None, None

        # Find the last week key in the master (cutoff for new data)
        if data_rows:
            last_master_week = max(row[0] for row in data_rows)
        else:
            last_master_week = ''

        self.logger.info(f"Existing rows in master: {len(data_rows)}")
        self.logger.info(f"Last week in master: {last_master_week}")

        # Only add weeks AFTER the last master week (forward-only)
        # Only add weeks where BOTH columns have data (complete rows)
        new_rows = []
        skipped_old = 0
        skipped_incomplete = 0

        for week_key in sorted(parsed_data.keys()):
            if week_key <= last_master_week:
                skipped_old += 1
                continue

            cols = parsed_data[week_key]

            # Only add if both columns have data
            if len(cols) < len(config.OUTPUT_COLUMN_CODES):
                skipped_incomplete += 1
                continue

            # Build row in correct column order
            row = [week_key]
            for col_code in config.OUTPUT_COLUMN_CODES:
                value = cols.get(col_code, '')
                row.append(str(value) if value != '' else '')

            new_rows.append(row)

        if skipped_old > 0:
            self.logger.info(f"Skipped {skipped_old} weeks at or before {last_master_week}")
        if skipped_incomplete > 0:
            self.logger.info(f"Skipped {skipped_incomplete} weeks with incomplete data")
        self.logger.info(f"New weeks to add: {len(new_rows)}")

        if new_rows:
            # Append new rows (already sorted, all after last master date)
            data_rows = data_rows + new_rows

            self.logger.info(f"First new week: {new_rows[0][0]}")
            self.logger.info(f"Last new week: {new_rows[-1][0]}")
        else:
            self.logger.info("No new weeks to add - master is up to date")

        # Summary
        self.logger.info(f"\n{'='*70}")
        self.logger.info("SUMMARY")
        self.logger.info(f"{'='*70}")
        self.logger.info(f"New rows added: {len(new_rows)}")
        self.logger.info(f"Total rows in master: {len(data_rows)}")
        self.logger.info(f"{'='*70}\n")

        # Save updated master
        self.save_master_data(header_lines, data_rows)

        return header_lines, data_rows


def main():
    """Test the parser with a sample CSV"""
    from logger_setup import setup_logging

    setup_logging()

    sample_rlm = """                    .;2025;2026;2024;Durchschnittlicher Gasverbrauch 2018-2021;Minimum 2018-2021;Maximum 2018-2021
1;1708;1760;1551;1877;1725;2257
2;1977;2352;2251;2074;1927;2317
3;2310;2059;2161;2028;1937;2125"""

    parser = GNGDParser()
    result = parser.parse_csv_file('rlm', sample_rlm)

    if result:
        print(f"\n[SUCCESS] Parsed {len(result)} week entries:")
        for week_key, value in sorted(result.items()):
            print(f"  {week_key}: {value}")
    else:
        print("\n[FAILED] Could not parse test data")


if __name__ == '__main__':
    main()
