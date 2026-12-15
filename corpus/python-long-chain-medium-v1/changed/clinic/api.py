"""Request handlers for the clinic's pages."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import date, datetime, timedelta

from clinic.availability import Availability
from clinic.catalogue import KINDS, needs_of
from clinic.changelog import ChangeLog
from clinic.clock import ClinicClock
from clinic.desk import Desk
from clinic.diary import Diary, Visit
from clinic.offers import OfferDesk
from clinic.people import Directory, Role, User, require_role
from clinic.records import PatientRecords
from clinic.recurrence import Weekly, describe
from clinic.reminders import Messenger, Reminders
from clinic.reports import clinic_report
from clinic.rooms import Room
from clinic.rules import check_notice, earliest_start
from clinic.serializers import entry_data, offer_data, visible_to, visit_data
from clinic.series import SeriesDesk
from clinic.settings import ClinicSettings
from clinic.waitlist import Waitlist

MAX_REPORT_WEEKS = 53


class ClinicApi:
    """Every caller is a signed-in member of staff, and any of them may run the diary.

    Page handlers all take the user first, so that the web layer can call them alike.

    The web layer answers "not found" to a KeyError, "forbidden" to NotAllowed, and shows
    the text of a ValueError or Unavailable to the user. It reports OfferClosed as an offer
    that is no longer open.
    """

    def __init__(
        self,
        directory: Directory,
        rooms: Sequence[Room],
        diary: Diary,
        messenger: Messenger,
        now: Callable[[], datetime],
        settings: ClinicSettings | None = None,
    ) -> None:
        settings = settings or ClinicSettings()
        self._directory = directory
        self._rooms = {room.id: room for room in rooms}
        self._diary = diary
        self._now = now
        self._clock = ClinicClock(settings.zone)
        self._desk = Desk(diary, rooms, self._clock, settings)
        self._series = SeriesDesk(self._desk, diary, self._clock)
        self._availability = Availability(diary, rooms, self._clock, settings)
        self._waitlist = Waitlist()
        self._offers = OfferDesk(
            self._waitlist, self._desk, directory, diary, self._clock, settings
        )
        self._reminders = Reminders(diary, directory, messenger, self._clock, settings)
        self._records = PatientRecords(diary)
        self._changes = ChangeLog(self._clock)

    def _changed(self, user: User, action: str, visit: Visit) -> dict[str, object]:
        """Log a change and return the visit as the user may see it."""
        self._changes.record(user, action, visit, self._now())
        return visible_to(user, visit_data(visit, self._clock))

    def open_times(
        self, user: User, patient_id: str, clinician_id: str, kind_id: str, day: date
    ) -> list[str]:
        """When the patient could start this kind of visit, leaving out times too soon to book."""
        kind = KINDS[kind_id]
        starts = self._availability.starts(
            self._directory.clinician(clinician_id),
            needs_of(kind, self._directory.patient(patient_id)),
            day,
        )
        earliest = earliest_start(kind, self._now())
        return [f"{self._clock.local(start):%H:%M}" for start in starts if start >= earliest]

    def book(
        self, user: User, patient_id: str, clinician_id: str, kind_id: str, start: str
    ) -> dict[str, object]:
        kind = KINDS[kind_id]
        moment = self._clock.read(start)
        check_notice(kind, moment, self._now())
        visit = self._desk.book(
            self._directory.clinician(clinician_id),
            self._directory.patient(patient_id),
            kind,
            moment,
        )
        return self._changed(user, "booked", visit)

    def book_series(
        self,
        user: User,
        patient_id: str,
        clinician_id: str,
        kind_id: str,
        start: str,
        *,
        every: int,
        count: int,
    ) -> dict[str, object]:
        """Book repeating visits and return them with the line for the patient's card."""
        kind = KINDS[kind_id]
        first = self._clock.read(start)
        check_notice(kind, first, self._now())
        visits = self._series.book(
            self._directory.clinician(clinician_id),
            self._directory.patient(patient_id),
            kind,
            Weekly(first, every, count),
        )
        return {
            "card": describe(self._clock.local(first), every, count),
            "visits": [self._changed(user, "booked", visit) for visit in visits],
        }

    def cancel(self, user: User, visit_id: str) -> dict[str, object]:
        """Cancel a visit and offer its time to the waitlist."""
        now = self._now()
        visit = self._desk.cancel(visit_id, now)
        offer = self._offers.offer_time(
            visit.clinician_id, visit.start, self._rooms[visit.room_id], now
        )
        return {
            "visit": self._changed(user, "cancelled", visit),
            "offer": offer_data(offer, self._clock) if offer else None,
        }

    def record_arrival(self, user: User, visit_id: str, arrived: bool) -> dict[str, object]:
        visit = self._desk.record_arrival(visit_id, arrived, self._now())
        return self._changed(user, visit.status.value, visit)

    def day_list(self, user: User, day: date) -> list[dict[str, object]]:
        visits = self._diary.between(*self._clock.span(day, day))
        return [visible_to(user, visit_data(visit, self._clock)) for visit in visits]

    def recent_changes(self, user: User) -> list[dict[str, object]]:
        """The activity panel shown beside the day list."""
        return [
            {
                "at": self._clock.local(change.at).isoformat(),
                "by": change.by,
                "action": change.action,
                "visit": change.details,
            }
            for change in self._changes.latest()
        ]

    def write_note(self, user: User, visit_id: str, text: str) -> dict[str, object]:
        visit = self._records.write_note(user, visit_id, text)
        return self._changed(user, "updated", visit)

    def patient_history(self, user: User, patient_id: str) -> list[dict[str, object]]:
        visits = self._records.history(user, patient_id)
        return [visit_data(visit, self._clock) for visit in visits]

    def join_waitlist(
        self, user: User, patient_id: str, clinician_id: str, kind_id: str
    ) -> dict[str, object]:
        entry = self._waitlist.join(
            self._directory.patient(patient_id),
            self._directory.clinician(clinician_id),
            KINDS[kind_id],
        )
        return entry_data(entry)

    def leave_waitlist(self, user: User, entry_id: str) -> None:
        self._waitlist.leave(entry_id)

    def waitlist(self, user: User) -> dict[str, list[dict[str, object]]]:
        """The queue in order, and the offers waiting for an answer."""
        offers = self._waitlist.open_offers(self._now())
        return {
            "entries": [entry_data(entry) for entry in self._waitlist.entries()],
            "offers": [offer_data(offer, self._clock) for offer in offers],
        }

    def accept_offer(self, user: User, offer_id: str) -> dict[str, object]:
        visit = self._offers.accept(offer_id, self._now())
        return self._changed(user, "booked", visit)

    def decline_offer(self, user: User, offer_id: str) -> dict[str, object] | None:
        """Turn an offer down and return the one made to the next patient, if any."""
        offer = self._offers.decline(offer_id, self._now())
        return offer_data(offer, self._clock) if offer else None

    def set_gap(self, user: User, clinician_id: str, minutes: int) -> None:
        require_role(user, Role.MANAGER)
        self._directory.set_gap(clinician_id, minutes)

    def set_reminder(self, user: User, patient_id: str, hours: int) -> None:
        self._directory.set_reminder(patient_id, hours)

    def send_reminders(self) -> int:
        """Text patients about coming visits; the scheduler calls this every hour."""
        return self._reminders.send_due(self._now())

    def attendance_report(self, user: User, first: date, weeks: int) -> dict[str, object]:
        """Attendance for whole weeks, beginning with the one that holds the first day."""
        require_role(user, Role.MANAGER)
        if not 1 <= weeks <= MAX_REPORT_WEEKS:
            raise ValueError(f"a report covers from 1 to {MAX_REPORT_WEEKS} weeks")
        monday = first - timedelta(days=first.weekday())
        span = self._clock.span(monday, monday + timedelta(weeks=weeks, days=-1))
        return clinic_report(self._diary.between(*span), monday, weeks, self._clock)
