"""
tools/agenda.py - Agenda Acadêmica (Funcionalidade 3.2)
=======================================================
Gerencia horários de aulas, provas e eventos acadêmicos.
Armazenamento em JSON para simplicidade e portabilidade.

Estrutura do JSON:
{
  "events": [
    {
      "id":       "uuid4",
      "type":     "aula" | "prova" | "evento",
      "subject":  "Inteligência Artificial",
      "date":     "2025-06-10",        ← YYYY-MM-DD
      "time":     "14:00",             ← HH:MM (opcional)
      "location": "Sala 203",          ← opcional
      "notes":    "Capítulo 5-7"       ← opcional
    },
    ...
  ]
}
"""

import json
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import AGENDA_FILE
from logger import logger


# Helpers de persistência

def _load_agenda() -> dict:
    """Lê o arquivo JSON da agenda. Cria estrutura vazia se não existir."""
    path = Path(AGENDA_FILE)
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError:
            logger.warning("agenda.json corrompido — recriando.")
    return {"events": []}


def _save_agenda(data: dict) -> None:
    """Persiste a agenda no arquivo JSON."""
    with open(AGENDA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _today() -> date:
    return datetime.now().date()


def _parse_date(date_str: str) -> Optional[date]:
    """Converte string 'YYYY-MM-DD' para objeto date. Retorna None se inválido."""
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


def _format_event(event: dict) -> str:
    """Formata um evento para exibição amigável."""
    parts = [
        f"📅 {event.get('date', '?')}",
        f"⏰ {event.get('time', 'Sem horário')}",
        f"📚 {event.get('subject', 'Sem título')}",
        f"🏷️  Tipo: {event.get('type', '?').capitalize()}",
    ]
    if event.get("location"):
        parts.append(f"📍 {event['location']}")
    if event.get("notes"):
        parts.append(f"📝 {event['notes']}")
    return " | ".join(parts)


# Consulta de hoje

def get_today_schedule() -> str:
    """
    Retorna todos os eventos agendados para o dia atual.

    Returns:
        String formatada com os eventos de hoje, ou mensagem de agenda vazia.
    """
    today_str = _today().isoformat()
    data   = _load_agenda()
    events = [e for e in data["events"] if e.get("date") == today_str]

    if not events:
        return f"Nenhum evento na agenda para hoje ({today_str})."

   
    events.sort(key=lambda e: e.get("time") or "99:99")

    lines = [f"📆 Agenda de hoje — {today_str}:", ""]
    for ev in events:
        lines.append(f"  • {_format_event(ev)}")
    return "\n".join(lines)



# Consulta da semana


def get_week_schedule() -> str:
    """
    Retorna todos os eventos da semana atual (segunda a domingo).

    Returns:
        String formatada com os eventos da semana.
    """
    today      = _today()
    # Início da semana = segunda-feira
    start_week = today - timedelta(days=today.weekday())
    end_week   = start_week + timedelta(days=6)

    data   = _load_agenda()
    events = []
    for ev in data["events"]:
        ev_date = _parse_date(ev.get("date", ""))
        if ev_date and start_week <= ev_date <= end_week:
            events.append(ev)

    if not events:
        return (
            f"Nenhum evento na semana de "
            f"{start_week.isoformat()} a {end_week.isoformat()}."
        )

    events.sort(key=lambda e: (e.get("date", ""), e.get("time") or "99:99"))

    lines = [
        f"📆 Agenda semanal — {start_week.isoformat()} a {end_week.isoformat()}:",
        "",
    ]
    current_date = None
    for ev in events:
        if ev.get("date") != current_date:
            current_date = ev.get("date")
            # Mostra o dia da semana em português
            ev_date_obj = _parse_date(current_date)
            day_name    = _weekday_pt(ev_date_obj) if ev_date_obj else current_date
            lines.append(f"\n  [{day_name} — {current_date}]")
        lines.append(f"    • {_format_event(ev)}")
    return "\n".join(lines)



# Verificação de provas

def check_exam(date_str: Optional[str] = None) -> str:
    """
    Verifica se há prova em uma data específica.

    Args:
        date_str: Data no formato 'YYYY-MM-DD'. Se None, usa amanhã.

    Returns:
        String descrevendo as provas encontradas (ou ausência delas).
    """
    if date_str is None:
        target = _today() + timedelta(days=1)
        date_str = target.isoformat()
    else:
        target = _parse_date(date_str)
        if target is None:
            return f"Data inválida: '{date_str}'. Use o formato YYYY-MM-DD."

    data  = _load_agenda()
    exams = [
        e for e in data["events"]
        if e.get("date") == date_str and e.get("type") == "prova"
    ]

    if not exams:
        return f"Nenhuma prova agendada para {date_str}."

    lines = [f"⚠️  Provas em {date_str}:", ""]
    for ex in exams:
        lines.append(f"  🎓 {_format_event(ex)}")
    return "\n".join(lines)


# 3.2-D  Gerenciamento de eventos (add/remove — para uso interno e testes)

def add_event(
    subject:  str,
    date_str: str,
    event_type: str = "aula",
    time:     Optional[str] = None,
    location: Optional[str] = None,
    notes:    Optional[str] = None,
) -> str:
    """
    Adiciona um novo evento à agenda.

    Args:
        subject:    Nome da disciplina ou evento.
        date_str:   Data (YYYY-MM-DD).
        event_type: 'aula', 'prova' ou 'evento'.
        time:       Horário no formato HH:MM.
        location:   Local do evento.
        notes:      Observações adicionais.

    Returns:
        Mensagem de confirmação.
    """
    if _parse_date(date_str) is None:
        return f"Data inválida: '{date_str}'. Use YYYY-MM-DD."

    data = _load_agenda()
    event = {
        "id":       str(uuid.uuid4()),
        "type":     event_type.lower(),
        "subject":  subject,
        "date":     date_str,
        "time":     time,
        "location": location,
        "notes":    notes,
    }
    data["events"].append(event)
    _save_agenda(data)
    logger.info(f"Evento adicionado: {subject} em {date_str}")
    return f"✅ Evento '{subject}' adicionado para {date_str}."



def _weekday_pt(d: date) -> str:
    """Retorna o nome do dia da semana em português."""
    names = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]
    return names[d.weekday()]
