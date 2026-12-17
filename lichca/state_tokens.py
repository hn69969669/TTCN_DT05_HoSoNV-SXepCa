"""Signed snapshots for forms that must not overwrite newer database values."""

from datetime import UTC
from uuid import uuid4

from django.core import signing

from .models import DRAFT_SCHEDULE_FIELDS


SHIFT_STATE_SALT = "lichca.shift-edit"
SHIFT_CREATE_SALT = "lichca.shift-create"
SHIFT_BATCH_CREATE_SALT = "lichca.shift-batch-create"
SHIFT_DRAFT_PUBLISH_SALT = "lichca.shift-draft-publish"
SHIFT_ADJUSTMENT_SALT = "lichca.shift-adjustment"
SUNDAY_STATE_SALT = "lichca.sunday-baseline"
EMPLOYEE_STATE_SALT = "lichca.employee-edit"
EVIDENCE_STATE_SALT = "lichca.evidence-edit"
SHIFT_DELETE_SALT = "lichca.shift-delete"


def shift_create_token(actor):
    return signing.dumps({"actor": actor.pk, "nonce": uuid4().hex}, salt=SHIFT_CREATE_SALT)


def shift_batch_create_token(actor):
    return signing.dumps({"actor": actor.pk, "nonce": uuid4().hex}, salt=SHIFT_BATCH_CREATE_SALT)


def shift_state(shift):
    values = {"id": shift.pk, "status": shift.status}
    for field in DRAFT_SCHEDULE_FIELDS:
        value = getattr(shift, field)
        values[field] = value.astimezone(UTC).isoformat() if hasattr(value, "astimezone") else value
    values["breaks"] = [[start.astimezone(UTC).isoformat(), end.astimezone(UTC).isoformat()]
                        for start, end in shift.break_intervals]
    return values


def shift_edit_token(shift):
    return signing.dumps(shift_state(shift), salt=SHIFT_STATE_SALT, compress=True)


def shift_draft_publish_state(shift, assignments):
    return shift_state(shift) | {
        "branch": shift.branch_id,
        "position": shift.position_id,
        "roster": [[row.pk, row.employee_id, row.state] for row in sorted(assignments, key=lambda row: row.pk)],
    }


def shift_draft_publish_token(shift, assignments):
    return signing.dumps(shift_draft_publish_state(shift, assignments), salt=SHIFT_DRAFT_PUBLISH_SALT, compress=True)


def shift_delete_state(shift):
    return shift_state(shift) | {
        "code": shift.code, "branch": shift.branch_id, "position": shift.position_id,
        "published_at": str(shift.published_at), "published_by": shift.published_by_id,
        "roster": list(shift.assignment_set.order_by("pk").values_list(
            "pk", "employee_id", "state", "public_code", "swap_available",
        )),
        "events": list(shift.events.order_by("pk").values_list("pk", flat=True)),
    }


def shift_delete_token(shift):
    # JSON turns tuples into lists, so keep the state canonical on both sides.
    state = shift_delete_state(shift)
    state["roster"] = [list(row) for row in state["roster"]]
    return signing.dumps(state, salt=SHIFT_DELETE_SALT, compress=True)


def shift_adjustment_state(shift, assignments, revision):
    return shift_state(shift) | {
        "revision": revision,
        "roster": [[row.pk, row.state] for row in sorted(assignments, key=lambda row: row.pk)],
    }


def shift_adjustment_token(shift, assignments, revision):
    return signing.dumps(shift_adjustment_state(shift, assignments, revision), salt=SHIFT_ADJUSTMENT_SALT, compress=True)


def employee_state(employee, workplace_ids=None):
    if workplace_ids is None:
        workplace_ids = employee.employeebranch_set.values_list("branch_id", flat=True)
    return {
        "id": employee.pk,
        "code": employee.code,
        "display_name": employee.display_name,
        "home_branch": employee.home_branch_id,
        "started_on": employee.started_on.isoformat(),
        "first_food_activity_on": employee.first_food_activity_on.isoformat() if employee.first_food_activity_on else None,
        "active": employee.active,
        "date_of_birth": str(employee.date_of_birth) if employee.date_of_birth else None,
        "night_worker": employee.night_worker,
        "food_qualification_reference": employee.food_qualification_reference,
        "tariff_reference": employee.tariff_reference,
        "minor_evening_from": str(employee.minor_evening_from) if employee.minor_evening_from else None,
        "minor_evening_until": str(employee.minor_evening_until) if employee.minor_evening_until else None,
        "minor_evening_reference": employee.minor_evening_reference,
        "workplaces": sorted(workplace_ids),
        "positions": sorted(employee.employee_positions.values_list("position_id", flat=True)),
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
        "issuer_kind": evidence.issuer_kind,
        "issuer_name": evidence.issuer_name,
        "participation_documented": evidence.participation_documented,
    }


def evidence_edit_token(evidence):
    return signing.dumps(evidence_state(evidence), salt=EVIDENCE_STATE_SALT, compress=True)


def sunday_state(employee, year, records):
    return {
        "employee": employee.pk,
        "started_on": employee.started_on.isoformat(),
        "year": year,
        "days": {record.sunday_date.isoformat(): record.worked_elsewhere for record in records},
    }


def sunday_edit_token(employee, year, records):
    return signing.dumps(sunday_state(employee, year, records), salt=SUNDAY_STATE_SALT, compress=True)
