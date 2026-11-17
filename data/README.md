# Data

This folder contains data used to investigate report-count
discrepancies in DataTrace AI.

## SQLite database

The planned database file is datatrace.db.

It contains two tables:

### orders

Original order records from the Olist Brazilian
E-Commerce dataset.

- 99,441 rows.
- One row per order in the inspected dataset.
- No duplicate or missing order IDs were found.
- Some approval and delivery timestamps are missing.
- Purchase timestamps are used for reporting periods.

### orders_duplicate_test

A separate synthetic table created for duplicate testing.

- Contains January 2018 orders with recorded status delivered,
  plus 10 copied rows.
- Total rows: 7,079.
- Unique order IDs: 7,069.
- Extra duplicate rows: 10.

This table must not be used for normal KPI reporting.
The original orders table was not modified to add duplicates.

## Usage

- Open the database using a read-only SQLite connection.
- Investigation functions are provided in tools/data_tools.py.
- KPI definitions and investigation rules are maintained
  in rag/knowledge_base/.
- Count distinct order IDs for the delivered-order KPI.
- Include the start date and exclude the end date.

Recorded delivered status does not establish whether an
order was delivered by the reporting-period end.

## Integration status

datatrace.db is available in the data/ folder.

Read-only database access and the January status-filter
baseline passed on a downloaded copy of the team repository.

The example returned 7,269 total orders, 7,069 delivered
orders, and a difference of 200.
