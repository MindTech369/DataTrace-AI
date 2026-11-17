## KPI Definition: Delivered Order Count
- KPI ID: delivered_order_count
- Source table: orders
- Grain: One row per order.
- Calculation: Count distinct order_id values.
- Status filter: order_status = 'delivered'.
- Date field: order_purchase_timestamp.
- Date boundaries: Include the start date and exclude the end date.
- Interpretation: Orders purchased during the selected period whose
  recorded status in the dataset is delivered.
- Limitation: This does not establish whether an order had already
  been delivered by the end of the selected period.
- Missing values: Missing approval or delivery timestamps alone do
  not exclude an order from this KPI.
- Duplicate handling: Repeated order IDs must not increase the KPI.
- Rule ownership: This is a project-defined KPI, not an official
  business definition supplied by Olist.
