"""What clinicians write about visits."""

from __future__ import annotations

from dataclasses import replace

from clinic.diary import Diary, Visit
from clinic.people import Role, User, require_role

MAX_NOTE = 2_000


class PatientRecords:
    """Open to clinicians only."""

    def __init__(self, diary: Diary) -> None:
        self._diary = diary

    def write_note(self, user: User, visit_id: str, text: str) -> Visit:
        """Replace the visit's note."""
        require_role(user, Role.CLINICIAN)
        if len(text) > MAX_NOTE:
            raise ValueError(f"a note can have up to {MAX_NOTE} characters")
        visit = replace(self._diary.get(visit_id), note=text)
        self._diary.save([visit])
        return visit

    def history(self, user: User, patient_id: str) -> list[Visit]:
        """The patient's visits, or an empty list for someone who has had none."""
        require_role(user, Role.CLINICIAN)
        return self._diary.for_patient(patient_id)
