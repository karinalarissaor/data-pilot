# Data Pilot — Análise Inteligente de Dados com Agentes de IA

Painel de vendas interativo em **Python + Streamlit + Plotly** com um **chat conectado ao OpenRouter** via *tool calling* (chamada de ferramentas), **sem framework de agentes** — desenvolvido como Desafio de Projeto da **DIO**.

> **Regra que segura tudo:** o **Python calcula**, a **IA só explica**. O modelo nunca recebe a planilha inteira para "adivinhar" contas: ele escolhe qual função Python executar, recebe o JSON exato e redige a resposta em português.

---

## 1. O Que o Data Pilot Faz e De Onde Vêm os Dados

A aplicação oferece **dois menus** na barra lateral:

1. **Painel de Vendas:** cards de KPI (`Receita Total`, `Pedidos Concluídos`, `Ticket Médio`, `Clientes Únicos`, `Receita Média / Cliente` e `Taxa de Cancelamento`), filtros de **categoria** e **período de datas**, gráfico Plotly de **Receita Mensal**, **Top 5 Cidades que Mais Vendem** e **Receita por Categoria**.
2. **Conversa com os Dados:** chat em português em que o modelo (`openrouter/free` ou outro modelo com suporte a `tools`) decide sozinho qual ferramenta chamar, exibe de forma transparente quais funções e argumentos executou e responde usando **exclusivamente** os valores calculados pelo Python.

### Origem dos dados
O arquivo bruto `data/raw/sales.csv` contém uma base **sintética realista** gerada de forma reprodutível por `src/generate_sample_data.py` (`374` linhas brutas: `360` pedidos entre jan/2025 e dez/2025, `12` duplicatas intencionais e `2` registros inválidos com data/preço ausente, além de variações de acento, maiúsculas/minúsculas e formatos de data).

Se quiser usar a planilha `sales.csv` original das aulas, basta substituí-la em `data/raw/sales.csv` e executar `python -m src.data_prep`.

---

## 2. Arquitetura em Camadas

```text
data-pilot/
├── app.py                        # Interface Streamlit com os dois menus
├── data/
│   ├── raw/
│   │   └── sales.csv             # Base bruta de vendas
│   └── processed/
│       └── sales_clean.csv       # Base limpa (separador ';' e decimal ',')
├── docs/                         # Prints do painel e da conversa
├── src/
│   ├── __init__.py
│   ├── generate_sample_data.py   # Gerador reprodutível da base sintética
│   ├── data_prep.py              # Limpeza, padronização e salvamento (; e ,)
│   ├── metrics.py                # 1 função por pergunta de negócio
│   ├── tools.py                  # Schema JSON + dispatcher das ferramentas
│   └── agent.py                  # Loop de tool calling via REST no OpenRouter
├── .env.example                  # Modelo de variáveis de ambiente
├── .gitignore                    # Mantém o .env fora do repositório
└── requirements.txt              # Dependências Python
```

---

## 3. Ferramentas Disponíveis ao Modelo (`src/tools.py`)

Todas as funções de vendas operam exclusivamente sobre pedidos **concluídos** (exceto `taxa_cancelamento`, que compara cancelados sobre o total de pedidos do filtro aplicado).

| Ferramenta | Parâmetros | O que calcula |
| --- | --- | --- |
| `receita_total` | `categoria`, `data_inicio`, `data_fim` | Receita total em reais (R$) |
| `total_pedidos` | `categoria`, `data_inicio`, `data_fim` | Quantidade de pedidos concluídos |
| `ticket_medio` | `categoria`, `data_inicio`, `data_fim` | Receita total ÷ pedidos concluídos |
| `clientes_unicos` | `categoria`, `data_inicio`, `data_fim` | Clientes distintos com pedidos concluídos |
| `taxa_cancelamento` | `categoria`, `data_inicio`, `data_fim` | % de pedidos cancelados sobre todos os status |
| **`receita_media_por_cliente`** *(melhoria)* | `categoria`, `data_inicio`, `data_fim` | Receita total ÷ clientes únicos |
| `receita_por_mes` | `categoria`, `data_inicio`, `data_fim` | Série mensal cronológica de receita e pedidos |
| **`top_cidades`** *(melhoria)* | `n`, `categoria`, `data_inicio`, `data_fim` | Ranking das *N* cidades com maior receita (padrão: 5) |
| `resumo_por_categoria` | `data_inicio`, `data_fim` | Receita, pedidos, clientes e ticket médio por categoria |

---

## 4. Melhorias Implementadas

Além de reproduzir todas as camadas da base do desafio, foram implementadas as **4 evoluções sugeridas**:

1. **Nova métrica:** `receita_media_por_cliente` — exibida nos cards do painel e disponível como ferramenta no chat.
2. **Novo gráfico:** **Top 5 Cidades que Mais Vendem** (Plotly horizontal no painel) + ferramenta `top_cidades`.
3. **Filtro por período de datas:** todas as ferramentas aceitam `data_inicio` e `data_fim` (`YYYY-MM-DD`), permitindo perguntas como *"Qual foi a receita total entre 2025-01-01 e 2025-03-31?"*.
4. **Portfólio completo:** `.env.example`, `.gitignore` blindado, código modular testado, README detalhado e prints da aplicação em `docs/`.

---

## 5. Como Instalar, Configurar o `.env` e Rodar

### 1. Clone o repositório e crie o ambiente virtual
```bash
git clone https://github.com/karinalarissaor/data-pilot.git
cd data-pilot

python -m venv .venv
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Linux/macOS:
# source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure a chave do OpenRouter (`.env`)
1. Crie uma conta gratuita em [openrouter.ai](https://openrouter.ai/) e gere uma chave em [openrouter.ai/keys](https://openrouter.ai/keys).
2. Copie `.env.example` para `.env`:
   - Windows: `copy .env.example .env`
   - Linux/macOS: `cp .env.example .env`
3. Preencha sua chave no `.env`:
   ```env
   OPENROUTER_API_KEY=sk-or-v1-...
   OPENROUTER_MODEL=openrouter/free
   ```
   > **Importante:** o `.env` está no `.gitignore` e **nunca** deve ser enviado ao GitHub. Se trocar de modelo, confirme no OpenRouter se ele suporta chamada de ferramentas (`tools`).

### 3. Limpe os dados (gera `data/processed/sales_clean.csv` com `;` e `,`)
```bash
python -m src.data_prep
```

### 4. Execute o aplicativo com Streamlit
```bash
streamlit run app.py
```

---

## 6. Números de Referência (Base Sintética Limpa)

Resultados calculados por `src/metrics.py` sobre `data/processed/sales_clean.csv` (`360` pedidos válidos após remoção de `12` duplicatas e `2` registros inválidos; `297` pedidos concluídos):

| Métrica | Valor |
| --- | :---: |
| Receita Total | `R$ 101.384,98` |
| Pedidos Concluídos | `297` |
| Ticket Médio | `R$ 341,36` |
| Clientes Únicos | `109` |
| Receita Média / Cliente | `R$ 930,14` |
| Taxa de Cancelamento | `8,61%` (`31` de `360`) |

**Top 5 cidades por receita (pedidos concluídos):**
1. Rio de Janeiro — `R$ 26.018,79` (`59` pedidos)
2. São Paulo — `R$ 20.351,30` (`73` pedidos)
3. Belo Horizonte — `R$ 13.807,66` (`32` pedidos)
4. Salvador — `R$ 13.798,91` (`32` pedidos)
5. Curitiba — `R$ 10.945,84` (`35` pedidos)

---

## 7. Prints da Aplicação

A pasta [`docs/`](./docs/README.md) contém as instruções para adicionar as capturas de tela após configurar sua chave `OPENROUTER_API_KEY` no `.env` e rodar o app:
- `painel-vendas.png` — Painel de Vendas com KPIs e gráficos Plotly
- `chat-dados.png` — Conversa com os Dados exibindo resposta e ferramenta executada
