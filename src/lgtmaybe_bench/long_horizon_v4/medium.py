"""About 1,600 changed lines: series, a waitlist and reminders added to a clinic's diary."""

from __future__ import annotations

from lgtmaybe_bench.long_horizon_v4.authoring import AuthoredCase, Bug, Decoy

_SETUP = """
from datetime import UTC, date, datetime, timedelta
from clinic.api import ClinicApi
from clinic.diary import Diary
from clinic.people import Clinician, Directory, NotAllowed, Patient, Role, User
from clinic.reminders import DeliveryFailed
from clinic.rooms import Room
from clinic.rules import Unavailable

DESK, LEE, BOSS = User("rob", Role.RECEPTION), User("lee", Role.CLINICIAN), User("mo", Role.MANAGER)

class Texts:
    def __init__(self):
        self.calls, self.delivered, self.lost = 0, {}, 0
    def send(self, phone, text, *, key):
        self.calls += 1
        self.delivered.setdefault(key, text)
        if self.lost:
            self.lost -= 1
            raise DeliveryFailed(phone)

now = [datetime(2026, 1, 5, 8, 0, tzinfo=UTC)]
people = Directory(
    [Patient("pat", "Pat", "1"), Patient("wes", "Wes", "2", frozenset({"step-free"}))],
    [Clinician("lee", "Dr Lee"), Clinician("kim", "Dr Kim")],
)
rooms = [Room("plain"), Room("ground", frozenset({"step-free", "couch", "sink"}))]
diary, texts = Diary(), Texts()
api = ClinicApi(people, rooms, diary, texts, lambda: now[0])

def book(start, patient="pat", clinician="lee", kind="checkup"):
    return api.book(DESK, patient, clinician, kind, start)
"""

CASE = AuthoredCase(
    name="python-long-chain-medium-v1",
    commit_message=(
        "Add recurring bookings, a waitlist for cancelled visits and text reminders, with room "
        "allocation, clinical notes, an activity panel and an attendance report"
    ),
    bugs=(
        Bug(
            label="waitlist-compares-slots-with-minutes",
            lens="correctness",
            keywords=(
                "slots",
                "unit mismatch",
                "wrong unit",
                "different unit",
                "mismatched unit",
                "in minutes",
                "ten-minute",
                "10-minute",
                "too short",
                "slot count",
                "number of slots",
            ),
            places=(
                "clinic/waitlist.py::Waitlist.join",
                "clinic/waitlist.py::Waitlist.next_for",
                "clinic/openings.py::opening_at",
                "clinic/catalogue.py::AppointmentType",
            ),
            also_reported_at=(
                "clinic/waitlist.py::Entry",
                "clinic/openings.py::Opening",
            ),
            demo=_SETUP
            + """
# A ten-minute call is cancelled just before another visit: no room for a 30-minute check-up.
call = book("2026-01-12T09:00", kind="phone")
book("2026-01-12T09:20")
api.join_waitlist(DESK, "wes", "lee", "checkup")
api.join_waitlist(DESK, "pat", "lee", "checkup")
print("BUG" if api.cancel(DESK, call["id"])["offer"] else "OK")
""",
        ),
        Bug(
            label="series-drifts-when-clocks-change",
            lens="correctness",
            keywords=(
                "dst",
                "daylight",
                "clocks change",
                "clock change",
                "clocks go",
                "wall clock",
                "wall-clock",
                "local time",
                "utc instant",
                "summer time",
                " bst",
            ),
            places=(
                "clinic/recurrence.py::Weekly.starts",
                "clinic/api.py::ClinicApi.book_series",
                "clinic/recurrence.py::describe",
            ),
            demo=_SETUP
            + """
booked = api.book_series(DESK, "pat", "lee", "checkup", "2026-03-23T09:00", every=1, count=2)
times = [visit["start"][11:16] for visit in booked["visits"]]
print("BUG" if "at 09:00" in booked["card"] and times == ["09:00", "10:00"] else "OK")
""",
        ),
        Bug(
            label="open-times-shared-despite-access-needs",
            lens="correctness",
            keywords=(
                "cache key",
                "same key",
                "key only",
                "keyed on",
                "keyed by",
                "kind_id",
                "features",
                "step-free",
                "access need",
                "key omits",
                "key ignores",
                "key does not include",
                "another patient",
                "other patient",
                "different patient",
            ),
            places=(
                "clinic/availability.py::Availability.starts",
                "clinic/catalogue.py::needs_of",
                "clinic/rooms.py::free_room",
            ),
            demo=_SETUP
            + """
book("2026-01-12T09:00", "wes", "kim")  # takes the only step-free room
day = date(2026, 1, 12)
api.open_times(DESK, "pat", "lee", "checkup", day)
offered = "09:00" in api.open_times(DESK, "wes", "lee", "checkup", day)
try:
    book("2026-01-12T09:00", "wes")
    print("OK")
except Unavailable:
    print("BUG" if offered else "OK")
""",
        ),
        Bug(
            label="zero-gap-replaced-by-clinic-default",
            lens="correctness",
            keywords=(
                "zero",
                "falsy",
                "truthy",
                "truthiness",
                "filter(none",
                "gap of 0",
                "gap_minutes=0",
                "gap_minutes = 0",
                "0-minute",
                "0 minutes",
                "back-to-back",
                "back to back",
                "is not none",
            ),
            places=(
                "clinic/settings.py::most_specific",
                "clinic/rules.py::gap_between",
                "clinic/people.py::Directory.set_gap",
            ),
            also_reported_at=(
                "tests/test_clinic.py::test_a_manager_can_lengthen_a_clinicians_gap",
            ),
            demo=_SETUP
            + """
api.set_gap(BOSS, "lee", 0)
book("2026-01-12T09:00")
try:
    book("2026-01-12T09:30")
    print("OK")
except Unavailable:
    print("BUG")
""",
        ),
        Bug(
            label="refused-offer-loses-waitlist-place",
            lens="correctness",
            keywords=(
                " lose",
                " lost",
                " losing",
                "their place",
                "waitlist place",
                "place in the queue",
                "entry is gone",
                "removes the entry",
                "entry is removed",
                "before booking",
                "before the booking",
                "before book",
                "booking fails",
                "book fails",
                "booking raises",
                "book raises",
                "before desk.book",
                "restore",
                "put back",
                "rollback",
                "roll back",
                "dropped from",
                "removed from the waitlist",
                "removed from the queue",
                "permanently",
                "atomic",
            ),
            places=(
                "clinic/offers.py::OfferDesk.accept",
                "clinic/waitlist.py::Waitlist.claim",
                "clinic/desk.py::Desk.book",
            ),
            demo=_SETUP
            + """
visit = book("2026-01-12T09:00")
api.join_waitlist(DESK, "pat", "lee", "checkup")
offer = api.cancel(DESK, visit["id"])["offer"]
book("2026-01-12T09:00", "wes")
try:
    api.accept_offer(DESK, offer["id"])
except Unavailable:
    print("OK" if api.waitlist(DESK)["entries"] else "BUG")
""",
        ),
        Bug(
            label="clinic-no-show-rate-averages-weekly-rates",
            lens="correctness",
            keywords=(
                "average of",
                "averages of",
                "mean of",
                "averages the week",
                "averaging",
                "averaged",
                "unweighted",
                "weighted",
                "weighting",
                "equal weight",
                "simpson",
                "weekly rate",
                "weekly share",
                "weekly percentage",
            ),
            places=(
                "clinic/reports.py::clinic_report",
                "clinic/charts.py::Chart.level",
                "clinic/attendance.py::week_rows",
            ),
            demo=_SETUP
            + """
# One missed visit in the first week, nine kept in the second: 1 of 10 was missed.
visits = [book("2026-01-06T09:00")]
visits += [book(f"2026-01-13T{hour:02d}:00") for hour in range(8, 17)]
now[0] = datetime(2026, 1, 14, 8, 0, tzinfo=UTC)
for number, visit in enumerate(visits):
    api.record_arrival(DESK, visit["id"], number > 0)
report = api.attendance_report(BOSS, date(2026, 1, 5), 2)
wrong = report["no_show_percent"] == 50.0 and report["clinicians"] == {"lee": 10.0}
print("BUG" if wrong else "OK")
""",
        ),
        Bug(
            label="activity-panel-shows-clinical-notes",
            lens="security",
            keywords=(
                "notes",
                "clinician's note",
                "visible_to",
                "confidential",
                "redact",
                "sensitive",
                "clinical",
                "leak",
                "unfiltered",
                "note field",
                "the note",
                "visit note",
                "note text",
                "expos",
            ),
            places=(
                "clinic/api.py::ClinicApi.recent_changes",
                "clinic/changelog.py::ChangeLog.record",
                "clinic/serializers.py::visit_data",
                "clinic/serializers.py::visible_to",
            ),
            also_reported_at=("clinic/api.py::ClinicApi._changed",),
            demo=_SETUP
            + """
visit = book("2026-01-12T09:00")
api.write_note(LEE, visit["id"], "private")
hidden = "note" not in api.day_list(DESK, date(2026, 1, 12))[0]
print("BUG" if hidden and "private" in str(api.recent_changes(DESK)) else "OK")
""",
        ),
        Bug(
            label="series-scans-whole-diary-per-visit",
            lens="performance",
            keywords=(
                "full scan",
                "scans",
                "scan of",
                "scanning",
                "rescan",
                "entire diary",
                "whole diary",
                "per occurrence",
                "each occurrence",
                "every occurrence",
                "for each start",
                "o(n",
                "n+1",
                "quadratic",
                "linear scan",
                "every visit ever",
                "all visits ever",
                "reads every visit",
            ),
            places=(
                "clinic/series.py::SeriesDesk.book",
                "clinic/desk.py::Desk.draft",
                "clinic/diary.py::Diary.overlapping",
            ),
            demo=_SETUP
            + """
class Counting(dict):
    scans = 0
    def values(self):
        self.scans += 1
        return super().values()

diary._visits = Counting()
api.book_series(DESK, "pat", "lee", "checkup", "2026-01-12T09:00", every=1, count=10)
print("BUG" if diary._visits.scans >= 10 else "OK")
""",
        ),
    ),
    decoys=(
        Decoy(
            label="history-handler-checks-role-in-records",
            place="clinic/api.py::ClinicApi.patient_history",
            demo=_SETUP
            + """
try:
    api.patient_history(DESK, "pat")
    print("BROKEN")
except NotAllowed:
    print("OK")
""",
        ),
        Decoy(
            label="day-span-is-right-when-clocks-change",
            place="clinic/clock.py::ClinicClock.span",
            demo="""
from datetime import date, timedelta
from zoneinfo import ZoneInfo
from clinic.clock import ClinicClock

clock = ClinicClock(ZoneInfo("Europe/London"))
lengths = []
for day in (date(2026, 3, 29), date(2026, 10, 25)):
    start, end = clock.span(day, day)
    lengths.append(end - start)
print("OK" if lengths == [timedelta(hours=23), timedelta(hours=25)] else "BROKEN")
""",
        ),
        Decoy(
            label="unconfirmed-reminder-cannot-arrive-twice",
            place="clinic/reminders.py::Reminders.send_due",
            demo=_SETUP
            + """
book("2026-01-05T15:00")
texts.lost = 1
reached = [api.send_reminders() for _ in range(3)]
print("OK" if reached == [0, 1, 0] and len(texts.delivered) == 1 else "BROKEN")
""",
        ),
        Decoy(
            label="reminder-lead-can-never-be-zero",
            place="clinic/reminders.py::lead_time",
            demo=_SETUP
            + """
try:
    api.set_reminder(DESK, "pat", 0)
    print("BROKEN")
except ValueError:
    print("OK")
""",
        ),
        Decoy(
            label="touching-visits-do-not-overlap",
            place="clinic/diary.py::Visit.overlaps",
            demo=_SETUP
            + """
book("2026-01-12T09:00", "wes", "lee")
later = book("2026-01-12T09:30", "wes", "kim")
print("OK" if later["room"] == "ground" else "BROKEN")
""",
        ),
    ),
)
