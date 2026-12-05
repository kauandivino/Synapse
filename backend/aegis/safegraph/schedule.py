"""Horário de funcionamento: "aberto agora" e próxima abertura (horário de Brasília, UTC−3).

O Brasil não adota horário de verão desde 2019; feriados não são considerados
(declarado ao lado do horário). Serviços sem horário publicado ficam como
"não confirmado" — nunca são apresentados como abertos.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from ..contracts.knowledge import ScheduleWindow, ServiceRecord

BRT = timezone(timedelta(hours=-3), "BRT")
_WEEKDAYS = ("segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo")


def now_brt() -> datetime:
    return datetime.now(BRT)


def _minutes(hhmm: str) -> int:
    hours, minutes = hhmm.split(":")
    return int(hours) * 60 + int(minutes)


def _window_open(window: ScheduleWindow, weekday: int, minute: int) -> bool:
    start, end = _minutes(window.open), _minutes(window.close)
    if start < end:
        return weekday in window.days and start <= minute < end
    # atravessa a meia-noite: começa num dia listado e termina no dia seguinte
    previous_day = (weekday - 1) % 7
    return (weekday in window.days and minute >= start) or (previous_day in window.days and minute < end)


def is_open(service: ServiceRecord, when: datetime) -> bool | None:
    if service.is_24h:
        return True
    if not service.schedule:
        return None
    local = when.astimezone(BRT)
    minute = local.hour * 60 + local.minute
    return any(_window_open(w, local.weekday(), minute) for w in service.schedule)


def next_opening(service: ServiceRecord, when: datetime) -> datetime | None:
    if not service.schedule:
        return None
    local = when.astimezone(BRT)
    candidates = []
    for offset in range(0, 8):
        day = (local + timedelta(days=offset)).date()
        weekday = (local.weekday() + offset) % 7
        for window in service.schedule:
            if weekday not in window.days:
                continue
            start = _minutes(window.open)
            moment = datetime(day.year, day.month, day.day, start // 60, start % 60, tzinfo=BRT)
            if moment > local:
                candidates.append(moment)
    return min(candidates) if candidates else None


def opening_note(service: ServiceRecord, when: datetime) -> tuple[bool | None, str]:
    status = is_open(service, when)
    if service.is_24h:
        return True, "Atende 24 horas"
    if status is None:
        return None, "Horário não confirmado"
    partial = " (dias não informados pela fonte)" if service.schedule_confidence == "parcial" else ""
    if status:
        return True, f"Aberto agora{partial}"
    upcoming = next_opening(service, when)
    if upcoming is None:
        return False, "Fechado agora"
    local = when.astimezone(BRT)
    delta_days = (upcoming.date() - local.date()).days
    day = "hoje" if delta_days == 0 else "amanhã" if delta_days == 1 else _WEEKDAYS[upcoming.weekday()]
    return False, f"Fechado agora · abre {day} às {upcoming:%H:%M}{partial}"
