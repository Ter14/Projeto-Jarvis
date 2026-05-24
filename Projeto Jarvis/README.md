# JARVIS Acadêmico 🎓

Assistente pessoal inteligente para estudantes universitários, desenvolvido como trabalho prático da disciplina de Inteligência Artificial.

O JARVIS combina três tecnologias modernas para ajudar o estudante a organizar sua rotina acadêmica e estudar com mais eficiência:

- **RAG (Retrieval-Augmented Generation)** — responde perguntas com base nos seus próprios materiais de estudo
- **Tool Calling** — a LLM decide sozinha qual ferramenta usar para responder cada pergunta
- **Gemma 3 12B** — modelo de linguagem de grande porte rodando via API

---

## O que o JARVIS consegue fazer

**Consultar sua agenda:**
> "O que tenho hoje?" → lista aulas e provas do dia  
> "Quais são minhas aulas esta semana?" → visão geral da semana  
> "Tenho prova amanhã?" → verifica provas na data informada  

**Gerenciar suas tarefas:**
> "Liste minhas tarefas" → mostra pendentes e concluídas  
> "Adicione tarefa estudar SQL com prioridade alta" → cria nova tarefa  
> "Conclua a tarefa 3" → marca como feita  

**Responder sobre conteúdo acadêmico:**
> "Explique regressão logística" → busca no seu material e explica  
> "Faça um resumo de banco de dados" → resume o conteúdo do documento  
> "O que é backpropagation?" → responde com base nos seus PDFs e TXTs  

---

## Estrutura do Projeto

```
Projeto Jarvis/
├── main.py              # Incio do projeto
├── config.py            # Configurações do sistema
├── logger.py            # Registra tudo que o sistema faz
├── requirements.txt     # Bibliotecas necessárias
│
├── rag/
│   ├── __init__.py
│   └── rag_engine.py    # Carrega documentos, gera embeddings e busca conteúdo
│
├── tools/
│   ├── __init__.py
│   ├── agenda.py        # Lê e consulta a agenda acadêmica
│   ├── tasks.py         # Gerencia a lista de tarefas
│   └── dispatcher.py    # Conecta LLM às ferramentas
│
├── data/
│   ├── seed_data.py     # Dados para teste
│   ├── agenda.json      # Agenda
│   ├── tasks.json       # Tarefas 
│   ├── documents/       # Conteudos disponiveis do Jarvis
│   └── embeddings/      # Índice
│
└── logs/
    └── jarvis.log       # Histórico do Jarvis
```

---

## Como Instalar

### Pré-requisitos
- Python 3.11 ou superior
- VS Code (Foi utilizado essa IDE)
- Conexão com internet (para baixar dependências e acessar a LLM)

### Passo a passo

**1. Abra a pasta do projeto no VS Code e crie o ambiente virtual:**
```powershell
python -m venv .venv
```

**2. Ative o ambiente virtual:**
```powershell
# Windows PowerShell
.venv\Scripts\activate

# Se der erro de permissão, rode antes:
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

**3. Instale as dependências:**
```powershell
pip install -r requirements.txt
```

**4. Configure a chave da API no `config.py`:**
```python
LLM_API_KEY = "sua_chave_aqui"
```

---

## Como Executar

**1. Popule os dados de exemplo:**
```powershell
python data/seed_data.py
```

**2. Indexe os documentos para o RAG:**
```powershell
python main.py --index
```

**3. Inicie o JARVIS:**
```powershell
python main.py
```

**Outros modos:**
```powershell
python main.py --demo    # roda perguntas automáticas para testar tudo
python main.py --index   # re-indexa os documentos (use após adicionar novos arquivos)
```

**Comandos dentro do JARVIS:**
```
/ajuda    → lista os comandos disponíveis
/limpar   → apaga o histórico da conversa atual
/indexar  → re-indexa os documentos sem sair
/sair     → encerra o programa
```

---

## Como Adicionar Seus Materiais

Copie seus PDFs ou arquivos TXT para a pasta `data/documents/` e re-indexe:

```powershell
python main.py --index
```

O JARVIS passa a responder perguntas com base nesses documentos automaticamente.

---

## Dataset

O projeto inclui 11 documentos criados especialmente para a disciplina de Tecnologia da Informação:

| `introducao_ia.txt` | Fundamentos de IA, Redes Neurais, RAG, Transformers |
| `estruturas_de_dados.txt` | Arrays, Listas, Árvores, Grafos, Ordenação |
| `redes_de_computadores.txt` | Modelo OSI, TCP/IP, DNS, Segurança em Redes |
| `banco_de_dados.txt` | SQL, Normalização, Transações, ACID |
| `engenharia_de_software.txt` | Scrum, SOLID, Design Patterns, Git |
| `sistemas_operacionais.txt` | Processos, Memória Virtual, Sistema de Arquivos |
| `programacao_orientada_objetos.txt` | POO, Herança, Polimorfismo, UML |
| `seguranca_da_informacao.txt` | Criptografia, OWASP Top 10, LGPD |
| `desenvolvimento_web.txt` | HTML, CSS, JavaScript, React, APIs REST |
| `computacao_em_nuvem.txt` | AWS, Docker, Kubernetes, Alta Disponibilidade |
| `machine_learning.txt` | Classificação, Regressão, Avaliação de Modelos |

**Origem:** Conteúdos elaborados com base em bibliografias clássicas da área de TI (Tanenbaum, Pressman, Goodfellow) e documentações oficiais.

**Estratégia de chunking:**
- Tamanho do chunk: 500 caracteres
- Sobreposição: 80 caracteres entre chunks consecutivos
- Resultado: 135 vetores no índice FAISS

A sobreposição entre chunks evita que informações no limite entre dois trechos sejam perdidas durante a recuperação. Chunks menores aumentam a precisão da busca; chunks maiores preservam mais contexto por trecho.

---

## Como o Sistema Funciona por Dentro

### Fluxo do RAG

```
Seus documentos (PDF/TXT)
        ↓
  Carregamento e limpeza do texto
        ↓
  Divisão em chunks de 500 caracteres
        ↓
  Geração de embeddings (all-MiniLM-L6-v2)
        ↓
  Armazenamento no índice FAISS

--- quando você faz uma pergunta ---

  Pergunta → embedding → busca no FAISS → Top 8 chunks mais relevantes
        ↓
  Chunks + pergunta enviados ao Gemma 3 12B
        ↓
  Resposta fundamentada no seu material
```

### Fluxo do Tool Calling

```
Você digita uma pergunta
        ↓
  LLM recebe a pergunta + lista de 7 ferramentas disponíveis
        ↓
  LLM decide qual ferramenta usar (sem if/else no código)
        ↓
  Sistema executa a ferramenta e registra no log
        ↓
  Resultado enviado de volta à LLM
        ↓
  LLM gera resposta final em linguagem natural
```

A decisão de qual ferramenta usar é feita inteiramente pelo modelo — o código apenas executa o que a LLM escolheu.

---

## Ferramentas Disponíveis


| `consultar_agenda_hoje` | "O que tenho hoje?", "Minhas aulas de hoje" |
| `consultar_agenda_semana` | "Minha semana", "Aulas desta semana" |
| `verificar_prova` | "Tenho prova amanhã?", "Provas na sexta" |
| `listar_tarefas` | "Minhas tarefas", "O que falta fazer" |
| `adicionar_tarefa` | "Adicione tarefa...", "Lembre-me de..." |
| `concluir_tarefa` | "Conclua a tarefa 3", "Terminei a tarefa 2" |
| `buscar_material_rag` | Qualquer pergunta sobre conteúdo acadêmico |

---

## Logs do Sistema

Cada chamada de ferramenta é registrada em `logs/jarvis.log`:

```json
{
  "ts": "2026-05-23T14:30:00.123Z",
  "level": "INFO",
  "logger": "jarvis",
  "message": "[TOOL] adicionar_tarefa",
  "tool": "adicionar_tarefa",
  "input": {"titulo": "Estudar SQL", "prioridade": "alta"},
  "output": "✅ Tarefa #7 adicionada: 'Estudar SQL' 🔴 [alta]"
}
```

---

## Solução de Problemas

| `python não reconhecido` | Reinstale o Python marcando "Add to PATH" |
| Erro de permissão no PowerShell | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `ModuleNotFoundError` | Certifique que o `.venv` está ativo e rode `pip install -r requirements.txt` |
| Erro 401 (API Key inválida) | Verifique a chave em `config.py` |
| RAG não encontra o conteúdo | Rode `python main.py --index` para re-indexar |
| Primeira execução lenta | Normal — o modelo de embeddings (~80MB) é baixado uma vez só |

---

## Configurações

Todas as configurações ficam em `config.py`:

| `CHUNK_SIZE` | 500 | Tamanho de cada pedaço de texto |
| `CHUNK_OVERLAP` | 80 | Quantos caracteres se repetem entre chunks |
| `TOP_K_CHUNKS` | 8 | Quantos trechos são recuperados por pergunta |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Modelo usado para gerar os vetores |
| `LLM_TEMPERATURE` | 0.2 | Criatividade da resposta (0 = mais preciso) |
| `LLM_MAX_TOKENS` | 1024 | Tamanho máximo da resposta |


## Tecnologias Utilizadas

- **Python 3.11**
- **OpenAI SDK** — cliente para a API do Gemma 3 12B
- **Sentence Transformers** — geração de embeddings (`all-MiniLM-L6-v2`)
- **FAISS** — índice vetorial para busca por similaridade
- **pdfplumber** — extração de texto de PDFs
- **LLM: Gemma 3 12B** via `https://llm.liaufms.org`

---

## 🤖 IAs Utilizadas no Desenvolvimento

| Ferramenta | Como foi utilizada |

| **Claude (Anthropic)** | Auxílio no desenvolvimento do código, estruturação do projeto, depuração de erros e geração dos documentos do dataset |

*Trabalho desenvolvido para a disciplina de Inteligência Artificial *
