# ClinicQueue

A small tool that shows what the queue looks like at a public
hospital before you set off — so you can see how many people are
waiting, how long you will probably wait, what number you would be
given, and when to arrive.

## The problem

Public hospital queues are a black box. Patients arrive at 5am for
a 2pm appointment because nobody can tell them how long the queue
is, which department queue to join, or whether it is better to come
later in the day. There is no public, live list of hospital queues
to check first, so people lose whole mornings standing in line.

This tool shows how such a checker would work: pick a hospital and
a department, and it shows the current queue length, an estimated
wait worked out from the queue length and the average consult time,
the queue number you would be given and your position in line, a
"best time to arrive" suggestion from the clinic's opening and
peak-hour pattern, and triage guidance (emergency, urgent or
routine) saying which queue to join, when to arrive, and what to
bring.

## What it checks

| Check | Why it matters |
| --- | --- |
| Hospital / area | Search by part of a clinic name or town (e.g. `unity`, `keffi`) |
| Department | General outpatient, emergency, paediatrics, antenatal, dental, eye, laboratory or pharmacy — each clinic lists the queues it runs |
| Queue length | How many people are already waiting in that department's queue |
| Estimated wait | Queue length × average consult time, explained for every finding |
| Your number & position | The number you would be given if you joined now, and your place in line |
| Best time to arrive | From the clinic's opening hours and peak-hour pattern — at opening for an early number, or after the peak has cleared |
| Triage | Emergency, urgent or routine, each with guidance on which queue to join, when to arrive, and what to bring |

The wait estimate is transparent: **estimated wait = people
already waiting × average consult time**. Your number is the
number currently being seen, plus the people already waiting, plus
one for you. Your position is the people already waiting plus one
— position 1 means you are next.

Verdicts, from the estimated wait:

- **SHORT** — under 30 minutes: a short queue, go now.
- **MODERATE** — 30 to 120 minutes: expect to wait a while.
- **LONG** — over 120 minutes: a long queue; consider arriving at
  opening time or after the peak, unless the case is urgent.

Triage guidance:

- **Emergency** — go straight to the Emergency queue now; do not
  join the general outpatient queue. Arrive now, whatever the
  queue looks like.
- **Urgent** — join the General Outpatient queue today and tell the
  triage nurse it is urgent; arrive as early as you can.
- **Routine** — join the General Outpatient queue (or the
  specialist queue you need) in number order; come after the
  morning peak or at opening time.

## Install

No dependencies — Python 3.10+ standard library only.

```bash
git clone https://github.com/CyberObiX/clinicqueue.git
cd clinicqueue
```

## Run

**Command line — the built-in DEMO example (general outpatient queues, routine triage):**

```bash
python cli.py --example
```

**Command line — your own search:**

```bash
python cli.py --department gopd
python cli.py --hospital unity --department emergency --triage urgent
python cli.py --hospital keffi --department eye
```

**Command line — interactive (prompts for everything):**

```bash
python cli.py
```

**Command line — JSON output:**

```bash
python cli.py --example --json
```

**Web UI:**

```bash
python app.py
# open http://127.0.0.1:8013
```

## Example

```bash
$ python cli.py --example

Queue search: General Outpatient (GOPD) at all DEMO clinics — triage: Routine (DEMO data)
================================================================

[MODERATE] Greenfield Health Centre (DEMO) — Keffi (General Outpatient (GOPD))
  Queue length: 3 people waiting | Average consult: 10 min | Currently serving: No. 9
  Estimated wait: 30m | Your number: 13 | Your position: 4
  Best time to arrive: Arrive at opening (09:00) for an early number, or after 11:00 once the 09:00–11:00 peak has cleared. Clinic hours (DEMO): 09:00–15:00.
  General Outpatient (GOPD) at Greenfield Health Centre (DEMO): 3 people waiting, about 30m before your turn. You would be number 13, position 4 in line. Estimated wait 30m — 30 to 120 minutes, expect to wait a while. (DEMO data)

[MODERATE] Harmony Community Clinic (DEMO) — Lafia (General Outpatient (GOPD))
  Queue length: 5 people waiting | Average consult: 10 min | Currently serving: No. 11
  Estimated wait: 50m | Your number: 17 | Your position: 6
  Best time to arrive: Arrive at opening (09:00) for an early number, or after 10:00 once the 09:00–10:00 peak has cleared. Clinic hours (DEMO): 09:00–14:00.
  General Outpatient (GOPD) at Harmony Community Clinic (DEMO): 5 people waiting, about 50m before your turn. You would be number 17, position 6 in line. Estimated wait 50m — 30 to 120 minutes, expect to wait a while. (DEMO data)

[MODERATE] New Dawn Clinic (DEMO) — Lafia (General Outpatient (GOPD))
  Queue length: 7 people waiting | Average consult: 10 min | Currently serving: No. 16
  Estimated wait: 1h 10m | Your number: 24 | Your position: 8
  Best time to arrive: Arrive at opening (08:30) for an early number, or after 10:30 once the 08:30–10:30 peak has cleared. Clinic hours (DEMO): 08:30–16:30.
  General Outpatient (GOPD) at New Dawn Clinic (DEMO): 7 people waiting, about 1h 10m before your turn. You would be number 24, position 8 in line. Estimated wait 1h 10m — 30 to 120 minutes, expect to wait a while. (DEMO data)

[MODERATE] Graceview Specialist Hospital (DEMO) — Abuja (General Outpatient (GOPD))
  Queue length: 11 people waiting | Average consult: 10 min | Currently serving: No. 25
  Estimated wait: 1h 50m | Your number: 37 | Your position: 12
  Best time to arrive: Arrive at opening (07:00) for an early number, or after 09:00 once the 07:00–09:00 peak has cleared. Clinic hours (DEMO): 07:00–18:00.
  General Outpatient (GOPD) at Graceview Specialist Hospital (DEMO): 11 people waiting, about 1h 50m before your turn. You would be number 37, position 12 in line. Estimated wait 1h 50m — 30 to 120 minutes, expect to wait a while. (DEMO data)

[LONG] Unity Care Hospital (DEMO) — Keffi (General Outpatient (GOPD))
  Queue length: 18 people waiting | Average consult: 10 min | Currently serving: No. 42
  Estimated wait: 3h 00m | Your number: 61 | Your position: 19
  Best time to arrive: Arrive at opening (08:00) for an early number, or after 10:00 once the 08:00–10:00 peak has cleared. Clinic hours (DEMO): 08:00–16:00.
  General Outpatient (GOPD) at Unity Care Hospital (DEMO): 18 people waiting, about 3h 00m before your turn. You would be number 61, position 19 in line. Estimated wait 3h 00m — over 2 hours, a long queue. Consider arriving at opening time or after the peak, unless the case is urgent. (DEMO data)

[LONG] Sunrise Medical Centre (DEMO) — Keffi (General Outpatient (GOPD))
  Queue length: 25 people waiting | Average consult: 8 min | Currently serving: No. 58
  Estimated wait: 3h 20m | Your number: 84 | Your position: 26
  Best time to arrive: Arrive at opening (07:30) for an early number, or after 09:30 once the 07:30–09:30 peak has cleared. Clinic hours (DEMO): 07:30–17:00.
  General Outpatient (GOPD) at Sunrise Medical Centre (DEMO): 25 people waiting, about 3h 20m before your turn. You would be number 84, position 26 in line. Estimated wait 3h 20m — over 2 hours, a long queue. Consider arriving at opening time or after the peak, unless the case is urgent. (DEMO data)

[LONG] Mercy Gate Hospital (DEMO) — Makurdi (General Outpatient (GOPD))
  Queue length: 22 people waiting | Average consult: 10 min | Currently serving: No. 50
  Estimated wait: 3h 40m | Your number: 73 | Your position: 23
  Best time to arrive: Arrive at opening (08:00) for an early number, or after 12:00 once the 09:00–12:00 peak has cleared. Clinic hours (DEMO): 08:00–17:00.
  General Outpatient (GOPD) at Mercy Gate Hospital (DEMO): 22 people waiting, about 3h 40m before your turn. You would be number 73, position 23 in line. Estimated wait 3h 40m — over 2 hours, a long queue. Consider arriving at opening time or after the peak, unless the case is urgent. (DEMO data)

[LONG] Lifeline Specialist Hospital (DEMO) — Abuja (General Outpatient (GOPD))
  Queue length: 32 people waiting | Average consult: 10 min | Currently serving: No. 71
  Estimated wait: 5h 20m | Your number: 104 | Your position: 33
  Best time to arrive: Arrive at opening (08:00) for an early number, or after 13:00 once the 10:00–13:00 peak has cleared. Clinic hours (DEMO): 08:00–20:00.
  General Outpatient (GOPD) at Lifeline Specialist Hospital (DEMO): 32 people waiting, about 5h 20m before your turn. You would be number 104, position 33 in line. Estimated wait 5h 20m — over 2 hours, a long queue. Consider arriving at opening time or after the peak, unless the case is urgent. (DEMO data)

[LONG] Hopewell General Hospital (DEMO) — Abuja (General Outpatient (GOPD))
  Queue length: 40 people waiting | Average consult: 9 min | Currently serving: No. 88
  Estimated wait: 6h 00m | Your number: 129 | Your position: 41
  Best time to arrive: Arrive at opening (08:00) for an early number, or after 11:00 once the 08:00–11:00 peak has cleared. Clinic hours (DEMO): 08:00–16:00.
  General Outpatient (GOPD) at Hopewell General Hospital (DEMO): 40 people waiting, about 6h 00m before your turn. You would be number 129, position 41 in line. Estimated wait 6h 00m — over 2 hours, a long queue. Consider arriving at opening time or after the peak, unless the case is urgent. (DEMO data)

Shortest wait: General Outpatient (GOPD) at Greenfield Health Centre (DEMO) — 30m (3 people waiting).

What to do:
  - Triage (Routine): Join the General Outpatient queue (or the specialist queue — eye, dental, antenatal — if that is what you need). Routine cases are seen in number order.
  - When to arrive: After the morning peak has cleared — the 'best time to arrive' shown for each clinic below — or at opening time to take an early number. Avoid arriving in the middle of the peak if you can.
  - What to bring: Your ID, your hospital card, previous test results or prescriptions, a list of medicines you take, and money or your insurance card for tests and drugs.
  - This is DEMO data — these clinics are fictional and the queue lengths, consult times and opening patterns are made up. It cannot tell you how long a real queue is.
  - In a real emergency, go to the nearest hospital or call for help — do not rely on a queue estimate.
  - Queues change through the day: a short queue in the morning can be long by midday, so phone the clinic to confirm before travelling.
```

All clinic names, queue lengths, consult times, queue numbers and
opening patterns in the examples are fictional DEMO data. No real
hospital or clinic is named.

## Project structure

```
clinicqueue/
├── checker.py             # queue engine (all logic lives here)
├── cli.py                 # command-line interface
├── app.py                 # web UI (stdlib http.server, port 8013)
├── tests/
│   └── test_checker.py
├── requirements.txt       # empty — standard library only
├── LICENSE
└── README.md
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## What this cannot do

- **There is no live queue data source for this.** No public
  registry, API or government system publishes real-time queue
  lengths or wait times for Nigerian public hospitals, so this tool
  cannot query one. It searches only its own built-in list.
- **All data is fictional DEMO data.** The nine clinics, their
  names, queue lengths, consult times, queue numbers, opening
  hours and peak-hour patterns were invented for this project so
  the queue logic can be demonstrated and tested. No real hospital,
  clinic, person or organisation is named anywhere in this
  project.
- **It cannot tell you how long a real queue is.** A SHORT verdict
  here means "short in the fictional demo data", nothing more.
  Real queues change minute by minute, and only the hospital
  itself knows how many people are actually waiting.
- **It cannot book, reserve or hold a place in a queue**, and it
  cannot phone a hospital for you. In a real emergency, go to the
  nearest hospital or call for help — do not rely on a queue
  estimate.
- **It is not medical advice.** The triage guidance is general
  information about which queue to join and what to bring; it
  cannot judge how serious a condition is. If you are unsure,
  treat it as urgent and get seen today.

## Notes and limits

- The wait estimate is a simple, explained formula (people waiting
  × average consult time). It is an estimate, not a promise — one
  slow case can push the whole queue back, and a queue that is
  short in the morning can be long by midday.
- Opening hours and peak patterns are demo patterns, not real
  clinic hours — they do not account for public holidays, staff
  shortages or clinics closing early.
- Everything runs locally. Nothing you enter is sent anywhere.

## License

MIT — see [LICENSE](LICENSE).
