"""Registro de ferramentas (tool calling) do Data Pilot para o OpenRouter.

Cada funcao de `src/metrics.py` e descrita com nome, descricao clara em
portugues e parametros tipados. O modelo escolhe qual chamar; o Python
executa pelo nome e devolve o resultado exato em JSON.
"""

from __future__ import annotations

from typing import Any
import pandas as pd

from src import metrics

_CATEGORIA_PROP = {
    "type": "string",
    "description": (
        "Categoria opcional para filtrar (ex.: 'Eletronicos', 'Casa e Decoracao', "
        "'Moda', 'Esportes', 'Livros'). Omita para considerar todas as categorias."
    ),
}
_DATA_INICIO_PROP = {
    "type": "string",
    "description": "Data inicial opcional no formato YYYY-MM-DD (ex.: '2025-01-01').",
}
_DATA_FIM_PROP = {
    "type": "string",
    "description": "Data final opcional no formato YYYY-MM-DD (ex.: '2025-06-30').",
}

TOOLS_SCHEMA: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "receita_total",
            "description": (
                "Calcula a receita total em reais (R$) apenas de pedidos concluidos. "
                "Use quando o usuario perguntar quanto a loja faturou ou vendeu no total, "
                "por categoria ou em um periodo de datas."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": _CATEGORIA_PROP,
                    "data_inicio": _DATA_INICIO_PROP,
                    "data_fim": _DATA_FIM_PROP,
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "total_pedidos",
            "description": (
                "Conta quantos pedidos concluidos foram realizados. "
                "Use quando o usuario perguntar quantidade/numero de pedidos ou vendas."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": _CATEGORIA_PROP,
                    "data_inicio": _DATA_INICIO_PROP,
                    "data_fim": _DATA_FIM_PROP,
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ticket_medio",
            "description": (
                "Calcula o ticket medio (receita total dividido pelo numero de pedidos concluidos). "
                "Use quando o usuario perguntar valor medio por pedido ou ticket medio."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": _CATEGORIA_PROP,
                    "data_inicio": _DATA_INICIO_PROP,
                    "data_fim": _DATA_FIM_PROP,
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "clientes_unicos",
            "description": (
                "Conta quantos clientes distintos compraram (pedidos concluidos). "
                "Use quando o usuario perguntar quantos clientes diferentes ou unicos compraram."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": _CATEGORIA_PROP,
                    "data_inicio": _DATA_INICIO_PROP,
                    "data_fim": _DATA_FIM_PROP,
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "taxa_cancelamento",
            "description": (
                "Calcula o percentual (%) de pedidos cancelados sobre todos os pedidos "
                "registrados (concluidos, pendentes e cancelados). "
                "Use quando o usuario perguntar sobre cancelamentos ou taxa de cancelamento."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": _CATEGORIA_PROP,
                    "data_inicio": _DATA_INICIO_PROP,
                    "data_fim": _DATA_FIM_PROP,
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "receita_media_por_cliente",
            "description": (
                "Calcula a receita media por cliente unico (receita total dividida pelo "
                "numero de clientes distintos com pedidos concluidos). "
                "Use quando o usuario perguntar quanto cada cliente gasta em media."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": _CATEGORIA_PROP,
                    "data_inicio": _DATA_INICIO_PROP,
                    "data_fim": _DATA_FIM_PROP,
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "receita_por_mes",
            "description": (
                "Retorna a serie mensal de receita e quantidade de pedidos concluidos. "
                "Use para perguntas sobre evolucao mensal, melhor mes, pior mes ou sazonalidade."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": _CATEGORIA_PROP,
                    "data_inicio": _DATA_INICIO_PROP,
                    "data_fim": _DATA_FIM_PROP,
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "top_cidades",
            "description": (
                "Retorna o ranking das cidades que mais geram receita em pedidos concluidos. "
                "Use quando o usuario perguntar quais cidades vendem mais ou o ranking por cidade."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "n": {
                        "type": "integer",
                        "description": "Quantidade de cidades no ranking (padrao: 5).",
                    },
                    "categoria": _CATEGORIA_PROP,
                    "data_inicio": _DATA_INICIO_PROP,
                    "data_fim": _DATA_FIM_PROP,
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "resumo_por_categoria",
            "description": (
                "Retorna receita, pedidos, clientes e ticket medio agrupados por categoria. "
                "Use para comparar categorias ou descobrir qual categoria vende mais."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "data_inicio": _DATA_INICIO_PROP,
                    "data_fim": _DATA_FIM_PROP,
                },
                "required": [],
            },
        },
    },
]

TOOL_DISPATCH = {
    "receita_total": metrics.receita_total,
    "total_pedidos": metrics.total_pedidos,
    "ticket_medio": metrics.ticket_medio,
    "clientes_unicos": metrics.clientes_unicos,
    "taxa_cancelamento": metrics.taxa_cancelamento,
    "receita_media_por_cliente": metrics.receita_media_por_cliente,
    "receita_por_mes": metrics.receita_por_mes,
    "top_cidades": metrics.top_cidades,
    "resumo_por_categoria": metrics.resumo_por_categoria,
}


def execute_tool(name: str, arguments: dict[str, Any], df: pd.DataFrame) -> dict[str, Any]:
    """Executa com seguranca a ferramenta solicitada pelo modelo."""
    func = TOOL_DISPATCH.get(name)
    if func is None:
        return {"erro": f"Ferramenta desconhecida: '{name}'."}

    try:
        return func(df, **(arguments or {}))
    except TypeError as exc:
        return {"erro": f"Parametros invalidos para '{name}': {exc}"}
    except Exception as exc:
        return {"erro": f"Falha ao executar '{name}': {exc}"}
