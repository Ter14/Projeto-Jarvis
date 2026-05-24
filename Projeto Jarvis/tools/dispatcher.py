import json
import re
from pathlib import Path
from typing import Optional

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import LLM_API_KEY, LLM_BASE_URL, LLM_MAX_TOKENS, LLM_MODEL, LLM_TEMPERATURE
from logger import log_tool_call, logger

from tools.agenda import check_exam, get_today_schedule, get_week_schedule
from tools.tasks  import add_task, complete_task, list_tasks

from openai import OpenAI

_llm = OpenAI(base_url=LLM_BASE_URL, api_key=LLM_API_KEY)


def dispatch(
    user_message: str,
    conversation_history: Optional[list[dict]] = None,
) -> str:
    """
    Versão adaptada: a LLM decide a ferramenta via prompt (JSON),
    pois o servidor não suporta tool_choice='auto' nativo.
    """
    messages: list[dict] = []

    # Lista de ferramentas em texto para o prompt
    tools_description = """
Você tem acesso às seguintes ferramentas:
1. consultar_agenda_hoje - consulta eventos de hoje
2. consultar_agenda_semana - consulta eventos da semana
3. verificar_prova - verifica provas (argumento: data em YYYY-MM-DD, opcional)
4. listar_tarefas - lista todas as tarefas
5. adicionar_tarefa - adiciona tarefa (argumento: titulo, prioridade opcional: baixa/normal/alta)
6. concluir_tarefa - conclui tarefa (argumento: id_tarefa como número)
7. buscar_material_rag - busca nos materiais de estudo (argumento: pergunta)

REGRAS IMPORTANTES:
- Quando o usuário pedir resumo, explicação ou conteúdo de uma matéria, use SEMPRE buscar_material_rag
- No argumento "pergunta" da ferramenta buscar_material_rag, copie EXATAMENTE o tema que o usuário mencionou
- Exemplo: usuário pediu "resumo de banco de dados" → pergunta deve ser "banco de dados"
- Exemplo: usuário pediu "explique SQL" → pergunta deve ser "SQL conceitos e comandos"
- NUNCA substitua o tema do usuário por outro tema diferente

Responda APENAS com JSON no formato abaixo se precisar usar uma ferramenta:
{"ferramenta": "nome_da_ferramenta", "argumentos": {"chave": "valor"}}

Se não precisar de ferramenta, responda normalmente em texto.
Responda em português brasileiro de forma profissional e didática.
"""

    messages.append({
        "role": "system",
        "content": (
            "Você é o JARVIS Acadêmico, assistente inteligente para estudantes universitários. "
            + tools_description
        ),
    })

    if conversation_history:
        messages.extend(conversation_history)

    messages.append({"role": "user", "content": user_message})

    logger.info(f"Dispatch: '{user_message[:80]}'")

    
    try:
        response = _llm.chat.completions.create(
            model=LLM_MODEL,
            messages=messages,
            temperature=LLM_TEMPERATURE,
            max_tokens=LLM_MAX_TOKENS,
        )
    except Exception as exc:
        logger.error(f"Erro na chamada à LLM: {exc}", exc_info=True)
        return f"Erro ao conectar com a LLM: {exc}"

    raw_answer = response.choices[0].message.content or ""
    logger.debug(f"Resposta bruta: {raw_answer[:200]}")

    
    tool_call = _extract_json(raw_answer)

    if not tool_call or "ferramenta" not in tool_call:
        # LLM respondeu diretamente sem ferramenta
        logger.debug("LLM respondeu diretamente.")
        return raw_answer.strip()

    
    tool_name = tool_call.get("ferramenta", "")
    tool_args = tool_call.get("argumentos", {})

    logger.info(f"LLM escolheu ferramenta: {tool_name}({tool_args})")
    tool_result = _execute_tool(tool_name, tool_args)

    
    messages.append({"role": "assistant", "content": raw_answer})
    messages.append({
        "role": "user",
        "content": (
            f"Resultado da ferramenta '{tool_name}':\n{tool_result}\n\n"
            f"Com base nesse resultado, responda de forma clara e amigável em português."
        ),
    })

    try:
        final_response = _llm.chat.completions.create(
            model=LLM_MODEL,
            messages=messages,
            temperature=LLM_TEMPERATURE,
            max_tokens=LLM_MAX_TOKENS,
        )
        answer = final_response.choices[0].message.content or tool_result
        logger.debug(f"Resposta final: {len(answer)} chars")
        return answer.strip()
    except Exception as exc:
        logger.error(f"Erro na segunda chamada: {exc}", exc_info=True)
        return tool_result


def _extract_json(text: str) -> Optional[dict]:
    """
    Tenta extrair um JSON da resposta da LLM.
    Suporta JSON puro ou dentro de blocos ```json ... ```
    """
    import re
    import json

    
    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    return None
def _execute_tool(tool_name: str, tool_args: dict) -> str:
    """Executa a ferramenta escolhida pela LLM."""
    try:
        if tool_name == "consultar_agenda_hoje":
            result = get_today_schedule()

        elif tool_name == "consultar_agenda_semana":
            result = get_week_schedule()

        elif tool_name == "verificar_prova":
            result = check_exam(tool_args.get("data"))

        elif tool_name == "listar_tarefas":
            result = list_tasks(show_done=tool_args.get("mostrar_concluidas", True))

        elif tool_name == "adicionar_tarefa":
            result = add_task(
                title    = tool_args.get("titulo", ""),
                priority = tool_args.get("prioridade", "normal"),
            )

        elif tool_name == "concluir_tarefa":
            result = complete_task(task_id=int(tool_args.get("id_tarefa", 0)))

        elif tool_name == "buscar_material_rag":
            result = _run_rag(tool_args.get("pergunta", ""))

        else:
            result = f"Ferramenta desconhecida: '{tool_name}'."
            logger.warning(result)

    except Exception as exc:
        result = f"Erro ao executar '{tool_name}': {exc}"
        logger.error(result, exc_info=True)

    log_tool_call(tool_name, tool_args, result)
    return result


def _run_rag(query: str) -> str:
    """Executa o pipeline RAG completo."""
    try:
        from rag.rag_engine import generate_answer, load_index, retrieve_relevant_chunks
        index, metadata = load_index()
        chunks  = retrieve_relevant_chunks(query, index=index, metadata=metadata)
        answer  = generate_answer(query, chunks)
        return answer
    except Exception as exc:
        logger.error(f"Erro no RAG: {exc}", exc_info=True)
        return f"Erro ao buscar nos materiais: {exc}"