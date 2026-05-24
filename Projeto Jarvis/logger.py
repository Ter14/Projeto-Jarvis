"""
logger.py - Sistema de logging estruturado do JARVIS
=====================================================
Configura um logger com saída simultânea em arquivo e console.
Registra chamadas de ferramentas com entrada/saída em formato JSON.
"""

import json
import logging
import logging.handlers
from datetime import datetime
from pathlib import Path

from config import LOG_FILE, LOG_LEVEL, LOG_MAX_BYTES, LOG_BACKUP_COUNT


def get_logger(name: str = "jarvis") -> logging.Logger:
    """
    Retorna (ou cria) o logger principal do JARVIS.

    O logger escreve em dois destinos:
      1. Arquivo rotativo  → logs/jarvis.log  (JSON estruturado)
      2. Console (stderr)  → saída colorida legível pelo humano
    """
    logger = logging.getLogger(name)

    if logger.handlers:
        return logger

    logger.setLevel(getattr(logging, LOG_LEVEL, logging.DEBUG))

    class JsonFormatter(logging.Formatter):
        """Serializa cada registro de log como uma linha JSON."""

        def format(self, record: logging.LogRecord) -> str:
            payload = {
                "ts":      datetime.utcnow().isoformat(timespec="milliseconds") + "Z",
                "level":   record.levelname,
                "logger":  record.name,
                "message": record.getMessage(),
            }
            for field in ("tool", "input", "output", "error"):
                if hasattr(record, field):
                    payload[field] = getattr(record, field)
            return json.dumps(payload, ensure_ascii=False)

    console_fmt = logging.Formatter(
        fmt="%(asctime)s  %(levelname)-8s  %(name)s » %(message)s",
        datefmt="%H:%M:%S",
    )

    Path(LOG_FILE).parent.mkdir(parents=True, exist_ok=True)
    file_handler = logging.handlers.RotatingFileHandler(
        LOG_FILE,
        maxBytes=LOG_MAX_BYTES,
        backupCount=LOG_BACKUP_COUNT,
        encoding="utf-8",
    )
    file_handler.setFormatter(JsonFormatter())
    file_handler.setLevel(logging.DEBUG)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(console_fmt)
    console_handler.setLevel(logging.INFO)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger



logger = get_logger("jarvis")


def log_tool_call(tool_name: str, tool_input: dict, tool_output) -> None:
    """
    Registra uma chamada de ferramenta com entrada e saída estruturadas.

    Args:
        tool_name:   Nome da ferramenta chamada (ex: 'consultar_agenda')
        tool_input:  Dicionário com os argumentos passados à ferramenta
        tool_output: Resultado retornado pela ferramenta (qualquer tipo)
    """
    logger.info(
        f"[TOOL] {tool_name}",
        extra={
            "tool":   tool_name,
            "input":  tool_input,
            "output": tool_output if not isinstance(tool_output, Exception)
                      else str(tool_output),
        },
    )
