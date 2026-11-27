"""Signed snapshots for forms that must not overwrite newer database values."""

from datetime import UTC

from django.core import signing

from .models import DRAFT_SCHEDULE_FIELDS


SHIFT_STATE_SALT = "lichca.shift-edit"
SUNDAY_STATE_SALT = "lichca.sunday-baseline"


def shift_state(shift):
    values = {"id": shift.pk, "status": shift.status}
    for field in DRAFT_SCHEDULE_FIELDS:
        value = getattr(shift, field)
        values[field] = value.astimezone(UTC).isoformat() if hasattr(value, "astimezone") else value
    return values


def shift_edit_token(shift):
    return signing.dumps(shift_state(shift), salt=SHIFT_STATE_SALT, compress=True)


def sunday_state(employee_id, year, records):
    return {
        "employee": employee_id,
        "year": year,
        "days": {record.sunday_date.isoformat(): record.worked_elsewhere for record in records},
    }


def sunday_edit_token(employee_id, year, records):
    return signing.dumps(sunday_state(employee_id, year, records), salt=SUNDAY_STATE_SALT, compress=True)
