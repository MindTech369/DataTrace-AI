# Data Analysis Tools

`data_tools.py` is the original predefined SQL-tool implementation, preserved.
It counts distinct orders, compares statuses/date ranges and examines duplicates.

`investigation.py` adds a bounded comparison service: explicit report settings,
one read-only SELECT snapshot, validation of IDs/statuses/timestamps, and
membership-set checks. It returns computed facts, not model prose. It refuses
conflicting repeated IDs and unsupported comparisons. See `docs/INTEGRATION.md`.

Use `open_read_only(path)` for the original database. Test fixtures are in-memory
and made query-only before investigation. Date ranges include start and exclude
end. The KPI counts distinct IDs whose recorded status is delivered, using
purchase timestamps. Delivery by period-end is not established.
