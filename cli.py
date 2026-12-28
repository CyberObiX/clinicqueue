"""Command-line interface for ClinicQueue.

Usage:
    python cli.py --example
    python cli.py --department gopd
    python cli.py --hospital unity --department emergency --triage urgent
    python cli.py --interactive
    python cli.py --example --json

Run without arguments to be prompted interactively.

All clinic and queue data is fictional DEMO data. This tool does not
query any real hospital or queue system, and a result here cannot
tell you how long a real queue is — in a real emergency, go to the
nearest hospital or call for help.
"""

from __future__ import annotations

import argparse
import json
import sys

from checker import (
    DEPARTMENT_LABELS,
    DEPARTMENTS,
    QueueSearchResult,
    TRIAGE_LABELS,
    TRIAGE_LEVELS,
    best_arrival_time,
    format_wait,
    normalise_department,
    normalise_triage,
    search_queues,
)


def _print_result(result: QueueSearchResult) -> None:
    dept = DEPARTMENT_LABELS[result.department] if result.department \
        else "all departments"
    hospital = result.hospital_query or "all DEMO clinics"
    triage = TRIAGE_LABELS[result.triage] if result.triage else "not given"
    print(f"\nQueue search: {dept} at {hospital} "
          f"— triage: {triage} (DEMO data)")
    print("=" * 64)
    if not result.results:
        print("No DEMO clinic or department matches that search.")
    else:
        for item in result.results:
            clinic = item.clinic
            dept_label = DEPARTMENT_LABELS[item.department.name]
            print(f"\n[{item.verdict}] {clinic.name} — {clinic.area} "
                  f"({dept_label})")
            print(f"  Queue length: {item.queue_length} people waiting "
                  f"| Average consult: "
                  f"{item.department.avg_consult_minutes} min "
                  f"| Currently serving: No. "
                  f"{item.department.currently_serving}")
            print(f"  Estimated wait: {format_wait(item.wait_minutes)} "
                  f"| Your number: {item.your_number} "
                  f"| Your position: {item.position}")
            print(f"  Best time to arrive: "
                  f"{best_arrival_time(clinic)}")
            print(f"  {item.reason}")
        shortest = result.shortest_wait
        print(f"\nShortest wait: "
              f"{DEPARTMENT_LABELS[shortest.department.name]} at "
              f"{shortest.clinic.name} — "
              f"{format_wait(shortest.wait_minutes)} "
              f"({shortest.queue_length} people waiting).")
    print("\nWhat to do:")
    for tip in result.advice:
        print(f"  - {tip}")


def _result_json(result: QueueSearchResult) -> dict:
    return {
        "hospital_query": result.hospital_query,
        "department": result.department,
        "department_label": DEPARTMENT_LABELS[result.department]
        if result.department else None,
        "triage": result.triage,
        "demo": True,
        "total": result.total,
        "results": [
            {
                "clinic": item.clinic.name,
                "area": item.clinic.area,
                "opens": item.clinic.opens,
                "closes": item.clinic.closes,
                "peak": f"{item.clinic.peak_start}–{item.clinic.peak_end}",
                "best_time_to_arrive": best_arrival_time(item.clinic),
                "department": item.department.name,
                "department_label":
                    DEPARTMENT_LABELS[item.department.name],
                "queue_length": item.queue_length,
                "avg_consult_minutes":
                    item.department.avg_consult_minutes,
                "currently_serving": item.department.currently_serving,
                "wait_minutes": item.wait_minutes,
                "wait": format_wait(item.wait_minutes),
                "your_number": item.your_number,
                "position": item.position,
                "verdict": item.verdict,
                "reason": item.reason,
                "demo": True,
            }
            for item in result.results
        ],
        "advice": result.advice,
    }


def _ask(prompt: str) -> str:
    return input(prompt).strip()


def _interactive() -> QueueSearchResult:
    print("Which hospital queue do you want to check? "
          "(DEMO data — fictional clinics only)\n")
    hospital = _ask("Hospital name or area (blank for all, "
                    "e.g. unity / keffi): ") or None
    print("\nDepartments: " + ", ".join(DEPARTMENTS))
    department = _ask("Department (blank for all, e.g. gopd / eye / "
                      "lab): ") or None
    if department is not None:
        try:
            department = normalise_department(department)
        except ValueError as exc:
            print(f"Error: {exc}")
            raise SystemExit(2) from exc
    print("\nTriage levels: " + ", ".join(TRIAGE_LEVELS))
    triage = _ask("Triage level — emergency, urgent or routine "
                  "(blank to skip): ") or None
    if triage is not None:
        try:
            triage = normalise_triage(triage)
        except ValueError as exc:
            print(f"Error: {exc}")
            raise SystemExit(2) from exc
    try:
        return search_queues(hospital=hospital,
                             department=department, triage=triage)
    except ValueError as exc:
        print(f"Error: {exc}")
        raise SystemExit(2) from exc


def _example() -> QueueSearchResult:
    """The DEMO example: general outpatient queues, routine triage."""
    return search_queues(department="general outpatient",
                         triage="routine")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check fictional DEMO hospital queues — queue "
                    "length, estimated wait, your number and triage "
                    "guidance. All data is fictional DEMO data."
    )
    parser.add_argument("--hospital",
                        help="Hospital name or area to search "
                             "(e.g. unity, keffi)")
    parser.add_argument("--department",
                        help="Department: general outpatient (gopd), "
                             "emergency, paediatrics, antenatal, dental, "
                             "eye, laboratory, pharmacy")
    parser.add_argument("--triage", choices=TRIAGE_LEVELS,
                        help="Triage level: emergency, urgent or routine")
    parser.add_argument("--example", action="store_true",
                        help="Run the built-in DEMO example search "
                             "(general outpatient queues, routine triage)")
    parser.add_argument("--interactive", action="store_true",
                        help="Enter the search details interactively")
    parser.add_argument("--json", action="store_true",
                        help="Print the result as JSON")
    args = parser.parse_args(argv)

    if args.example:
        result = _example()
    elif args.interactive or len(sys.argv) == 1:
        result = _interactive()
    else:
        try:
            result = search_queues(hospital=args.hospital,
                                   department=args.department,
                                   triage=args.triage)
        except ValueError as exc:
            print(f"Error: {exc}")
            return 2

    if args.json:
        print(json.dumps(_result_json(result), indent=2))
    else:
        _print_result(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
