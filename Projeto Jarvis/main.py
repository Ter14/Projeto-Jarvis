"""
main.py - Ponto de entrada do JARVIS Acadêmico
===============================================
Fornece dois modos de uso:
  1. CLI interativa  → python main.py
  2. Modo demo       → python main.py --demo
  3. Indexar docs    → python main.py --index

Fluxo de inicialização:
  1. Carrega configurações
  2. Verifica/indexa documentos RAG
  3. Inicia loop de conversa com histórico
"""

import argparse
import os
import sys
from pathlib import Path

# Garante que todos os módulos locais sejam encontrados
sys.path.insert(0, str(Path(__file__).parent))

from config import DOCUMENTS_DIR, FAISS_INDEX_FILE
from logger import logger
from tools.dispatcher import dispatch


# Banner

BANNER = r"""
╔══════════════════════════════════════════════════════╗
║         JARVIS Acadêmico                             ║
║         Assistente Inteligente para Estudantes       ║
║         Powered by Gemma 3 12B + RAG                 ║
╚══════════════════════════════════════════════════════╝
"""

HELP_TEXT = """
Comandos especiais:
  /sair       → Encerra o JARVIS
  /limpar     → Limpa o histórico de conversa
  /indexar    → Re-indexa os documentos do RAG
  /ajuda      → Mostra esta ajuda

"""


# Inicialização do RAG

def ensure_rag_indexed(force: bool = False) -> None:
    """
    Verifica se o índice RAG existe e o cria caso necessário.

    Args:
        force: Se True, re-indexa mesmo que o índice já exista.
    """
    index_exists = Path(FAISS_INDEX_FILE).exists()

    if index_exists and not force:
        logger.info("Índice RAG encontrado — pulando indexação.")
        return

    doc_dir = Path(DOCUMENTS_DIR)
    has_docs = any(
        f.suffix.lower() in (".pdf", ".txt")
        for f in doc_dir.iterdir()
        if f.is_file()
    ) if doc_dir.exists() else False

    if not has_docs:
        print("\n⚠️  Nenhum documento encontrado em data/documents/")
        print("   Execute 'python data/seed_data.py' para criar dados de exemplo.")
        print("   Ou copie seus PDFs/TXTs para a pasta data/documents/\n")
        logger.warning("RAG: sem documentos para indexar.")
        return

    print("\n🔍 Indexando documentos para o RAG (primeira execução)...")
    try:
        from rag.rag_engine import index_documents
        index_documents()
        print("✅ Documentos indexados com sucesso!\n")
    except ImportError as exc:
        print(f"⚠️  Dependência RAG não instalada: {exc}")
        print("   Execute: pip install sentence-transformers faiss-cpu pdfplumber\n")


# Loop de conversa interativa

def interactive_loop() -> None:
    """
    Loop principal da CLI interativa.
    Mantém histórico de conversa para contexto multi-turno.
    """
    print(BANNER)
    print(HELP_TEXT)
    print("─" * 64)
    print("  JARVIS iniciado. Digite sua pergunta ou /ajuda para comandos.")
    print("─" * 64)

    conversation_history: list[dict] = []

    while True:
        try:
            # Prompt colorido com indicador de turno
            user_input = input("\n🎓 Você › ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n\n👋 JARVIS encerrado. Até logo!")
            break

        if not user_input:
            continue

        if user_input.lower() in ("/sair", "/exit", "/quit"):
            print("\n👋 JARVIS encerrado. Bons estudos!")
            break

        elif user_input.lower() in ("/limpar", "/clear"):
            conversation_history.clear()
            print("🧹 Histórico de conversa limpo.")
            continue

        elif user_input.lower() in ("/indexar", "/index"):
            ensure_rag_indexed(force=True)
            continue

        elif user_input.lower() in ("/ajuda", "/help"):
            print(HELP_TEXT)
            continue

        print("\n🤖 JARVIS › ", end="", flush=True)
        try:
            response = dispatch(user_input, conversation_history)
            print(response)

            conversation_history.append({"role": "user",      "content": user_input})
            conversation_history.append({"role": "assistant", "content": response})
            if len(conversation_history) > 20:
                conversation_history = conversation_history[-20:]

        except Exception as exc:
            print(f"\n❌ Erro inesperado: {exc}")
            logger.error(f"Erro no loop interativo: {exc}", exc_info=True)

        print("\n" + "─" * 64)


# Modo de demonstração 

DEMO_QUESTIONS = [
    # Agenda 
    "O que tenho hoje?",
    "Quais são minhas aulas esta semana?",
    "Tenho prova amanhã?",
    # Tarefas
    "Liste minhas tarefas",
    "Adicione a tarefa: estudar RAG e embeddings com prioridade alta",
    "Marque a tarefa 5 como concluída",
    "Mostre a lista de tarefas atualizada",
    # RAG 
    "Explique regressão logística",
    "O que é backpropagation?",
    "Como funciona o mecanismo de atenção nos Transformers?",
]


def run_demo() -> None:
    """
    Executa uma sequência de perguntas pré-definidas para demonstração.
    Útil para testes e avaliação do sistema.
    """
    print(BANNER)
    print("=" * 64)
    print("  MODO DEMO — Executando perguntas de exemplo")
    print("=" * 64)

    conversation_history: list[dict] = []

    for i, question in enumerate(DEMO_QUESTIONS, 1):
        print(f"\n[{i:02d}/{len(DEMO_QUESTIONS)}] 🎓 Pergunta: {question}")
        print("─" * 64)
        print("🤖 JARVIS › ", end="", flush=True)

        try:
            response = dispatch(question, conversation_history)
            print(response)

            conversation_history.append({"role": "user",      "content": question})
            conversation_history.append({"role": "assistant", "content": response})
            if len(conversation_history) > 20:
                conversation_history = conversation_history[-20:]

        except Exception as exc:
            print(f"\n❌ Erro: {exc}")
            logger.error(f"Erro no demo [{question}]: {exc}", exc_info=True)

        print("─" * 64)

    print("\n✅ Demo concluído!")


# Entry point

def main() -> None:
    """Ponto de entrada principal. Processa argumentos e inicia o modo correto."""
    parser = argparse.ArgumentParser(
        description="JARVIS Acadêmico — Assistente Inteligente para Estudantes",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos:
  python main.py              # Inicia a CLI interativa
  python main.py --demo       # Executa perguntas de demonstração
  python main.py --index      # Re-indexa os documentos RAG
  python main.py --seed       # Popula dados de exemplo
        """,
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Executa o modo de demonstração com perguntas pré-definidas",
    )
    parser.add_argument(
        "--index",
        action="store_true",
        help="Re-indexa todos os documentos da pasta data/documents/",
    )
    parser.add_argument(
        "--seed",
        action="store_true",
        help="Popula o banco de dados com dados de exemplo",
    )

    args = parser.parse_args()

    if args.seed:
        print("Populando dados de exemplo...")
        # Importa e executa o seed diretamente
        import subprocess
        subprocess.run([sys.executable, "data/seed_data.py"], check=True)
        return

    if args.index:
        ensure_rag_indexed(force=True)
        return

    ensure_rag_indexed(force=False)

    if args.demo:
        run_demo()
    else:
        interactive_loop()


if __name__ == "__main__":
    main()
