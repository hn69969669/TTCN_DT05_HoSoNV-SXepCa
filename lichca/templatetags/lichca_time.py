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
