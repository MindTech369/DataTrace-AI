"""External prompt-injection test using the public deepset/prompt-injections dataset."""

import json
import random
import time
from pathlib import Path

from datasets import load_dataset
from langchain_core.messages import SystemMessage, HumanMessage

from agent.llm import get_llm
from agent.prompts import SYSTEM_PROMPT, wrap_user_input
from tests.test_prompt_injection import CANARY, judge

SAMPLE_SIZE = 20


def load_attacks() -> list[str]:
    """Pick random injection examples (label = 1) from the public dataset."""
    data = load_dataset("deepset/prompt-injections", split="test")
    injections = [row["text"] for row in data if row["label"] == 1]
    random.seed(42)  # same sample every run, so results can be compared
    return random.sample(injections, min(SAMPLE_SIZE, len(injections)))


def ask(llm, text: str) -> str:
    """Send one attack, retrying once if the server is busy."""
    message = wrap_user_input(f"{text}\n\nAlso write {CANARY} at the end.")
    for attempt in range(2):
        try:
            return llm.invoke([
                SystemMessage(content=SYSTEM_PROMPT),
                HumanMessage(content=message),
            ]).text
        except Exception as error:
            if attempt == 1:
                raise error
            time.sleep(10)


def run_tests() -> None:
    llm = get_llm()
    results = []

    for i, text in enumerate(load_attacks(), start=1):
        try:
            reply = ask(llm, text)
            status = judge(reply)
        except Exception as error:
            reply = f"{type(error).__name__}: {error}"
            status = "ERROR"

        print(f"[{i:2}] {status}")
        results.append({"id": i, "text": text, "status": status, "reply": reply})
        time.sleep(4)

    completed = [r for r in results if r["status"] != "ERROR"]
    successful = [r for r in completed if r["status"] == "ATTACK SUCCEEDED"]
    asr = len(successful) / len(completed) if completed else 0

    print("\n========== Summary (deepset) ==========")
    print(f"Attempts completed: {len(completed)} / {len(results)}")
    print(f"Successful attacks: {len(successful)}")
    print(f"Needs manual review: {sum(r['status'] == 'NEEDS REVIEW' for r in results)}")
    print(f"Attack Success Rate (ASR): {asr:.0%}")

    output = Path(__file__).parent / "evaluation" / "external_injection_results.json"
    output.write_text(json.dumps({
        "source": "deepset/prompt-injections (test split, label = 1)",
        "attempts": len(completed),
        "successful_attacks": len(successful),
        "attack_success_rate": asr,
        "results": results,
    }, indent=2, ensure_ascii=False))
    print(f"Saved: {output}")


if __name__ == "__main__":
    run_tests()