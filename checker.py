"""ClinicQueue — core queue lookup for public hospital queues (DEMO data).

What this tool does:
  1. Searches a built-in DEMO list of fictional hospitals and clinics
     for a department's queue (general outpatient, emergency,
     paediatrics, antenatal, dental, eye, laboratory or pharmacy).
  2. Shows the current queue length and an estimated wait time for
     each department, worked out as queue length x average consult
     time.
  3. Gives you a queue number and your position in line if you
     joined the queue now.
  4. Gives triage guidance — emergency, urgent or routine — saying
     which queue to join, when to arrive, and what to bring.
  5. Suggests a "best time to arrive" for each clinic, from its
     DEMO opening hours and peak-hour pattern.

What it does NOT do: there is no live queue data source for Nigerian
public hospitals, and this tool does not contact any hospital,
registry or government system. Every clinic in the built-in list is
fictional and labelled DEMO, and every queue length, consult time
and opening pattern is made up. A result here cannot tell you how
long a real queue is. In a real emergency, go to the nearest
hospital or call for help — do not rely on a queue estimate.

Wait-time estimate (explained in full in ``estimate_wait``):
  estimated wait = people already waiting x average consult time
  Your queue number = number currently being seen
                       + people already waiting + 1
  Your position in line = people already waiting + 1

Verdicts, from the estimated wait:
  SHORT    — under 30 minutes
  MODERATE — 30 to 120 minutes
  LONG     — over 120 minutes
"""

from __future__ import annotations

from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Departments
# ---------------------------------------------------------------------------

DEPARTMENTS = (
    "general outpatient",
    "emergency",
    "paediatrics",
    "antenatal",
    "dental",
    "eye",
    "laboratory",
    "pharmacy",
)

DEPARTMENT_LABELS = {
    "general outpatient": "General Outpatient (GOPD)",
    "emergency": "Emergency",
    "paediatrics": "Paediatrics",
    "antenatal": "Antenatal",
    "dental": "Dental",
    "eye": "Eye",
    "laboratory": "Laboratory",
    "pharmacy": "Pharmacy",
}

# Free-text spellings the user may type, mapped to a canonical key.
DEPARTMENT_ALIASES = {
    "general outpatient": "general outpatient",
    "general": "general outpatient",
    "gopd": "general outpatient",
    "outpatient": "general outpatient",
    "opd": "general outpatient",
    "general out-patient": "general outpatient",
    "emergency": "emergency",
    "a&e": "emergency",
    "accident and emergency": "emergency",
    "paediatrics": "paediatrics",
    "pediatrics": "paediatrics",
    "children": "paediatrics",
    "child": "paediatrics",
    "antenatal": "antenatal",
    "maternity": "antenatal",
    "pregnancy": "antenatal",
    "dental": "dental",
    "dentist": "dental",
    "teeth": "dental",
    "eye": "eye",
    "ophthalmology": "eye",
    "laboratory": "laboratory",
    "lab": "laboratory",
    "pharmacy": "pharmacy",
    "drugs": "pharmacy",
    "dispensary": "pharmacy",
}


def normalise_department(value: str | None) -> str:
    """Return the canonical department key for a user-supplied value.

    Raises ValueError for anything that is not a recognised department.
    """
    cleaned = str(value or "").strip().lower()
    if cleaned in DEPARTMENT_ALIASES:
        return DEPARTMENT_ALIASES[cleaned]
    raise ValueError(
        f"Unknown department: {value!r}. Choose one of: "
        + ", ".join(DEPARTMENTS)
        + "."
    )


# ---------------------------------------------------------------------------
# Triage levels
# ---------------------------------------------------------------------------

TRIAGE_LEVELS = ("emergency", "urgent", "routine")

TRIAGE_LABELS = {
    "emergency": "Emergency",
    "urgent": "Urgent",
    "routine": "Routine",
}

TRIAGE_ALIASES = {
    "emergency": "emergency",
    "emergencies": "emergency",
    "critical": "emergency",
    "life-threatening": "emergency",
    "urgent": "urgent",
    "serious": "urgent",
    "soon": "urgent",
    "routine": "routine",
    "regular": "routine",
    "normal": "routine",
    "check-up": "routine",
    "checkup": "routine",
    "follow-up": "routine",
}


def normalise_triage(value: str | None) -> str:
    """Return the canonical triage level for a user-supplied value.

    Raises ValueError for anything that is not a recognised level.
    """
    cleaned = str(value or "").strip().lower()
    if cleaned in TRIAGE_ALIASES:
        return TRIAGE_ALIASES[cleaned]
    raise ValueError(
        f"Unknown triage level: {value!r}. Choose one of: "
        + ", ".join(TRIAGE_LEVELS)
        + " (emergency, urgent, or routine)."
    )


# Triage guidance: which queue to join, when to arrive, what to bring.
# This is general guidance for a demo tool, not medical advice.
TRIAGE_GUIDANCE = {
    "emergency": {
        "which_queue": (
            "Go straight to the Emergency queue now. Do not join the "
            "general outpatient queue — tell the triage nurse at the "
            "door that it is an emergency."
        ),
        "when_to_arrive": (
            "Now. Do not wait for a quieter time — an emergency is "
            "seen as soon as staff are free, whatever the queue looks "
            "like."
        ),
        "what_to_bring": (
            "Your ID, any referral letter, a list of medicines you "
            "take, any allergy list, and your health insurance card "
            "if you have one. Bring someone with you if you can."
        ),
        "note": (
            "Emergency means things like heavy bleeding, difficulty "
            "breathing, chest pain, a serious injury, or being "
            "unconscious. If you cannot reach a hospital quickly, "
            "call for help first."
        ),
    },
    "urgent": {
        "which_queue": (
            "Join the General Outpatient queue today, and tell the "
            "triage nurse it is urgent — urgent cases are usually "
            "moved up the queue."
        ),
        "when_to_arrive": (
            "As early as you can today — at opening time if possible, "
            "so you take an early number before the queue grows."
        ),
        "what_to_bring": (
            "Your ID, your hospital card or previous test results if "
            "you have them, a list of medicines you take, and money "
            "or your insurance card for tests and drugs."
        ),
        "note": (
            "Urgent means a problem that needs seeing today but is "
            "not life-threatening — for example a high fever that "
            "will not come down, severe pain, or a wound that needs "
            "dressing."
        ),
    },
    "routine": {
        "which_queue": (
            "Join the General Outpatient queue (or the specialist "
            "queue — eye, dental, antenatal — if that is what you "
            "need). Routine cases are seen in number order."
        ),
        "when_to_arrive": (
            "After the morning peak has cleared — the 'best time to "
            "arrive' shown for each clinic below — or at opening "
            "time to take an early number. Avoid arriving in the "
            "middle of the peak if you can."
        ),
        "what_to_bring": (
            "Your ID, your hospital card, previous test results or "
            "prescriptions, a list of medicines you take, and money "
            "or your insurance card for tests and drugs."
        ),
        "note": (
            "Routine means check-ups, follow-ups, repeat "
            "prescriptions and problems that have been going on for "
            "a while without getting worse. It can usually wait a "
            "day or two for a shorter queue."
        ),
    },
}


def triage_guidance(level: str) -> dict[str, str]:
    """Return the guidance text for one triage level.

    Raises ValueError for an unknown level.
    """
    key = normalise_triage(level)
    return dict(TRIAGE_GUIDANCE[key])


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------


@dataclass
class Department:
    """One department queue inside a fictional DEMO clinic."""

    name: str  # canonical department key, see DEPARTMENTS
    queue_length: int  # people already waiting (demo figure)
    avg_consult_minutes: int  # average minutes per patient (demo figure)
    currently_serving: int  # queue number currently being seen (demo)


@dataclass
class Clinic:
    """One fictional hospital/clinic in the DEMO list."""

    name: str  # always ends with "(DEMO)" — fictional, invented name
    area: str  # town/area the fictional clinic is placed in
    opens: str  # opening time, e.g. "08:00" (demo pattern)
    closes: str  # closing time, e.g. "16:00" (demo pattern)
    peak_start: str  # morning peak begins (demo pattern)
    peak_end: str  # morning peak ends (demo pattern)
    departments: list[Department] = field(default_factory=list)


@dataclass
class QueueResult:
    """One department queue, with its wait estimate and your place."""

    clinic: Clinic
    department: Department
    queue_length: int
    wait_minutes: int  # estimated wait from queue x consult time
    your_number: int  # queue number you would be given if you joined now
    position: int  # your place in line (1 = next to be seen)
    verdict: str  # SHORT / MODERATE / LONG
    reason: str  # plain-language explanation of the verdict


@dataclass
class QueueSearchResult:
    """The full result of one queue search."""

    hospital_query: str | None
    department: str | None
    triage: str | None
    results: list[QueueResult] = field(default_factory=list)
    advice: list[str] = field(default_factory=list)

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def shortest_wait(self) -> QueueResult | None:
        return self.results[0] if self.results else None


# ---------------------------------------------------------------------------
# DEMO clinic list (fictional data)
# ---------------------------------------------------------------------------
# *** DEMO DATA — fictional clinics for demonstration only. ***
# These clinics do not exist. Their names were invented for this
# project, their queue lengths, consult times, queue numbers and
# opening/peak patterns are made up, and they must never be treated
# as real queue information. The towns (Keffi, Abuja, Lafia,
# Makurdi) are real places used only to make the demo feel concrete;
# no real hospital or clinic in any of them is named here.

DEMO_CLINICS: list[Clinic] = [
    Clinic(
        name="Unity Care Hospital (DEMO)",
        area="Keffi",
        opens="08:00",
        closes="16:00",
        peak_start="08:00",
        peak_end="10:00",
        departments=[
            Department("general outpatient", 18, 10, 42),
            Department("emergency", 4, 15, 12),
            Department("paediatrics", 9, 12, 27),
            Department("antenatal", 12, 8, 31),
        ],
    ),
    Clinic(
        name="Sunrise Medical Centre (DEMO)",
        area="Keffi",
        opens="07:30",
        closes="17:00",
        peak_start="07:30",
        peak_end="09:30",
        departments=[
            Department("general outpatient", 25, 8, 58),
            Department("dental", 6, 20, 15),
            Department("eye", 8, 15, 20),
        ],
    ),
    Clinic(
        name="Greenfield Health Centre (DEMO)",
        area="Keffi",
        opens="09:00",
        closes="15:00",
        peak_start="09:00",
        peak_end="11:00",
        departments=[
            Department("general outpatient", 3, 10, 9),
            Department("laboratory", 5, 6, 14),
            Department("pharmacy", 11, 4, 33),
        ],
    ),
    Clinic(
        name="Lifeline Specialist Hospital (DEMO)",
        area="Abuja",
        opens="08:00",
        closes="20:00",
        peak_start="10:00",
        peak_end="13:00",
        departments=[
            Department("emergency", 7, 15, 21),
            Department("general outpatient", 32, 10, 71),
            Department("paediatrics", 14, 12, 40),
            Department("dental", 2, 20, 6),
        ],
    ),
    Clinic(
        name="Hopewell General Hospital (DEMO)",
        area="Abuja",
        opens="08:00",
        closes="16:00",
        peak_start="08:00",
        peak_end="11:00",
        departments=[
            Department("general outpatient", 40, 9, 88),
            Department("antenatal", 20, 8, 45),
            Department("eye", 15, 12, 36),
            Department("laboratory", 10, 5, 22),
        ],
    ),
    Clinic(
        name="Graceview Specialist Hospital (DEMO)",
        area="Abuja",
        opens="07:00",
        closes="18:00",
        peak_start="07:00",
        peak_end="09:00",
        departments=[
            Department("general outpatient", 11, 10, 25),
            Department("emergency", 2, 15, 5),
            Department("paediatrics", 6, 12, 18),
        ],
    ),
    Clinic(
        name="New Dawn Clinic (DEMO)",
        area="Lafia",
        opens="08:30",
        closes="16:30",
        peak_start="08:30",
        peak_end="10:30",
        departments=[
            Department("general outpatient", 7, 10, 16),
            Department("pharmacy", 4, 4, 12),
            Department("antenatal", 9, 8, 20),
        ],
    ),
    Clinic(
        name="Mercy Gate Hospital (DEMO)",
        area="Makurdi",
        opens="08:00",
        closes="17:00",
        peak_start="09:00",
        peak_end="12:00",
        departments=[
            Department("general outpatient", 22, 10, 50),
            Department("emergency", 5, 15, 14),
            Department("dental", 10, 20, 24),
            Department("eye", 3, 15, 8),
        ],
    ),
    Clinic(
        name="Harmony Community Clinic (DEMO)",
        area="Lafia",
        opens="09:00",
        closes="14:00",
        peak_start="09:00",
        peak_end="10:00",
        departments=[
            Department("general outpatient", 5, 10, 11),
            Department("paediatrics", 4, 12, 9),
            Department("laboratory", 2, 6, 5),
        ],
    ),
]


# ---------------------------------------------------------------------------
# Wait-time estimate and verdicts
# ---------------------------------------------------------------------------


def estimate_wait(queue_length: int, avg_consult_minutes: int) -> int:
    """Estimated wait in minutes: people waiting x consult time.

    If 18 people are waiting and each consult takes 10 minutes on
    average, the person joining now waits about 180 minutes before
    their turn starts. It is an estimate, not a promise — one slow
    case can push the whole queue back.
    """
    if queue_length < 0:
        raise ValueError(
            f"Queue length cannot be negative, got {queue_length!r}."
        )
    if avg_consult_minutes < 0:
        raise ValueError(
            "Average consult time cannot be negative, "
            f"got {avg_consult_minutes!r}."
        )
    return queue_length * avg_consult_minutes


def format_wait(minutes: int) -> str:
    """Format a wait in minutes as e.g. "45m" or "3h 00m"."""
    if minutes < 60:
        return f"{minutes}m"
    hours, rest = divmod(minutes, 60)
    return f"{hours}h {rest:02d}m"


def verdict_for_wait(wait_minutes: int) -> tuple[str, str]:
    """Return (verdict, reason) for an estimated wait in minutes.

    SHORT    — under 30 minutes: a short queue, go now.
    MODERATE — 30 to 120 minutes: expect to wait a while.
    LONG     — over 120 minutes: a long queue; consider arriving
        at opening time tomorrow or after the peak, unless the
        case is urgent.
    """
    if wait_minutes < 30:
        return "SHORT", (
            f"Estimated wait {format_wait(wait_minutes)} — under 30 "
            "minutes, a short queue."
        )
    if wait_minutes <= 120:
        return "MODERATE", (
            f"Estimated wait {format_wait(wait_minutes)} — 30 to 120 "
            "minutes, expect to wait a while."
        )
    return "LONG", (
        f"Estimated wait {format_wait(wait_minutes)} — over 2 hours, "
        "a long queue. Consider arriving at opening time or after "
        "the peak, unless the case is urgent."
    )


def queue_number_for(department: Department) -> tuple[int, int]:
    """Return (your_number, position) if you joined this queue now.

    Your number is the number currently being seen, plus the people
    already waiting, plus one for you. Your position is the people
    already waiting plus one — position 1 means you are next.
    """
    your_number = (
        department.currently_serving + department.queue_length + 1
    )
    position = department.queue_length + 1
    return your_number, position


def best_arrival_time(clinic: Clinic) -> str:
    """Suggest the best time to arrive at one clinic (DEMO pattern).

    From the clinic's DEMO opening and peak-hour pattern: either be
    at the door at opening time to take an early number, or arrive
    after the morning peak has cleared.
    """
    return (
        f"Arrive at opening ({clinic.opens}) for an early number, or "
        f"after {clinic.peak_end} once the {clinic.peak_start}–"
        f"{clinic.peak_end} peak has cleared. "
        f"Clinic hours (DEMO): {clinic.opens}–{clinic.closes}."
    )


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------


def search_queues(hospital: str | None = None,
                  department: str | None = None,
                  triage: str | None = None) -> QueueSearchResult:
    """Search the DEMO clinic list for a department queue.

    ``hospital`` matches part of a clinic name or area
    (case-insensitive, e.g. "unity" or "keffi"); leave it out to
    search all DEMO clinics. ``department`` is a department key or
    alias (e.g. "gopd", "eye", "lab"); leave it out for every
    department. ``triage`` is "emergency", "urgent" or "routine"
    and adds that level's guidance to the result.

    Results are ranked shortest estimated wait first. Raises
    ValueError for an unknown department or triage level.
    """
    dept_key = None
    if department is not None:
        dept_key = normalise_department(department)
    triage_key = None
    if triage is not None:
        triage_key = normalise_triage(triage)
    query = (hospital or "").strip().lower()

    results: list[QueueResult] = []
    for clinic in DEMO_CLINICS:
        if query and query not in clinic.name.lower() \
                and query not in clinic.area.lower():
            continue
        for dept in clinic.departments:
            if dept_key is not None and dept.name != dept_key:
                continue
            wait = estimate_wait(dept.queue_length,
                                 dept.avg_consult_minutes)
            your_number, position = queue_number_for(dept)
            verdict, reason = verdict_for_wait(wait)
            results.append(QueueResult(
                clinic=clinic,
                department=dept,
                queue_length=dept.queue_length,
                wait_minutes=wait,
                your_number=your_number,
                position=position,
                verdict=verdict,
                reason=(
                    f"{DEPARTMENT_LABELS[dept.name]} at {clinic.name}: "
                    f"{dept.queue_length} people waiting, about "
                    f"{format_wait(wait)} before your turn. "
                    f"You would be number {your_number}, position "
                    f"{position} in line. {reason} (DEMO data)"
                ),
            ))

    # Rank: shortest estimated wait first; ties break on clinic name.
    results.sort(key=lambda r: (r.wait_minutes, r.clinic.name))

    return QueueSearchResult(
        hospital_query=hospital,
        department=dept_key,
        triage=triage_key,
        results=results,
        advice=_advice(results, triage_key),
    )


def _advice(results: list[QueueResult],
            triage: str | None) -> list[str]:
    base = [
        "This is DEMO data — these clinics are fictional and the "
        "queue lengths, consult times and opening patterns are made "
        "up. It cannot tell you how long a real queue is.",
        "In a real emergency, go to the nearest hospital or call "
        "for help — do not rely on a queue estimate.",
        "Queues change through the day: a short queue in the "
        "morning can be long by midday, so phone the clinic to "
        "confirm before travelling.",
    ]
    if triage is not None:
        guidance = TRIAGE_GUIDANCE[triage]
        base = [
            f"Triage ({TRIAGE_LABELS[triage]}): {guidance['which_queue']}",
            f"When to arrive: {guidance['when_to_arrive']}",
            f"What to bring: {guidance['what_to_bring']}",
        ] + base
    if not results:
        return [
            "No DEMO clinic or department matches that search. Try "
            "a different hospital name, area or department.",
        ] + base
    return base
