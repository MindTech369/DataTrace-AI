# Data

This folder contains the data used to investigate report-count
discrepancies in DataTrace AI.

## Files

- datatrace.db: SQLite database used by the investigation tools.
- olist_orders_dataset.csv: Original CSV used for independent
  reference calculations with Pandas.

## Database tables

### orders

Original order records from the Olist Brazilian E-Commerce dataset.

- 99,441 rows.
- No duplicate or missing order IDs were found in the inspected data.
- Some approval and delivery timestamps are missing.
- Reporting periods use order_purchase_timestamp.

### orders_duplicate_test

A separate synthetic table retained from earlier duplicate testing.

- January 2018 orders with recorded status delivered, plus 10 copies.
- Total rows: 7,079.
- Distinct order IDs: 7,069.
- Extra duplicate rows: 10.

This table must not be used for normal KPI reporting.
The original orders table was not modified to add duplicates.

## Current evaluation fixtures

The current evaluation creates separate temporary in-memory
databases for scenarios 3 and 8:

- Scenario 3: 7,079 rows, 7,069 distinct IDs, 10 extra rows.
- Scenario 8: 7,094 rows, 7,069 distinct IDs, 25 extra rows.

These fixtures do not modify datatrace.db.

## Usage and KPI rules

- Access the original database through a read-only connection.
- Original SQL functions are in tools/data_tools.py.
- The bounded comparison service is in tools/investigation.py.
- KPI definitions and investigation rules are in rag/knowledge_base/.
- Count distinct order IDs for the delivered-order KPI.
- Filter on recorded order_status = 'delivered'.
- Use purchase timestamps, including the start date and excluding
  the end date.

Recorded delivered status does not establish whether delivery
occurred by the reporting-period end.

## Validation

In the tested local handoff copy, SQLite and CSV matched in order ID,
recorded status, and purchase timestamp. Independent CSV calculations
confirmed the scenario reference counts.

January baseline: 7,269 all-status orders, 7,069 delivered orders,
and a difference of 200.

Run py evaluate.py from the repository root to verify the downloaded
repository copy. This performs offline checks without OpenAI requests.

See tests/README.md for evaluation results and integration limitations.
