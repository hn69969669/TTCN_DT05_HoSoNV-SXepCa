"""German statutory holidays. Local exceptions are explicit branch settings."""

from datetime import date, timedelta


STATES = {"BW", "BY", "BE", "BB", "HB", "HH", "HE", "MV", "NI", "NW", "RP", "SL", "SN", "ST", "SH", "TH"}


def easter(year):
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return date(year, month, day + 1)


def holidays(year, state, *, local_corpus_christi=False, local_assumption=False, augsburg_peace=False):
    if state not in STATES or not 2020 <= year <= 2099:
        raise ValueError("Cần bang hợp lệ và năm 2020–2099; ngoài phạm vi cần bổ sung lịch lễ đã xác minh.")
    sunday = easter(year)
    result = {date(year, m, d): name for m, d, name in (
        (1, 1, "Neujahr"), (5, 1, "Tag der Arbeit"), (10, 3, "Tag der Deutschen Einheit"),
        (12, 25, "1. Weihnachtstag"), (12, 26, "2. Weihnachtstag"),
    )}
    for offset, name in ((-2, "Karfreitag"), (1, "Ostermontag"), (39, "Christi Himmelfahrt"), (50, "Pfingstmontag")):
        result[sunday + timedelta(days=offset)] = name
    if state in {"BW", "BY", "ST"}:
        result[date(year, 1, 6)] = "Heilige Drei Könige"
    if state == "BE" or state == "MV" and year >= 2023:
        result[date(year, 3, 8)] = "Internationaler Frauentag"
    if state == "BB":
        result[sunday] = "Ostersonntag"
        result[sunday + timedelta(days=49)] = "Pfingstsonntag"
    if state in {"BW", "BY", "HE", "NW", "RP", "SL"} or state in {"SN", "TH"} and local_corpus_christi:
        result[sunday + timedelta(days=60)] = "Fronleichnam"
    if state == "SL" or state == "BY" and local_assumption:
        result[date(year, 8, 15)] = "Mariä Himmelfahrt"
    if state == "BY" and augsburg_peace:
        result[date(year, 8, 8)] = "Augsburger Friedensfest"
    if state == "TH":
        result[date(year, 9, 20)] = "Weltkindertag"
    if state in {"BB", "HB", "HH", "MV", "NI", "SN", "ST", "SH", "TH"}:
        result[date(year, 10, 31)] = "Reformationstag"
    if state in {"BW", "BY", "NW", "RP", "SL"}:
        result[date(year, 11, 1)] = "Allerheiligen"
    if state == "SN":
        before = date(year, 11, 22)
        result[before - timedelta(days=(before.weekday() - 2) % 7)] = "Buß- und Bettag"
    if state == "BE" and year in {2020, 2025}:
        result[date(year, 5, 8)] = "Tag der Befreiung"
    return result


def shift_holidays(shift, year):
    branch = getattr(shift, "branch", None)
    state = shift.federal_state if branch is None else branch.federal_state
    flags = {name: getattr(branch, name, False) for name in ("local_corpus_christi", "local_assumption", "augsburg_peace")}
    return holidays(year, state, **flags)
