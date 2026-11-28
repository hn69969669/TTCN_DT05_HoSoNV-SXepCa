from datetime import UTC

from django import template
from django.utils import timezone
from lichca.legal_rules import work_intervals

register = template.Library()


@register.filter
def branch_datetime(value):
    if value is None:
        return ""
    local = timezone.localtime(value, timezone.get_default_timezone())
    offset = local.strftime("%z")
    return f"{local:%d/%m/%Y %H:%M} UTC{offset[:3]}:{offset[3:]}"


@register.filter
def branch_shift_range(shift):
    tz = timezone.get_default_timezone()
    start = timezone.localtime(shift.start_at, tz)
    end = timezone.localtime(shift.end_at, tz)
    repeated_hour = any(value.replace(fold=0).utcoffset() != value.replace(fold=1).utcoffset() for value in (start, end))
    if start.utcoffset() != end.utcoffset() or repeated_hour:
        return f"{branch_datetime(shift.start_at)} – {branch_datetime(shift.end_at)}"
    if start.date() == end.date():
        return f"{start:%d/%m/%Y %H:%M} – {end:%H:%M}"
    return f"{start:%d/%m/%Y %H:%M} – {end:%d/%m/%Y %H:%M}"


@register.filter
def elapsed_time(shift):
    seconds = (shift.end_at.astimezone(UTC) - shift.start_at.astimezone(UTC)).total_seconds()
    minutes, seconds = divmod(seconds, 60)
    suffix = f" {seconds:g} giây" if seconds else ""
    return f"{minutes:.0f} phút{suffix}"


@register.filter
def working_time(shift):
    seconds = sum((end - start).total_seconds() for start, end in work_intervals(shift))
    minutes, seconds = divmod(seconds, 60)
    return f"{minutes:.0f} phút" + (f" {seconds:g} giây" if seconds else "")
