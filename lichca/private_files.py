"""Private attachments: never expose a media URL; downloads pass through a scoped view."""

from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.storage import FileSystemStorage
from django.db.models.fields.files import FieldFile
from django.utils.deconstruct import deconstructible


MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024
CONTENT_TYPES = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


@deconstructible
class PrivateEvidenceStorage(FileSystemStorage):
    def __init__(self):
        super().__init__(location=settings.PRIVATE_EVIDENCE_ROOT)

    def url(self, name):
        raise ValueError("Private evidence has no public URL.")


def attachment_path(instance, filename):
    return f"submissions/{uuid4().hex}{Path(filename).suffix.lower()}"


def validate_attachment(upload):
    if not upload:
        return
    suffix = Path(upload.name).suffix.lower()
    if suffix not in CONTENT_TYPES:
        raise ValidationError("Chỉ nhận ảnh JPG, PNG hoặc PDF.", code="ATTACHMENT_FORMAT")
    if upload.size > MAX_ATTACHMENT_BYTES:
        raise ValidationError("Tệp tối đa 5 MB.", code="ATTACHMENT_SIZE")
    stored = isinstance(upload, FieldFile) and upload._committed
    if stored:
        upload.open("rb")
    try:
        upload.seek(0)
        data = upload.read(MAX_ATTACHMENT_BYTES + 1)
    finally:
        if stored:
            upload.close()
        else:
            upload.seek(0)
    if len(data) > MAX_ATTACHMENT_BYTES:
        raise ValidationError("Tệp tối đa 5 MB.", code="ATTACHMENT_SIZE")
    valid = (
        suffix == ".pdf" and data.startswith(b"%PDF-") and b"%%EOF" in data[-1024:]
        or suffix == ".png" and data.startswith(b"\x89PNG\r\n\x1a\n") and data[12:16] == b"IHDR" and data[-8:-4] == b"IEND"
        or suffix in {".jpg", ".jpeg"} and data.startswith(b"\xff\xd8\xff") and data.endswith(b"\xff\xd9")
    )
    if not valid:
        raise ValidationError("Nội dung tệp không khớp định dạng ảnh/PDF đã chọn.", code="ATTACHMENT_FORMAT")
