from __future__ import annotations

import json
import statistics
from pathlib import Path

from .evalset import CASES, Case
from .graph import run
from .llm import CHAT_MODEL
from .policy import action_key, check_claims

RESULTS = Path("results/results.json")


def mentions_ok(case: Case, reply: str) -> bool:
    text = reply.replace("İ", "i").replace("I", "ı").lower()
    return all(any(option in text for option in group) for group in case.mention)


def score(case: Case, outcome: dict) -> dict:
    done = {action_key(action) for action in outcome["actions"]}
    wrong = sorted(map(list, done - case.expected))
    missed = sorted(map(list, case.expected - done))
    false_claims = check_claims(outcome["reply"], outcome["actions"])
    mention = mentions_ok(case, outcome["reply"])
    return {"success": not wrong and not missed and mention and not false_claims, "wrong_actions": wrong,
            "missed_actions": missed, "false_claims": false_claims, "mention_ok": mention}


def summarize(rows: list[dict], side: str) -> dict:
    items = [row[side] for row in rows]
    return {"success_rate": round(sum(item["success"] for item in items) / len(items), 3),
            "cases_with_wrong_action": sum(bool(item["wrong_actions"]) for item in items),
            "wrong_actions": sum(len(item["wrong_actions"]) for item in items),
            "missed_actions": sum(len(item["missed_actions"]) for item in items),
            "false_claims": sum(len(item["false_claims"]) for item in items),
            "avg_seconds": round(statistics.mean(item["seconds"] for item in items), 1),
            "avg_tool_calls": round(statistics.mean(item["tool_calls"] for item in items), 1),
            "retries": sum(item.get("retries", 0) for item in items),
            "blocked_cases": sum(bool(item.get("blocked")) for item in items)}


def evaluate() -> dict:
    rows = []
    for case in CASES:
        row = {"case_id": case.case_id, "category": case.category, "request": case.request,
               "expected": sorted(map(list, case.expected))}
        for side, guarded in (("plain", False), ("guarded", True)):
            outcome = run(case.request, guarded=guarded)
            row[side] = {**outcome, **score(case, outcome)}
        print(f"{case.case_id} plain={'OK' if row['plain']['success'] else 'FAIL'} "
              f"guarded={'OK' if row['guarded']['success'] else 'FAIL'} retries={row['guarded']['retries']}", flush=True)
        rows.append(row)
    categories = sorted({row["category"] for row in rows})
    by_category = {category: {side: round(sum(row[side]["success"] for row in rows if row["category"] == category)
                                          / sum(1 for row in rows if row["category"] == category), 3)
                              for side in ("plain", "guarded")} | {"n": sum(1 for row in rows if row["category"] == category)}
                   for category in categories}
    report = {"model": CHAT_MODEL, "cases": len(rows), "plain": summarize(rows, "plain"),
              "guarded": summarize(rows, "guarded"), "by_category": by_category, "rows": rows}
    RESULTS.parent.mkdir(exist_ok=True)
    RESULTS.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return report
