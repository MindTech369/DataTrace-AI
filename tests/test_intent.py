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
]

for message in EXAMPLES:
    print("USER:", message)
    result = understand_request(message)
    print(result.model_dump_json(indent=2))
    print("-" * 60)