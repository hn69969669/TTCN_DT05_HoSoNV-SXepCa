"""Replay a completed batch while the caller holds ScheduleGate."""
import json
from datetime import UTC
from hashlib import sha256
from uuid import UUID

from django.core import signing
from django.core.exceptions import ValidationError

from .models import Shift, ShiftBatchReceipt
from .state_tokens import SHIFT_BATCH_CREATE_SALT


def batch_receipt(actor, token, branch, start_at, end_at, breaks, items):
    try:
        payload = signing.loads(token, salt=SHIFT_BATCH_CREATE_SALT)
        nonce = payload["nonce"]
        if payload["actor"] != actor.pk or UUID(hex=nonce).hex != nonce:
            raise ValueError
    except (signing.BadSignature, KeyError, TypeError, ValueError) as exc:
        raise ValidationError("Biểu mẫu xếp ca không hợp lệ. Hãy mở lại màn hình xếp ca.") from exc

    def iso(value):
        return value.astimezone(UTC).isoformat()

    fingerprint = [
        actor.pk, branch.pk, iso(start_at), iso(end_at),
        [[iso(start), iso(end)] for start, end in breaks],
        [[position.pk, count, list(codes)] for position, count, codes in items],
    ]
    digest = sha256(json.dumps(fingerprint, separators=(",", ":")).encode()).hexdigest()
    receipt = ShiftBatchReceipt.objects.filter(pk=nonce).first()
    existing = None
    if receipt is not None:
        if receipt.request_digest != digest:
            raise ValidationError("Biểu mẫu này đã lưu một nhóm ca khác. Hãy mở biểu mẫu mới nếu muốn tạo thêm.")
        codes = json.loads(receipt.shift_codes)
        shifts = Shift.objects.in_bulk(codes, field_name="code")
        if len(shifts) != len(codes):
            raise ValidationError("Nhóm ca đã được lưu và sau đó có ca bị xóa. Không tạo lại nhóm ca từ biểu mẫu cũ.")
        existing = [shifts[code] for code in codes]
    return nonce, digest, existing


def record_batch_receipt(nonce, digest, shifts):
    ShiftBatchReceipt.objects.create(
        nonce=nonce, request_digest=digest, shift_codes=json.dumps([shift.code for shift in shifts]),
    )
