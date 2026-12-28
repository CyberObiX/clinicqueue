"""Web UI for ClinicQueue (standard library only).

Run:
    python app.py            # serves on http://127.0.0.1:8013
    python app.py --port 8080

Everything runs locally; nothing you enter is sent anywhere. All
clinic and queue data is fictional DEMO data — this tool does not
query any real hospital, and a result here cannot tell you how long
a real queue is. In a real emergency, go to the nearest hospital or
call for help.
"""

from __future__ import annotations

import argparse
import html
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from checker import (
    DEPARTMENT_LABELS,
    DEPARTMENTS,
    TRIAGE_GUIDANCE,
    TRIAGE_LABELS,
    TRIAGE_LEVELS,
    best_arrival_time,
    format_wait,
    search_queues,
)

FORM_HTML = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>ClinicQueue — hospital queue checker (DEMO)</title>
<style>
body {{ font-family: sans-serif; max-width: 860px; margin: 2em auto; padding: 0 1em; }}
label {{ display: block; margin-top: 1em; font-weight: bold; }}
input[type=text], select {{ width: 100%; padding: 0.5em; margin-top: 0.25em; }}
button {{ margin-top: 1em; padding: 0.6em 1.2em; font-size: 1em; }}
li {{ margin-bottom: 0.5em; }}
.demo {{ background: #fff3cd; border: 1px solid #e6c200; padding: 0.75em; }}
.triage {{ background: #e8f4fd; border: 1px solid #7fb3d5; padding: 0.75em; margin-top: 1em; }}
.verdict {{ font-weight: bold; }}
.short {{ color: #1a7f37; }}
.moderate {{ color: #9a6700; }}
.long {{ color: #b3261e; }}
table {{ border-collapse: collapse; width: 100%; margin-top: 1em; }}
th, td {{ border: 1px solid #ccc; padding: 0.4em 0.6em; text-align: left; }}
</style></head>
<body>
<h1>ClinicQueue</h1>
<p>Public hospital queues are a black box — patients arrive at 5am
for a 2pm appointment. Pick a hospital, a department and a triage
level, and see the queue length, the estimated wait, the number you
would be given, and when to arrive. Everything runs on this computer
— nothing you enter leaves it.</p>
<p class="demo"><b>DEMO DATA WARNING:</b> every clinic listed here is
fictional and every queue length, consult time and opening pattern
is made up, for demonstration only. There is no live queue data
source behind this tool. It <b>cannot</b> tell you how long a real
queue is — in a real emergency, go to the nearest hospital or call
for help.</p>
<form method="post" action="/">
  <label>Hospital name or area (blank for all)
    <input type="text" name="hospital" value="{hospital}"></label>
  <label>Department
    <select name="department">
      {dept_options}
    </select></label>
  <label>Triage level
    <select name="triage">
      {triage_options}
    </select></label>
  <button type="submit">Check the queue</button>
</form>
{result}
</body></html>
"""

RESULT_HTML = """<hr>
<h2>Results — {dept} at {hospital}</h2>
<p>{summary}</p>
<table>
<tr><th>Clinic (DEMO)</th><th>Area</th><th>Department</th>
<th>Queue</th><th>Est. wait</th><th>Your number</th><th>Position</th>
<th>Best time to arrive</th><th>Verdict</th></tr>
{rows}
</table>
{triage_box}
<h2>What to do</h2>
<ul>{advice}</ul>
"""

ROW_HTML = """<tr><td>{name}</td><td>{area}</td><td>{dept}</td>
<td>{queue} waiting</td><td>{wait}</td><td>{number}</td><td>{position}</td>
<td>{best}</td>
<td class="verdict {css}">{verdict}</td></tr>
"""

TRIAGE_HTML = """<div class="triage">
<h3>Triage guidance — {label} (DEMO guidance, not medical advice)</h3>
<p><b>Which queue:</b> {which}</p>
<p><b>When to arrive:</b> {when}</p>
<p><b>What to bring:</b> {bring}</p>
<p><b>Note:</b> {note}</p>
</div>
"""

VERDICT_CSS = {
    "SHORT": "short",
    "MODERATE": "moderate",
    "LONG": "long",
}


def _render_result(result) -> str:
    dept = DEPARTMENT_LABELS[result.department] if result.department \
        else "all departments"
    hospital = result.hospital_query or "all DEMO clinics"
    if not result.results:
        summary = ("No DEMO clinic or department matches that search. "
                   "Try a different hospital name, area or department.")
    else:
        shortest = result.shortest_wait
        summary = (
            f"{result.total} queue(s) found. Shortest wait: "
            f"{DEPARTMENT_LABELS[shortest.department.name]} at "
            f"{shortest.clinic.name} — "
            f"{format_wait(shortest.wait_minutes)} "
            f"({shortest.queue_length} people waiting)."
        )
    rows = "".join(
        ROW_HTML.format(
            name=html.escape(item.clinic.name),
            area=html.escape(item.clinic.area),
            dept=html.escape(DEPARTMENT_LABELS[item.department.name]),
            queue=item.queue_length,
            wait=html.escape(format_wait(item.wait_minutes)),
            number=item.your_number,
            position=item.position,
            best=html.escape(best_arrival_time(item.clinic)),
            verdict=html.escape(item.verdict),
            css=VERDICT_CSS[item.verdict],
        )
        for item in result.results
    )
    triage_box = ""
    if result.triage is not None:
        guidance = TRIAGE_GUIDANCE[result.triage]
        triage_box = TRIAGE_HTML.format(
            label=html.escape(TRIAGE_LABELS[result.triage]),
            which=html.escape(guidance["which_queue"]),
            when=html.escape(guidance["when_to_arrive"]),
            bring=html.escape(guidance["what_to_bring"]),
            note=html.escape(guidance["note"]),
        )
    advice = "".join(
        f"<li>{html.escape(a)}</li>" for a in result.advice
    )
    return RESULT_HTML.format(
        dept=html.escape(dept),
        hospital=html.escape(hospital),
        summary=html.escape(summary),
        rows=rows,
        triage_box=triage_box,
        advice=advice,
    )


def _select_options(items, labels, selected, blank_label=None) -> str:
    rows = []
    if blank_label is not None:
        sel = "selected" if not selected else ""
        rows.append(f'<option value="" {sel}>{blank_label}</option>')
    for key in items:
        sel = "selected" if key == selected else ""
        rows.append(
            f'<option value="{key}" {sel}>'
            f"{html.escape(labels[key])}</option>"
        )
    return "\n".join(rows)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep the console quiet
        pass

    def _send(self, body: str) -> None:
        data = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _page(self, hospital="", department="", triage="",
              result="") -> str:
        return FORM_HTML.format(
            hospital=html.escape(hospital),
            dept_options=_select_options(
                DEPARTMENTS, DEPARTMENT_LABELS, department,
                blank_label="All departments"),
            triage_options=_select_options(
                TRIAGE_LEVELS, TRIAGE_LABELS, triage,
                blank_label="No triage level"),
            result=result,
        )

    def do_GET(self) -> None:  # noqa: N802 - http.server naming
        self._send(self._page())

    def do_POST(self) -> None:  # noqa: N802 - http.server naming
        length = int(self.headers.get("Content-Length", 0))
        fields = urllib.parse.parse_qs(
            self.rfile.read(length).decode("utf-8", "replace"))

        def get(name: str) -> str:
            return fields.get(name, [""])[0].strip()

        hospital = get("hospital") or None
        department = get("department") or None
        triage = get("triage") or None
        try:
            result = search_queues(hospital=hospital,
                                   department=department, triage=triage)
            rendered = _render_result(result)
        except ValueError as exc:
            rendered = (
                "<hr><p><b>Error:</b> "
                f"{html.escape(str(exc))}</p>"
                "<p>Check the hospital, department and triage level "
                "and try again.</p>"
            )
        self._send(self._page(
            hospital=hospital or "",
            department=department or "",
            triage=triage or "",
            result=rendered,
        ))


def main() -> None:
    parser = argparse.ArgumentParser(description="ClinicQueue web UI")
    parser.add_argument("--port", type=int, default=8013)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Serving on http://{args.host}:{args.port} — press Ctrl+C to stop")
    server.serve_forever()


if __name__ == "__main__":
    main()
