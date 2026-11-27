## Data Dictionary: Orders

Source file: olist_orders_dataset.csv
Database table: orders
Grain: One row per order.

| Column | Meaning | Role in this project |
|---|---|---|
| order_id | Unique order identifier | Used to count distinct orders and detect duplicates |
| customer_id | Customer identifier associated with the order | Not used in the current KPI |
| order_status | Recorded order status | Used to filter delivered orders |
| order_purchase_timestamp | Date and time of purchase | Used to select the KPI reporting period |
| order_approved_at | Date and time of payment approval | Not used to select the KPI reporting period |
| order_delivered_carrier_date | Date and time the order was handed to the carrier | Not used to select the KPI reporting period |
| order_delivered_customer_date | Actual customer delivery date and time | Not used to select the KPI reporting period |
| order_estimated_delivery_date | Estimated delivery date | Not used to select the KPI reporting period |

### Observed Data Quality

- The inspected orders dataset contains 99,441 rows.
- 
- No missing order IDs, statuses, or purchase timestamps were found.
- No duplicate order IDs were found in the original orders table.
- Some approval and delivery timestamps are missing.
- Missing delivery timestamps must not be filled with estimated dates.

### Test Data

orders_duplicate_test is a separate synthetic test table.
It contains January 2018 delivered orders plus 10 copied rows.
It must not be used as the source for normal KPI reporting.
