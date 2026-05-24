"""
config.py - Configurações centrais do JARVIS Acadêmico
======================================================
Centraliza todas as configurações do sistema para fácil manutenção.
"""

import os
from pathlib import Path


# DIRETÓRIOS BASE

BASE_DIR        = Path(__file__).parent
DATA_DIR        = BASE_DIR / "data"
DOCUMENTS_DIR   = DATA_DIR / "documents"
EMBEDDINGS_DIR  = DATA_DIR / "embeddings"
LOGS_DIR        = BASE_DIR / "logs"

for directory in [DOCUMENTS_DIR, EMBEDDINGS_DIR, LOGS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)


# LLM — Gemma 3 12B via OpenAI-compat API

LLM_BASE_URL    = "https://llm.liaufms.org/v1/gemma-3-12b-it"
LLM_API_KEY     = os.getenv("JARVIS_API_KEY", "Cxt2ftLF7d3mHS2JdiFqB-eSDAQeZvFATPXPs02lV9A")
LLM_MODEL       = "google/gemma-3-12b-it"
LLM_TEMPERATURE = 0.2                   
LLM_MAX_TOKENS  = 1024


# RAG

EMBEDDING_MODEL   = "all-MiniLM-L6-v2"  
CHUNK_SIZE        = 500                  
CHUNK_OVERLAP     = 80                   
TOP_K_CHUNKS      = 8                    
FAISS_INDEX_FILE  = str(EMBEDDINGS_DIR / "faiss.index")
METADATA_FILE     = str(EMBEDDINGS_DIR / "metadata.json")

# AGENDA E TAREFAS

AGENDA_FILE = str(DATA_DIR / "agenda.json")
TASKS_FILE  = str(DATA_DIR / "tasks.json")

# LOGS
LOG_FILE       = str(LOGS_DIR / "jarvis.log")
LOG_LEVEL = "WARNING"
LOG_MAX_BYTES  = 5 * 1024 * 1024      
LOG_BACKUP_COUNT = 3                  
