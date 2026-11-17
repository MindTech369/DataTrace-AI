## Investigation Rules

### RULE-01: Status Filter
Compare reports using the same date range and counting method.
Check whether they include the same order statuses.
Report the excluded statuses and their distinct order counts.

### RULE-02: Date Range
Compare reports using the same status filter and counting method.
Use order_purchase_timestamp for both reports.
Include the start date and exclude the end date.
Check which orders fall within one period but not the other.

### RULE-03: Duplicate Orders
In the orders table, order_id should identify one order.
Repeated order IDs can inflate row counts.
Count distinct order IDs for the delivered_order_count KPI.
Do not apply this uniqueness rule to the order_items table.

### RULE-04: Evidence and Limitations
A matching numerical difference alone does not prove the cause.
Verify the report filters, periods, and counting methods.
Support findings with computed results and relevant records.
If report settings or evidence are missing, state the limitation.

### Rule Ownership
These investigation rules are defined by the project team.
