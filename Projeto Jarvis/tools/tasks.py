"""
tools/tasks.py - Lista de Tarefas Acadêmicas (Funcionalidade 3.3)
=================================================================
Gerencia tarefas do estudante com suporte a prioridades e status.
Armazenamento em JSON.

Estrutura do JSON:
{
  "tasks": [
    {
      "id":         1,
      "title":      "Estudar Redes Neurais",
      "created_at": "2025-06-01T14:30:00",
      "done":       false,
      "done_at":    null,
      "priority":   "normal"    ← "baixa" | "normal" | "alta"
    },
    ...
  ],
  "next_id": 2
}
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import TASKS_FILE
from logger import logger



# Helpers de persistência

def _load_tasks() -> dict:
    """Lê o arquivo JSON de tarefas. Cria estrutura padrão se não existir."""
    path = Path(TASKS_FILE)
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError:
            logger.warning("tasks.json corrompido — recriando.")
    return {"tasks": [], "next_id": 1}


def _save_tasks(data: dict) -> None:
    """Persiste as tarefas no arquivo JSON."""
    with open(TASKS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _status_icon(done: bool) -> str:
    return "✅" if done else "⬜"



# Adicionar tarefa

def add_task(title: str, priority: str = "normal") -> str:
    """
    Adiciona uma nova tarefa à lista.

    Args:
        title:    Descrição da tarefa.
        priority: 'baixa', 'normal' ou 'alta'.

    Returns:
        Mensagem de confirmação com o ID gerado.
    """
    if not title.strip():
        return "❌ A descrição da tarefa não pode ser vazia."

    priority = priority.lower()
    if priority not in ("baixa", "normal", "alta"):
        priority = "normal"

    data   = _load_tasks()
    task_id = data["next_id"]

    task = {
        "id":         task_id,
        "title":      title.strip(),
        "created_at": _now_iso(),
        "done":       False,
        "done_at":    None,
        "priority":   priority,
    }

    data["tasks"].append(task)
    data["next_id"] += 1
    _save_tasks(data)

    logger.info(f"Tarefa #{task_id} criada: '{title}'")
    priority_icon = {"baixa": "🔵", "normal": "🟡", "alta": "🔴"}.get(priority, "🟡")
    return f"✅ Tarefa #{task_id} adicionada: '{title}' {priority_icon} [{priority}]"



# Listar tarefas

def list_tasks(show_done: bool = True) -> str:
    """
    Lista todas as tarefas com status e prioridade.

    Args:
        show_done: Se False, oculta tarefas já concluídas.

    Returns:
        String formatada com todas as tarefas.
    """
    data  = _load_tasks()
    tasks = data["tasks"]

    if not tasks:
        return "📋 Lista de tarefas vazia. Use 'adicionar tarefa' para começar."

    # Ordena: pendentes primeiro (por prioridade), depois concluídas
    priority_order = {"alta": 0, "normal": 1, "baixa": 2}
    pending   = sorted(
        [t for t in tasks if not t["done"]],
        key=lambda t: priority_order.get(t.get("priority", "normal"), 1),
    )
    completed = [t for t in tasks if t["done"]]

    lines = ["📋 Lista de Tarefas:", ""]

    # Tarefas pendentes
    if pending:
        lines.append("  [ Pendentes ]")
        for t in pending:
            icon     = _status_icon(t["done"])
            p_icon   = {"baixa": "🔵", "normal": "🟡", "alta": "🔴"}.get(
                t.get("priority", "normal"), "🟡"
            )
            lines.append(f"  {icon} #{t['id']:03d}  {p_icon}  {t['title']}")
        lines.append("")

    # Tarefas concluídas (opcional)
    if completed and show_done:
        lines.append("  [ Concluídas ]")
        for t in completed:
            done_at = t.get("done_at", "")[:10] if t.get("done_at") else "?"
            lines.append(
                f"  ✅ #{t['id']:03d}  {t['title']}  ← concluída em {done_at}"
            )

    total     = len(tasks)
    done_count = len(completed)
    lines.append("")
    lines.append(f"  Resumo: {done_count}/{total} concluídas")
    return "\n".join(lines)



# Concluir tarefa

def complete_task(task_id: int) -> str:
    """
    Marca uma tarefa como concluída.

    Args:
        task_id: ID numérico da tarefa (conforme exibido em list_tasks).

    Returns:
        Mensagem de confirmação ou erro se ID não encontrado.
    """
    data  = _load_tasks()
    tasks = data["tasks"]

    for task in tasks:
        if task["id"] == task_id:
            if task["done"]:
                return f"ℹ️  Tarefa #{task_id} já estava concluída."
            task["done"]    = True
            task["done_at"] = _now_iso()
            _save_tasks(data)
            logger.info(f"Tarefa #{task_id} concluída: '{task['title']}'")
            return f"✅ Tarefa #{task_id} '{task['title']}' marcada como concluída!"

    return f"❌ Tarefa #{task_id} não encontrada. Use 'listar tarefas' para ver os IDs."



# Remover tarefa 

def remove_task(task_id: int) -> str:
    """
    Remove permanentemente uma tarefa pelo ID.

    Args:
        task_id: ID numérico da tarefa.

    Returns:
        Mensagem de confirmação ou erro.
    """
    data  = _load_tasks()
    tasks = data["tasks"]

    for i, task in enumerate(tasks):
        if task["id"] == task_id:
            removed = tasks.pop(i)
            _save_tasks(data)
            logger.info(f"Tarefa #{task_id} removida: '{removed['title']}'")
            return f"🗑️  Tarefa #{task_id} '{removed['title']}' removida."

    return f"❌ Tarefa #{task_id} não encontrada."
