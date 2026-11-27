"""Signed snapshots for forms that must not overwrite newer database values."""

from datetime import UTC

from django.core import signing

from .models import DRAFT_SCHEDULE_FIELDS


SHIFT_STATE_SALT = "lichca.shift-edit"
SUNDAY_STATE_SALT = "lichca.sunday-baseline"
EMPLOYEE_STATE_SALT = "lichca.employee-edit"
EVIDENCE_STATE_SALT = "lichca.evidence-edit"


def shift_state(shift):
    values = {"id": shift.pk, "status": shift.status}
    for field in DRAFT_SCHEDULE_FIELDS:
        value = getattr(shift, field)
        values[field] = value.astimezone(UTC).isoformat() if hasattr(value, "astimezone") else value
    return values


def shift_edit_token(shift):
    return signing.dumps(shift_state(shift), salt=SHIFT_STATE_SALT, compress=True)


def employee_state(employee, workplace_ids=None):
    if workplace_ids is None:
        workplace_ids = employee.employeebranch_set.values_list("branch_id", flat=True)
    return {
        "id": employee.pk,
        "code": employee.code,
        "display_name": employee.display_name,
        "home_branch": employee.home_branch_id,
        "started_on": employee.started_on.isoformat(),
        "active": employee.active,
        "workplaces": sorted(workplace_ids),
    }


def employee_edit_token(employee, workplace_ids=None):
    return signing.dumps(employee_state(employee, workplace_ids), salt=EMPLOYEE_STATE_SALT, compress=True)


def evidence_state(evidence):
    return {
        "id": evidence.pk,
        "employee": evidence.employee_id,
        "evidence_type": evidence.evidence_type_id,
        "issued_on": evidence.issued_on.isoformat(),
        "valid_from": evidence.valid_from.isoformat(),
        "valid_until": evidence.valid_until.isoformat() if evidence.valid_until is not None else None,
        "reference": evidence.reference,
        "verified_by": evidence.verified_by_id,
    }


def evidence_edit_token(evidence):
    return signing.dumps(evidence_state(evidence), salt=EVIDENCE_STATE_SALT, compress=True)


def sunday_state(employee_id, year, records):
    return {
        "employee": employee_id,
        "year": year,
        "days": {record.sunday_date.isoformat(): record.worked_elsewhere for record in records},
    }


def sunday_edit_token(employee_id, year, records):
    return signing.dumps(sunday_state(employee_id, year, records), salt=SUNDAY_STATE_SALT, compress=True)
