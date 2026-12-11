#!/usr/bin/env python3
"""Budget sensitivity test: scale all preset rent budgets by 0.7 / 1.0 / 1.3
and compare top district per preset-city plus status changes across 72 combos.
"""
import copy
import scoring

BASE = copy.deepcopy(scoring.PRESET_RENT)


def run(scale):
    for pid, pr in scoring.PRESET_RENT.items():
        for city in pr["budget"]:
            pr["budget"][city] = round(BASE[pid]["budget"][city] * scale)
    rows = scoring.all_results()
    tops = {}
    for preset in scoring.PRESETS:
        for city in ("Melbourne", "苏州"):
            r = scoring.ranked(rows, preset["id"], city)[0]
            tops[(preset["name"], city)] = (r["district"], r["status"], r["decision_index"])
    return rows, tops


results = {}
for scale in (0.7, 1.0, 1.3):
    results[scale] = run(scale)

print("=== Top district per preset-city at budget x0.7 / x1.0 / x1.3 ===")
stable = 0
for key in results[1.0][1]:
    t07 = results[0.7][1][key]
    t10 = results[1.0][1][key]
    t13 = results[1.3][1][key]
    same = t07[0] == t10[0] == t13[0]
    stable += same
    print(f"{key[0]} | {key[1]}: -30% {t07[0]} [{t07[1]}] | base {t10[0]} [{t10[1]}] | +30% {t13[0]} [{t13[1]}]"
          + ("  STABLE" if same else "  *** CHANGES"))

print(f"\nTop stable in {stable}/12 preset-city combos")

base_rows = {(r["preset_id"], r["district_id"]): r for r in results[1.0][0]}
for scale in (0.7, 1.3):
    changed = []
    for r in results[scale][0]:
        b = base_rows[(r["preset_id"], r["district_id"])]
        if r["status"] != b["status"] or r["rent_verdict"] != b["rent_verdict"]:
            changed.append((r["preset"], r["city"], r["district"],
                            b["status"] + "/" + b["rent_verdict"],
                            r["status"] + "/" + r["rent_verdict"]))
    print(f"\n=== Budget x{scale}: {len(changed)}/72 combos change status or rent verdict ===")
    for c in changed:
        print(" -", " | ".join(c))
