"""
data/seed_data.py - Script de seed com dados de exemplo
=======================================================
Popula a agenda e as tarefas com dados realistas para testes.
Execute antes de iniciar o JARVIS:

    python data/seed_data.py
"""

import json
import sys
from datetime import date, timedelta
from pathlib import Path

# Garante que o pacote pai seja encontrado
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import AGENDA_FILE, TASKS_FILE, DOCUMENTS_DIR
from logger import logger


def seed_agenda() -> None:
    """Cria eventos de exemplo na agenda acadêmica."""
    today     = date.today()
    yesterday = today - timedelta(days=1)
    tomorrow  = today + timedelta(days=1)

    # Dia da semana atual (0=seg, 6=dom)
    weekday = today.weekday()

    # Calcula segunda e sexta desta semana
    monday = today - timedelta(days=weekday)
    wednesday = monday + timedelta(days=2)
    friday    = monday + timedelta(days=4)

    events = [
        # Aulas de hoje
        {
            "id": "evt-001",
            "type": "aula",
            "subject": "Inteligência Artificial",
            "date": today.isoformat(),
            "time": "08:00",
            "location": "Sala 101",
            "notes": "Capítulo 9 — Redes Neurais Profundas",
        },
        {
            "id": "evt-002",
            "type": "aula",
            "subject": "Banco de Dados II",
            "date": today.isoformat(),
            "time": "10:00",
            "location": "Laboratório 3",
            "notes": "Exercícios de SQL avançado",
        },
        # Prova amanhã
        {
            "id": "evt-003",
            "type": "prova",
            "subject": "Cálculo III",
            "date": tomorrow.isoformat(),
            "time": "14:00",
            "location": "Auditório B",
            "notes": "Conteúdo: Integrais múltiplas e séries de Taylor",
        },
        # Mais aulas na semana
        {
            "id": "evt-004",
            "type": "aula",
            "subject": "Engenharia de Software",
            "date": wednesday.isoformat(),
            "time": "08:00",
            "location": "Sala 205",
            "notes": "Padrões de Projeto — Strategy e Observer",
        },
        {
            "id": "evt-005",
            "type": "aula",
            "subject": "Inteligência Artificial",
            "date": friday.isoformat(),
            "time": "08:00",
            "location": "Sala 101",
            "notes": "Capítulo 10 — Aprendizado por Reforço",
        },
        {
            "id": "evt-006",
            "type": "prova",
            "subject": "Banco de Dados II",
            "date": friday.isoformat(),
            "time": "10:00",
            "location": "Sala 303",
            "notes": "Prova prática — Normalização e Índices",
        },
        # Evento passado (para histórico)
        {
            "id": "evt-007",
            "type": "aula",
            "subject": "Sistemas Operacionais",
            "date": yesterday.isoformat(),
            "time": "16:00",
            "location": "Sala 102",
            "notes": "Gerenciamento de memória virtual",
        },
    ]

    data = {"events": events}
    with open(AGENDA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"✅ Agenda populada com {len(events)} eventos em: {AGENDA_FILE}")


def seed_tasks() -> None:
    """Cria tarefas de exemplo."""
    tasks = [
        {
            "id": 1,
            "title": "Estudar Redes Neurais Convolucionais para a prova de IA",
            "created_at": "2025-06-01T10:00:00",
            "done": False,
            "done_at": None,
            "priority": "alta",
        },
        {
            "id": 2,
            "title": "Implementar trabalho prático de Banco de Dados",
            "created_at": "2025-06-02T14:30:00",
            "done": False,
            "done_at": None,
            "priority": "alta",
        },
        {
            "id": 3,
            "title": "Ler artigo sobre Transformers e Attention Mechanism",
            "created_at": "2025-06-03T09:00:00",
            "done": False,
            "done_at": None,
            "priority": "normal",
        },
        {
            "id": 4,
            "title": "Revisar anotações de Cálculo III — séries de Taylor",
            "created_at": "2025-06-04T16:00:00",
            "done": False,
            "done_at": None,
            "priority": "alta",
        },
        {
            "id": 5,
            "title": "Assistir videoaula sobre padrões de projeto GoF",
            "created_at": "2025-06-01T11:00:00",
            "done": True,
            "done_at": "2025-06-03T20:15:00",
            "priority": "normal",
        },
        {
            "id": 6,
            "title": "Entregar relatório de Engenharia de Software",
            "created_at": "2025-06-05T08:00:00",
            "done": False,
            "done_at": None,
            "priority": "baixa",
        },
    ]

    data = {"tasks": tasks, "next_id": 7}
    with open(TASKS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"✅ Tarefas populadas com {len(tasks)} itens em: {TASKS_FILE}")


def seed_sample_document() -> None:
    """Cria um documento de texto de exemplo para o RAG."""
    doc_path = DOCUMENTS_DIR / "introducao_ia.txt"
    content = """\
INTRODUÇÃO À INTELIGÊNCIA ARTIFICIAL
Disciplina: Inteligência Artificial — Prof. Dr. João Silva

=== CAPÍTULO 1: FUNDAMENTOS ===

1.1 O que é Inteligência Artificial?
Inteligência Artificial (IA) é o campo da ciência da computação dedicado ao desenvolvimento de
sistemas capazes de realizar tarefas que normalmente requerem inteligência humana. Isso inclui
raciocínio, aprendizagem, percepção, tomada de decisão e compreensão de linguagem natural.

1.2 Aprendizado de Máquina (Machine Learning)
Machine Learning é um subcampo da IA que permite que sistemas aprendam automaticamente a partir
de dados, melhorando sua performance sem serem explicitamente programados para cada tarefa.

Os principais paradigmas de aprendizado são:
  • Aprendizado Supervisionado: O modelo aprende a partir de pares (entrada, saída) rotulados.
    Exemplos: regressão linear, regressão logística, SVM, redes neurais.
  • Aprendizado Não Supervisionado: O modelo encontra padrões em dados sem rótulos.
    Exemplos: K-means, DBSCAN, autoencoders, PCA.
  • Aprendizado por Reforço: O agente aprende interagindo com o ambiente e recebendo recompensas.
    Exemplos: Q-Learning, Deep Q-Network (DQN), PPO.

=== CAPÍTULO 2: REDES NEURAIS ===

2.1 Perceptron
O Perceptron é o modelo mais básico de neurônio artificial, proposto por Frank Rosenblatt em 1958.
Ele recebe entradas numéricas, aplica pesos, soma os valores e passa por uma função de ativação
para gerar a saída. Um único perceptron só consegue classificar dados linearmente separáveis.

2.2 Redes Neurais Profundas (Deep Learning)
Redes Neurais Profundas (Deep Neural Networks) são compostas por múltiplas camadas ocultas entre
a entrada e a saída. Cada camada aprende representações progressivamente mais abstratas dos dados.
A função de ativação ReLU (Rectified Linear Unit) é a mais utilizada nas camadas ocultas por
evitar o problema de gradientes que desaparecem.

2.3 Retropropagação (Backpropagation)
O algoritmo de backpropagation calcula o gradiente da função de perda em relação a cada peso da
rede, usando a regra da cadeia do cálculo diferencial. Esses gradientes são usados pelo otimizador
(ex: SGD, Adam) para ajustar os pesos na direção que minimiza o erro.

2.4 Redes Neurais Convolucionais (CNN)
CNNs são especializadas para processamento de imagens. Utilizam operações de convolução para
extrair características locais (bordas, texturas, formas) de forma hierárquica. Os componentes
principais são: camadas convolucionais, funções de ativação ReLU e camadas de pooling.

=== CAPÍTULO 3: REGRESSÃO LOGÍSTICA ===

3.1 Definição
A Regressão Logística é um algoritmo de classificação binária (ou multiclasse com extensões).
Apesar do nome, é um classificador, não um regressor. Ela modela a probabilidade de uma amostra
pertencer a uma classe usando a função sigmoide (logística):

    σ(z) = 1 / (1 + e^(-z))

onde z = w·x + b (produto interno dos pesos pelo vetor de entrada, mais o bias).

3.2 Treinamento
O modelo é treinado minimizando a função de perda de entropia cruzada binária (Binary Cross-Entropy):

    L = -[y·log(ŷ) + (1-y)·log(1-ŷ)]

Os pesos são atualizados via gradiente descendente. A Regressão Logística é eficiente, interpretável
e serve de base para redes neurais mais complexas.

3.3 Comparação com Regressão Linear
  • Regressão Linear: saída contínua, minimiza MSE (erro quadrático médio)
  • Regressão Logística: saída probabilística (0 a 1), minimiza entropia cruzada

=== CAPÍTULO 4: PROCESSAMENTO DE LINGUAGEM NATURAL (PLN) ===

4.1 Representação de Texto
Textos precisam ser convertidos em vetores numéricos para serem processados por modelos de ML.
Técnicas comuns:
  • Bag of Words (BoW): conta a frequência de cada palavra, ignorando ordem.
  • TF-IDF: pondera palavras pela frequência no documento e raridade no corpus.
  • Word Embeddings (Word2Vec, GloVe): representações densas que capturam significado semântico.
  • Transformers (BERT, GPT): representações contextuais de alta qualidade.

4.2 Modelo Transformer
O Transformer, introduzido em "Attention is All You Need" (Vaswani et al., 2017), revolucionou o PLN.
O mecanismo de atenção (self-attention) permite que o modelo relacione qualquer par de tokens
independentemente da distância no texto, capturando dependências de longo alcance com eficiência.

RAG (Retrieval-Augmented Generation) é uma técnica que combina busca de informações relevantes
em uma base de dados externa com a capacidade generativa de LLMs, permitindo respostas mais
precisas e fundamentadas em fatos verificáveis.
"""
    doc_path.write_text(content, encoding="utf-8")
    print(f"✅ Documento de exemplo criado em: {doc_path}")


if __name__ == "__main__":
    print("=" * 60)
    print("  JARVIS Acadêmico — Populando dados de exemplo")
    print("=" * 60)
    seed_agenda()
    seed_tasks()
    seed_sample_document()
    print("\n✅ Seed concluído! Execute 'python main.py' para iniciar o JARVIS.")
