"""
rag/rag_engine.py - Motor de RAG (Retrieval-Augmented Generation)
=================================================================
Responsabilidades:
  1. Carregar documentos PDF e TXT
  2. Dividir em chunks com sobreposição
  3. Gerar e armazenar embeddings com FAISS
  4. Recuperar chunks relevantes para uma consulta
  5. Gerar resposta aumentada com contexto via LLM

Fluxo:
  Documento → Chunks → Embeddings → FAISS Index
                                        ↓ (busca por similaridade)
  Consulta  → Embedding da query → Top-K Chunks → LLM → Resposta
"""

import json
import os
import re
from pathlib import Path
from typing import Optional

import faiss
import numpy as np
from openai import OpenAI
from sentence_transformers import SentenceTransformer

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    DOCUMENTS_DIR,
    EMBEDDING_MODEL,
    FAISS_INDEX_FILE,
    LLM_API_KEY,
    LLM_BASE_URL,
    LLM_MAX_TOKENS,
    LLM_MODEL,
    LLM_TEMPERATURE,
    METADATA_FILE,
    TOP_K_CHUNKS,
)
from logger import logger


# Inicialização do cliente LLM 

_llm_client = OpenAI(base_url=LLM_BASE_URL, api_key=LLM_API_KEY)

_embed_model: Optional[SentenceTransformer] = None


def _get_embed_model() -> SentenceTransformer:
    """Carrega o modelo de embeddings sob demanda (singleton)."""
    global _embed_model
    if _embed_model is None:
        logger.info(f"Carregando modelo de embeddings: {EMBEDDING_MODEL}")
        _embed_model = SentenceTransformer(EMBEDDING_MODEL)
    return _embed_model


# Carregamento de documentos

def load_documents(directory: str = str(DOCUMENTS_DIR)) -> list[dict]:
    """
    Carrega todos os arquivos PDF e TXT de um diretório.

    Args:
        directory: Caminho para a pasta com os documentos.

    Returns:
        Lista de dicionários com chaves 'source' (nome do arquivo) e 'text'.
    """
    docs: list[dict] = []
    doc_dir = Path(directory)

    if not doc_dir.exists():
        logger.warning(f"Diretório de documentos não encontrado: {doc_dir}")
        return docs

    for filepath in sorted(doc_dir.iterdir()):
        try:
            if filepath.suffix.lower() == ".txt":
                text = _load_txt(filepath)
            elif filepath.suffix.lower() == ".pdf":
                text = _load_pdf(filepath)
            else:
                continue  

            if text.strip():
                docs.append({"source": filepath.name, "text": text})
                logger.info(f"Documento carregado: {filepath.name} ({len(text)} chars)")
            else:
                logger.warning(f"Documento vazio ignorado: {filepath.name}")

        except Exception as exc:
            logger.error(f"Erro ao carregar {filepath.name}: {exc}", exc_info=True)

    logger.info(f"Total de documentos carregados: {len(docs)}")
    return docs


def _load_txt(filepath: Path) -> str:
    """Lê um arquivo de texto simples com detecção automática de encoding."""
    for enc in ("utf-8", "latin-1", "cp1252"):
        try:
            return filepath.read_text(encoding=enc)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Não foi possível decodificar {filepath.name}")


def _load_pdf(filepath: Path) -> str:
    """Extrai texto de um PDF usando pdfplumber."""
    try:
        import pdfplumber
    except ImportError:
        raise ImportError("Instale pdfplumber: pip install pdfplumber")

    pages_text: list[str] = []
    with pdfplumber.open(str(filepath)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                pages_text.append(page_text)
    return "\n".join(pages_text)


# Chunking

def split_chunks(
    documents: list[dict],
    chunk_size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> list[dict]:
    """
    Divide os documentos em chunks de tamanho fixo com sobreposição.

    A sobreposição garante que frases no limite entre chunks não percam
    contexto importante.

    Args:
        documents:  Lista retornada por load_documents().
        chunk_size: Tamanho máximo de cada chunk em caracteres.
        overlap:    Quantos caracteres do chunk anterior são repetidos no próximo.

    Returns:
        Lista de chunks, cada um com: source, chunk_id, text.
    """
    all_chunks: list[dict] = []

    for doc in documents:
        text   = _clean_text(doc["text"])
        source = doc["source"]
        start  = 0
        chunk_id = 0

        while start < len(text):
            end   = min(start + chunk_size, len(text))
            chunk = text[start:end].strip()

            if chunk:  
                all_chunks.append({
                    "source":   source,
                    "chunk_id": f"{source}::{chunk_id}",
                    "text":     chunk,
                })
                chunk_id += 1

            
            start += chunk_size - overlap

    logger.info(f"Total de chunks gerados: {len(all_chunks)}")
    return all_chunks


def _clean_text(text: str) -> str:
    """Remove espaços extras e caracteres de controle indesejados."""
    text = re.sub(r"\r\n|\r", "\n", text)          
    text = re.sub(r"\n{3,}", "\n\n", text)          
    text = re.sub(r"[ \t]{2,}", " ", text)          
    return text.strip()


# Embeddings e índice FAISS

def generate_embeddings(chunks: list[dict]) -> tuple[np.ndarray, list[dict]]:
    """
    Gera embeddings para todos os chunks e os indexa no FAISS.

    Persiste o índice FAISS em disco para reutilização entre sessões.

    Args:
        chunks: Lista retornada por split_chunks().

    Returns:
        Tuple (matriz de embeddings, metadados dos chunks).
    """
    if not chunks:
        logger.warning("Nenhum chunk para gerar embeddings.")
        return np.array([]), []

    model  = _get_embed_model()
    texts  = [c["text"] for c in chunks]

    logger.info(f"Gerando embeddings para {len(texts)} chunks...")
    embeddings = model.encode(
        texts,
        show_progress_bar=True,
        batch_size=32,
        normalize_embeddings=True,   
    ).astype(np.float32)

    
    dimension = embeddings.shape[1]
    index = faiss.IndexFlatIP(dimension)   
    index.add(embeddings)

    
    faiss.write_index(index, FAISS_INDEX_FILE)
    metadata = [{"chunk_id": c["chunk_id"], "source": c["source"], "text": c["text"]}
                for c in chunks]
    with open(METADATA_FILE, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)

    logger.info(f"Índice FAISS salvo em: {FAISS_INDEX_FILE}")
    return embeddings, metadata


def load_index() -> tuple[Optional[faiss.Index], list[dict]]:
    """
    Carrega o índice FAISS e metadados do disco (se existirem).

    Returns:
        Tuple (índice FAISS ou None, lista de metadados).
    """
    if not (Path(FAISS_INDEX_FILE).exists() and Path(METADATA_FILE).exists()):
        logger.warning("Índice FAISS não encontrado. Execute index_documents() primeiro.")
        return None, []

    index = faiss.read_index(FAISS_INDEX_FILE)
    with open(METADATA_FILE, "r", encoding="utf-8") as f:
        metadata = json.load(f)

    logger.info(f"Índice carregado: {index.ntotal} vetores")
    return index, metadata


def index_documents(directory: str = str(DOCUMENTS_DIR)) -> None:
    """
    Pipeline completo: carrega → chunka → indexa.
    Função de conveniência chamada no bootstrap da aplicação.
    """
    docs   = load_documents(directory)
    if not docs:
        logger.warning("Nenhum documento encontrado para indexar.")
        return
    chunks = split_chunks(docs)
    generate_embeddings(chunks)


# Recuperação de chunks relevantes

def retrieve_relevant_chunks(
    query: str,
    top_k: int = TOP_K_CHUNKS,
    index: Optional[faiss.Index] = None,
    metadata: Optional[list[dict]] = None,
) -> list[dict]:
    """
    Recupera os chunks mais relevantes para uma consulta via busca vetorial.

    Args:
        query:    Pergunta ou consulta do usuário.
        top_k:    Número de chunks a retornar.
        index:    Índice FAISS (carregado externamente para performance).
        metadata: Metadados dos chunks (alinhados com o índice).

    Returns:
        Lista de dicts com 'text', 'source' e 'score'.
    """
    if index is None or metadata is None:
        index, metadata = load_index()

    if index is None or index.ntotal == 0:
        logger.warning("Índice vazio — RAG sem contexto.")
        return []

    model = _get_embed_model()
    query_vec = model.encode(
        [query],
        normalize_embeddings=True,
    ).astype(np.float32)

    scores, indices = index.search(query_vec, top_k)

    results: list[dict] = []
    for score, idx in zip(scores[0], indices[0]):
        if idx == -1:               # FAISS retorna -1 quando há menos resultados
            continue
        chunk = metadata[idx].copy()
        chunk["score"] = float(score)
        results.append(chunk)

    logger.debug(f"RAG: {len(results)} chunks recuperados para '{query[:60]}...'")
    return results


# Geração de resposta aumentada


def generate_answer(query: str, context_chunks: list[dict]) -> str:
    """
    Gera uma resposta usando o LLM condicionado ao contexto recuperado.

    Args:
        query:          Pergunta do usuário.
        context_chunks: Chunks retornados por retrieve_relevant_chunks().

    Returns:
        Resposta gerada pelo LLM como string.
    """
    if not context_chunks:
        context_text = "(Nenhum material relevante encontrado no acervo.)"
    else:
        parts = []
        for i, chunk in enumerate(context_chunks, 1):
            parts.append(
                f"[Trecho {i} — Fonte: {chunk['source']}]\n{chunk['text']}"
            )
        context_text = "\n\n".join(parts)

    system_prompt = (
        "Você é o JARVIS Acadêmico, assistente universitário especializado em Tecnologia da Informação. "
        "Responda a pergunta do estudante usando APENAS os trechos fornecidos abaixo. "
        "Se a pergunta for sobre um tema específico como 'banco de dados', use SOMENTE trechos desse tema. "
        "Nunca misture conteúdo de matérias diferentes. "
        "Organize a resposta com títulos em negrito, listas e exemplos quando existirem no material. "
        "Seja completo, claro e direto. Não use 'Olá' no início. "
        "Se o conteúdo não estiver nos trechos, responda: "
        "'Não encontrei esse conteúdo no material. Verifique se o documento foi indexado corretamente.'"
    )

    user_prompt = (
        f"### Contexto do material acadêmico:\n{context_text}\n\n"
        f"### Pergunta do estudante:\n{query}\n\n"
        f"### Resposta:"
    )

    try:
        response = _llm_client.chat.completions.create(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": user_prompt},
            ],
            temperature=LLM_TEMPERATURE,
            max_tokens=LLM_MAX_TOKENS,
        )
        answer = response.choices[0].message.content.strip()
        logger.debug(f"RAG resposta gerada ({len(answer)} chars)")
        return answer

    except Exception as exc:
        logger.error(f"Erro na geração de resposta RAG: {exc}", exc_info=True)
        return f"Erro ao gerar resposta: {exc}"
