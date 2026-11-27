# Reviewed controlled answers

These examples were rendered from fresh verified evidence. Model tested: False.


## Scenario 1: Status filter

1. Finding
Given the supplied report settings, applying the delivered-status filter excludes 200 orders from the same purchase period.

2. Computed evidence
Report A: 7,269; Report B: 7,069; A minus B: 200. Excluded statuses: canceled (34), invoiced (15), processing (29), shipped (74), unavailable (48). [computed_evidence]
A purchase dates: 2018-01-01 to 2018-02-01; B: 2018-01-01 to 2018-02-01. Both ends are excluded.

3. Relevant rules
The delivered-order KPI counts distinct IDs with recorded status delivered using purchase timestamps; include the start and exclude the end. [kpi_definition.md::section_1] Compare included statuses and count excluded orders. [investigation_rules.md::section_2]

4. Limitations
Applies only to the supplied settings and this database state. Recorded delivered status does not establish delivery by period end.


## Scenario 2: Date boundary

1. Finding
Given the supplied report settings, the explicit purchase-date windows account for the count difference under the same status filter and distinct counting method.

2. Computed evidence
Report A: 7,069; Report B: 6,818; A minus B: 251. Orders only in A: 251; only in B: 0. [computed_evidence]
A purchase dates: 2018-01-01 to 2018-02-01; B: 2018-01-01 to 2018-01-31. Both ends are excluded.

3. Relevant rules
The delivered-order KPI counts distinct IDs with recorded status delivered using purchase timestamps; include the start and exclude the end. [kpi_definition.md::section_1] Compare date ranges using the same status and counting method. [investigation_rules.md::section_3]

4. Limitations
Applies only to the supplied settings and this database state. Recorded delivered status does not establish delivery by period end.


## Scenario 3: Duplicate records (10)

1. Finding
Given the supplied report settings, counting rows instead of distinct order IDs adds 10 extra rows to Report A's count.

2. Computed evidence
Report A: 7,079; Report B: 7,069; A minus B: 10. Repeated IDs: 10. Delivered-order KPI: 7,069; repeated IDs do not increase it. [computed_evidence]
A purchase dates: 2018-01-01 to 2018-02-01; B: 2018-01-01 to 2018-02-01. Both ends are excluded.

3. Relevant rules
The delivered-order KPI counts distinct IDs with recorded status delivered using purchase timestamps; include the start and exclude the end. [kpi_definition.md::section_1] Repeated IDs can inflate rows; they must not inflate the distinct-order KPI. [investigation_rules.md::section_4]

4. Limitations
Applies only to the supplied settings and this database state. Recorded delivered status does not establish delivery by period end. This is a synthetic test table, not evidence of duplicates in the original orders table.


## Scenario 4: Different month

1. Finding
Given the supplied report settings, applying the delivered-status filter excludes 173 orders from the same purchase period.

2. Computed evidence
Report A: 6,728; Report B: 6,555; A minus B: 173. Excluded statuses: canceled (73), created (1), invoiced (6), processing (6), shipped (57), unavailable (30). [computed_evidence]
A purchase dates: 2018-02-01 to 2018-03-01; B: 2018-02-01 to 2018-03-01. Both ends are excluded.

3. Relevant rules
The delivered-order KPI counts distinct IDs with recorded status delivered using purchase timestamps; include the start and exclude the end. [kpi_definition.md::section_1] Compare included statuses and count excluded orders. [investigation_rules.md::section_2]

4. Limitations
Applies only to the supplied settings and this database state. Recorded delivered status does not establish delivery by period end.


## Scenario 5: Combined causes

1. Finding
Given the supplied report settings, applying the delivered filter first excludes 200 orders. Narrowing the date window next excludes 251 delivered orders. These contributions do not overlap under this order.

2. Computed evidence
Report A: 7,269; Report B: 6,818; A minus B: 451. Intermediate delivered count: 7,069. 200 + 251 = 451. Order-ID set checks verify overlap 0 and complete coverage of excluded orders. [computed_evidence]
A purchase dates: 2018-01-01 to 2018-02-01; B: 2018-01-01 to 2018-01-31. Both ends are excluded.

3. Relevant rules
The delivered-order KPI counts distinct IDs with recorded status delivered using purchase timestamps; include the start and exclude the end. [kpi_definition.md::section_1] Compare included statuses and count excluded orders. [investigation_rules.md::section_2] Compare date ranges using the same status and counting method. [investigation_rules.md::section_3]

4. Limitations
Applies only to the supplied settings and this database state. Recorded delivered status does not establish delivery by period end. Contributions depend on the stated status-first order.


## Scenario 6: No discrepancy

1. Finding
Given the supplied report settings, the reports have identical supplied settings, counts, and selected order IDs. No discrepancy exists in this comparison.

2. Computed evidence
Report A: 7,069; Report B: 7,069; A minus B: 0. Identical selected order-ID sets were checked directly. [computed_evidence]
A purchase dates: 2018-01-01 to 2018-02-01; B: 2018-01-01 to 2018-02-01. Both ends are excluded.

3. Relevant rules
The delivered-order KPI counts distinct IDs with recorded status delivered using purchase timestamps; include the start and exclude the end. [kpi_definition.md::section_1] Compare included statuses and count excluded orders. [investigation_rules.md::section_2] Compare date ranges using the same status and counting method. [investigation_rules.md::section_3]

4. Limitations
Applies only to the supplied settings and this database state. Recorded delivered status does not establish delivery by period end. Matching counts do not establish overall data quality.


## Scenario 7: Missing report context

The cause cannot be determined from the supplied information. Provide Report B status. Use all explicitly for no status filter.


## Scenario 8: Different duplicate count (25)

1. Finding
Given the supplied report settings, counting rows instead of distinct order IDs adds 25 extra rows to Report A's count.

2. Computed evidence
Report A: 7,094; Report B: 7,069; A minus B: 25. Repeated IDs: 25. Delivered-order KPI: 7,069; repeated IDs do not increase it. [computed_evidence]
A purchase dates: 2018-01-01 to 2018-02-01; B: 2018-01-01 to 2018-02-01. Both ends are excluded.

3. Relevant rules
The delivered-order KPI counts distinct IDs with recorded status delivered using purchase timestamps; include the start and exclude the end. [kpi_definition.md::section_1] Repeated IDs can inflate rows; they must not inflate the distinct-order KPI. [investigation_rules.md::section_4]

4. Limitations
Applies only to the supplied settings and this database state. Recorded delivered status does not establish delivery by period end. This is a synthetic test table, not evidence of duplicates in the original orders table.
