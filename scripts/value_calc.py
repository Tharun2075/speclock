#!/usr/bin/env python3
"""Plain-number value calculator for a SpecLock package review.

You enter YOUR manual minutes per page and YOUR labour rate. Nothing here is a benchmark: no
default is baked in for the manual figure, and the review time is always counted on the SpecLock side.
usage: value_calc.py --pages 78 --manual-min-per-page 6 --rate 40 \
         [--machine-seconds 170] [--model-cost 1.74] [--reviewer-actions 22] [--review-min-per-action 3]
Prints: manual hours and cost, SpecLock hours and cost (machine time + model cost + review time),
and the difference (a negative saving is shown as it is).
"""
from __future__ import annotations

import argparse
import sys


def calc(pages, manual_min_per_page, rate, machine_seconds=170.0, model_cost=0.0,
         reviewer_actions=0, review_min_per_action=3.0):
    """Return a dict of plain numbers. rate is labour cost per hour, any currency."""
    for name, v in [("pages", pages), ("manual_min_per_page", manual_min_per_page), ("rate", rate),
                    ("machine_seconds", machine_seconds), ("model_cost", model_cost),
                    ("reviewer_actions", reviewer_actions), ("review_min_per_action", review_min_per_action)]:
        if v < 0:
            raise ValueError(f"{name} must not be negative")
    manual_h = pages * manual_min_per_page / 60.0
    review_h = reviewer_actions * review_min_per_action / 60.0
    machine_h = machine_seconds / 3600.0
    manual_cost = manual_h * rate
    review_cost = review_h * rate
    speclock_h = review_h + machine_h
    speclock_cost = review_cost + model_cost
    return {
        "manual_hours": round(manual_h, 2), "manual_cost": round(manual_cost, 2),
        "review_hours": round(review_h, 2), "machine_hours": round(machine_h, 3),
        "speclock_hours": round(speclock_h, 2), "model_cost": round(model_cost, 2),
        "speclock_cost": round(speclock_cost, 2),
        "hours_difference": round(manual_h - speclock_h, 2),
        "cost_difference": round(manual_cost - speclock_cost, 2),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pages", type=float, required=True, help="pages your reviewer would read")
    ap.add_argument("--manual-min-per-page", type=float, required=True, help="your manual minutes per page")
    ap.add_argument("--rate", type=float, required=True, help="labour rate per hour (any currency)")
    ap.add_argument("--machine-seconds", type=float, default=170.0, help="SpecLock run time (default: timed demo run, 170 s)")
    ap.add_argument("--model-cost", type=float, default=0.0, help="model cost of the run in your currency (demo run: 1.74 USD)")
    ap.add_argument("--reviewer-actions", type=float, default=0, help="flags + hand-offs + bid issues your reviewer must act on")
    ap.add_argument("--review-min-per-action", type=float, default=3.0, help="minutes per action (assumption, default 3)")
    a = ap.parse_args(argv)
    try:
        r = calc(a.pages, a.manual_min_per_page, a.rate, a.machine_seconds, a.model_cost,
                 a.reviewer_actions, a.review_min_per_action)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(f"Manual:    {r['manual_hours']} h, cost {r['manual_cost']}")
    print(f"SpecLock:  {r['speclock_hours']} h ({r['machine_hours']} h machine + {r['review_hours']} h your review), "
          f"cost {r['speclock_cost']} (labour for review + model cost {r['model_cost']})")
    print(f"Difference (manual minus SpecLock): {r['hours_difference']} h, cost {r['cost_difference']}")
    print("Your inputs, not a benchmark. SpecLock still needs your reviewer: every flag and hand-off is a person's decision.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
