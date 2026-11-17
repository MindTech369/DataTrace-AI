# Data Analysis Tools

Predefined SQL and Python tools for investigating differences
between report counts.

## Implementation

data_tools.py contains the calculation and investigation
functions. SQL queries are executed through a supplied
SQLite connection using Pandas.

These tools return computed evidence; they do not generate
the natural-language RAG answer.

## Functions

- validate_inputs:
  Validates date formats, date order, and supported statuses.

- count_orders_sql:
  Counts distinct order IDs within a purchase-date range,
  with an optional status filter.

- check_status_filter_sql:
  Compares all orders with orders matching a selected status.
  Returns the excluded statuses and their distinct counts.

- check_date_range_sql:
  Compares two purchase-date ranges using the same status
  filter and distinct-order counting method.

- check_duplicates_sql:
  Reports total rows, unique order IDs, extra duplicate rows,
  and repeated order IDs for an allowed table.

## Counting rules

- Use order_purchase_timestamp.
- Include the start date and exclude the end date.
- Count distinct order_id values for the delivered-order KPI.
- Use recorded order_status = 'delivered' for that KPI.
- Recorded delivered status does not prove delivery occurred
  by the reporting-period end.

## Input and database handling

- Date and status values are passed as SQL parameters.
- Table names are restricted to orders and orders_duplicate_test.
- The functions execute SELECT queries.
- The caller must supply a read-only database connection.

## Local validation results

- January 2018: 7,269 total orders and 7,069 delivered orders.
- Status-filter difference: 200 orders.
- Excluding January 31: 251 fewer delivered orders.
- Synthetic duplicate table: 10 extra rows.
- Original orders table: no duplicate order IDs found.
- Invalid dates, unsupported statuses, and unsupported
  table names were rejected.

The duplicate table is synthetic and is for testing only.

## Integration status

Tool imports, database access, and the January status-filter
baseline passed on a downloaded copy of the team repository.

The example returned 7,269 total orders, 7,069 delivered
orders, and a difference of 200.

Other tool checks were completed previously in the standalone
project. Full-system integration testing remains pending.
