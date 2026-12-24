"""Camada de metricas de negocio do Data Pilot.

Regra de ouro: o Python calcula, a IA so explica.
Todas as metricas de vendas consideram apenas pedidos com status == "concluido"
(exceto `taxa_cancelamento`, que usa o total de pedidos do filtro aplicado).
"""

from __future__ import annotations

import pandas as pd


def _filtrar_dados(
    df: pd.DataFrame,
    categoria: str | None = None,
    data_inicio: str | None = None,
    data_fim: str | None = None,
    apenas_concluidos: bool = True,
) -> pd.DataFrame:
    """Aplica filtros opcionais de status, categoria e periodo de datas."""
    filtrado = df.copy()

    if apenas_concluidos:
        filtrado = filtrado[filtrado["status"] == "concluido"]

    if categoria and categoria.strip().lower() not in ("todas", "todos", "all", ""):
        alvo = categoria.strip().lower()
        filtrado = filtrado[filtrado["categoria"].str.lower() == alvo]

    if data_inicio:
        dt_ini = pd.to_datetime(data_inicio, errors="coerce")
        if pd.notna(dt_ini):
            filtrado = filtrado[filtrado["data"] >= dt_ini]

    if data_fim:
        dt_fim = pd.to_datetime(data_fim, errors="coerce")
        if pd.notna(dt_fim):
            filtrado = filtrado[filtrado["data"] <= dt_fim]

    return filtrado


def _filtros_aplicados(
    categoria: str | None = None,
    data_inicio: str | None = None,
    data_fim: str | None = None,
) -> dict:
    return {
        "categoria": categoria if categoria and categoria.lower() != "todas" else "Todas",
        "data_inicio": data_inicio or "inicio da base",
        "data_fim": data_fim or "fim da base",
    }


def receita_total(
    df: pd.DataFrame,
    categoria: str | None = None,
    data_inicio: str | None = None,
    data_fim: str | None = None,
) -> dict:
    """Calcula a receita total de pedidos concluidos."""
    base = _filtrar_dados(df, categoria, data_inicio, data_fim, apenas_concluidos=True)
    valor = round(float(base["receita"].sum()), 2)
    return {
        "metrica": "receita_total",
        "valor": valor,
        "unidade": "BRL",
        "filtros": _filtros_aplicados(categoria, data_inicio, data_fim),
    }


def total_pedidos(
    df: pd.DataFrame,
    categoria: str | None = None,
    data_inicio: str | None = None,
    data_fim: str | None = None,
) -> dict:
    """Conta o total de pedidos concluidos."""
    base = _filtrar_dados(df, categoria, data_inicio, data_fim, apenas_concluidos=True)
    qtd = int(base["pedido_id"].nunique())
    return {
        "metrica": "total_pedidos",
        "valor": qtd,
        "unidade": "pedidos concluidos",
        "filtros": _filtros_aplicados(categoria, data_inicio, data_fim),
    }


def ticket_medio(
    df: pd.DataFrame,
    categoria: str | None = None,
    data_inicio: str | None = None,
    data_fim: str | None = None,
) -> dict:
    """Calcula o ticket medio (receita total / pedidos concluidos)."""
    base = _filtrar_dados(df, categoria, data_inicio, data_fim, apenas_concluidos=True)
    pedidos = int(base["pedido_id"].nunique())
    valor = round(float(base["receita"].sum()) / pedidos, 2) if pedidos > 0 else 0.0
    return {
        "metrica": "ticket_medio",
        "valor": valor,
        "unidade": "BRL por pedido",
        "pedidos_concluidos": pedidos,
        "filtros": _filtros_aplicados(categoria, data_inicio, data_fim),
    }


def clientes_unicos(
    df: pd.DataFrame,
    categoria: str | None = None,
    data_inicio: str | None = None,
    data_fim: str | None = None,
) -> dict:
    """Conta quantos clientes distintos realizaram pedidos concluidos."""
    base = _filtrar_dados(df, categoria, data_inicio, data_fim, apenas_concluidos=True)
    qtd = int(base["cliente_id"].nunique())
    return {
        "metrica": "clientes_unicos",
        "valor": qtd,
        "unidade": "clientes",
        "filtros": _filtros_aplicados(categoria, data_inicio, data_fim),
    }


def taxa_cancelamento(
    df: pd.DataFrame,
    categoria: str | None = None,
    data_inicio: str | None = None,
    data_fim: str | None = None,
) -> dict:
    """Calcula o percentual de pedidos cancelados sobre todos os pedidos do filtro."""
    base = _filtrar_dados(df, categoria, data_inicio, data_fim, apenas_concluidos=False)
    total = int(base["pedido_id"].nunique())
    cancelados = int(base[base["status"] == "cancelado"]["pedido_id"].nunique())
    taxa = round((cancelados / total) * 100, 2) if total > 0 else 0.0
    return {
        "metrica": "taxa_cancelamento",
        "valor": taxa,
        "unidade": "%",
        "pedidos_cancelados": cancelados,
        "total_pedidos_todos_status": total,
        "filtros": _filtros_aplicados(categoria, data_inicio, data_fim),
    }


def receita_media_por_cliente(
    df: pd.DataFrame,
    categoria: str | None = None,
    data_inicio: str | None = None,
    data_fim: str | None = None,
) -> dict:
    """[Melhoria] Calcula a receita media gerada por cliente unico (pedidos concluidos)."""
    base = _filtrar_dados(df, categoria, data_inicio, data_fim, apenas_concluidos=True)
    clientes = int(base["cliente_id"].nunique())
    receita = float(base["receita"].sum())
    valor = round(receita / clientes, 2) if clientes > 0 else 0.0
    return {
        "metrica": "receita_media_por_cliente",
        "valor": valor,
        "unidade": "BRL por cliente",
        "clientes_unicos": clientes,
        "receita_total": round(receita, 2),
        "filtros": _filtros_aplicados(categoria, data_inicio, data_fim),
    }


def receita_por_mes(
    df: pd.DataFrame,
    categoria: str | None = None,
    data_inicio: str | None = None,
    data_fim: str | None = None,
) -> dict:
    """Retorna a receita mensal (pedidos concluidos) em ordem cronologica."""
    base = _filtrar_dados(df, categoria, data_inicio, data_fim, apenas_concluidos=True)
    if base.empty:
        return {
            "metrica": "receita_por_mes",
            "meses": [],
            "filtros": _filtros_aplicados(categoria, data_inicio, data_fim),
        }

    agrupado = (
        base.groupby("mes", as_index=False)
        .agg(receita=("receita", "sum"), pedidos=("pedido_id", "nunique"))
        .sort_values("mes")
    )
    agrupado["receita"] = agrupado["receita"].round(2)
    return {
        "metrica": "receita_por_mes",
        "meses": agrupado.to_dict(orient="records"),
        "filtros": _filtros_aplicados(categoria, data_inicio, data_fim),
    }


def top_cidades(
    df: pd.DataFrame,
    n: int = 5,
    categoria: str | None = None,
    data_inicio: str | None = None,
    data_fim: str | None = None,
) -> dict:
    """[Melhoria] Lista as N cidades com maior receita em pedidos concluidos."""
    base = _filtrar_dados(df, categoria, data_inicio, data_fim, apenas_concluidos=True)
    if base.empty:
        return {
            "metrica": "top_cidades",
            "cidades": [],
            "filtros": _filtros_aplicados(categoria, data_inicio, data_fim),
        }

    limite = max(1, min(int(n or 5), 20))
    agrupado = (
        base.groupby("cidade", as_index=False)
        .agg(receita=("receita", "sum"), pedidos=("pedido_id", "nunique"))
        .sort_values("receita", ascending=False)
        .head(limite)
    )
    agrupado["receita"] = agrupado["receita"].round(2)
    return {
        "metrica": "top_cidades",
        "cidades": agrupado.to_dict(orient="records"),
        "filtros": _filtros_aplicados(categoria, data_inicio, data_fim),
    }


def resumo_por_categoria(
    df: pd.DataFrame,
    data_inicio: str | None = None,
    data_fim: str | None = None,
) -> dict:
    """Retorna receita, pedidos e ticket medio agrupados por categoria."""
    base = _filtrar_dados(df, None, data_inicio, data_fim, apenas_concluidos=True)
    if base.empty:
        return {
            "metrica": "resumo_por_categoria",
            "categorias": [],
            "filtros": _filtros_aplicados(None, data_inicio, data_fim),
        }

    agrupado = (
        base.groupby("categoria", as_index=False)
        .agg(
            receita=("receita", "sum"),
            pedidos=("pedido_id", "nunique"),
            clientes=("cliente_id", "nunique"),
        )
        .sort_values("receita", ascending=False)
    )
    agrupado["receita"] = agrupado["receita"].round(2)
    agrupado["ticket_medio"] = (agrupado["receita"] / agrupado["pedidos"]).round(2)
    return {
        "metrica": "resumo_por_categoria",
        "categorias": agrupado.to_dict(orient="records"),
        "filtros": _filtros_aplicados(None, data_inicio, data_fim),
    }


def listar_categorias(df: pd.DataFrame) -> list[str]:
    """Retorna lista ordenada das categorias disponiveis na base."""
    return sorted(df["categoria"].dropna().unique().tolist())
