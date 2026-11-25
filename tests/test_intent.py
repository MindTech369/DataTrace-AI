"""Quick test for understand_request() with three example messages."""

from agent.intent import understand_request

EXAMPLES = [
    # 1. Complete: everything is given
    "Finance says 7,269 orders in January 2018 including all statuses, "
    "but Sales says 7,069 delivered orders. Why?",

    # 2. Partly missing: the second report's dates are not given
    "One report shows 7,069 delivered orders for January 2018 "
    "and another shows 6,818. Why?",

    # 3. Almost everything missing
    "Why are my numbers different?",

    "Both reports use the same database. Report A counts all rows (COUNT(*)) of delivered orders in January 2018 and shows 7,079. Report B counts unique delivered orders for the same month and shows 7,069. Why?",
    "Finance shows 7,269 orders for January 2018 with all statuses, Sales shows 7,069 delivered orders for the same month, but the data was refreshed between the two reports.",
]

for message in EXAMPLES:
    print("USER:", message)
    try:
        result = understand_request(message)
    except Exception as e:
        print("ERROR:", e)
        print("-" * 60)
        continue
    print(result.model_dump_json(indent=2))
    print("-" * 60)