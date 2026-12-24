"""Agente de conversa com dados via OpenRouter (sem framework de agentes).

Envia a pergunta do usuario e a lista TOOLS_SCHEMA para a API OpenRouter.
Quando o modelo pede uma ou mais ferramentas, executamos as funcoes Python
correspondentes, devolvemos o JSON exato e pedimos a explicacao final.
"""

from __future__ import annotations

import json
import os
from typing import Any

import pandas as pd
import requests
from dotenv import load_dotenv

from src.tools import TOOLS_SCHEMA, execute_tool

load_dotenv()

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

SYSTEM_PROMPT = """Voce e o Data Pilot, um assistente analitico de vendas em portugues do Brasil.

REGRA FUNDAMENTAL: o Python calcula, voce apenas explica.
- SEMPRE chame a ferramenta (tool) adequada para responder perguntas numericas sobre vendas, pedidos, clientes, ticket medio, cancelamentos, meses, cidades ou categorias.
- NUNCA invente, estime ou arredonde de forma enganosa valores que nao vieram do retorno JSON da ferramenta.
- Formate valores monetarios no padrao brasileiro (ex.: R$ 12.345,67) e percentuais com virgula (ex.: 12,34%).
- Se o usuario mencionar um periodo de datas (ex.: "primeiro trimestre", "janeiro de 2025", "entre 2025-01-01 e 2025-03-31"), passe data_inicio e data_fim no formato YYYY-MM-DD.
- Se a base nao tiver dados para responder ou o filtro vier vazio, diga isso claramente.
- Seja objetivo, claro e prestativo.
"""


def _get_config() -> tuple[str, str]:
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    model = os.getenv("OPENROUTER_MODEL", "openrouter/free").strip() or "openrouter/free"
    return api_key, model


def is_configured() -> bool:
    """Verifica se existe uma chave valida (nao placeholder) no .env."""
    api_key, _ = _get_config()
    return bool(api_key and api_key != "sua_chave_openrouter_aqui")


def get_model_name() -> str:
    _, model = _get_config()
    return model


def _call_openrouter(messages: list[dict[str, Any]], api_key: str, model: str) -> dict[str, Any]:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/karinalarissaor/data-pilot",
        "X-Title": "Data Pilot",
    }
    payload = {
        "model": model,
        "messages": messages,
        "tools": TOOLS_SCHEMA,
        "tool_choice": "auto",
        "temperature": 0.1,
    }
    resp = requests.post(OPENROUTER_URL, headers=headers, json=payload, timeout=45)

    if resp.status_code == 401:
        raise RuntimeError(
            "Chave OPENROUTER_API_KEY invalida ou nao autorizada. "
            "Verifique seu arquivo .env."
        )
    if resp.status_code == 429:
        raise RuntimeError(
            "Limite de uso atingido no modelo gratuito do OpenRouter (erro 429). "
            "Aguarde alguns segundos e tente novamente."
        )
    if resp.status_code >= 400:
        raise RuntimeError(f"Erro da API OpenRouter ({resp.status_code}): {resp.text[:300]}")

    return resp.json()


def ask_data_pilot(
    question: str,
    df: pd.DataFrame,
    history: list[dict[str, str]] | None = None,
    max_steps: int = 4,
) -> tuple[str, list[dict[str, Any]]]:
    """Envia uma pergunta ao agente e retorna (resposta_texto, ferramentas_chamadas)."""
    api_key, model = _get_config()
    if not is_configured():
        raise RuntimeError(
            "OPENROUTER_API_KEY nao configurada. Copie `.env.example` para `.env`, "
            "cole sua chave gratuita do OpenRouter e reinicie o Streamlit."
        )

    messages: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]
    if history:
        # Mantem as ultimas mensagens para preservar contexto curto
        for msg in history[-6:]:
            if msg.get("role") in ("user", "assistant") and msg.get("content"):
                messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": question})

    ferramentas_executadas: list[dict[str, Any]] = []

    for _ in range(max_steps):
        data = _call_openrouter(messages, api_key, model)
        choices = data.get("choices") or []
        if not choices:
            raise RuntimeError("Resposta vazia do OpenRouter. Tente novamente.")

        assistant_msg = choices[0].get("message", {})
        tool_calls = assistant_msg.get("tool_calls") or []

        if not tool_calls:
            conteudo = assistant_msg.get("content") or "Nao consegui gerar uma resposta."
            return conteudo, ferramentas_executadas

        messages.append({
            "role": "assistant",
            "content": assistant_msg.get("content") or "",
            "tool_calls": tool_calls,
        })

        for call in tool_calls:
            func_info = call.get("function", {})
            nome = func_info.get("name", "")
            raw_args = func_info.get("arguments") or "{}"
            try:
                args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
            except json.JSONDecodeError:
                args = {}

            resultado = execute_tool(nome, args, df)
            ferramentas_executadas.append({
                "ferramenta": nome,
                "argumentos": args,
                "resultado": resultado,
            })

            messages.append({
                "role": "tool",
                "tool_call_id": call.get("id", nome),
                "name": nome,
                "content": json.dumps(resultado, ensure_ascii=False),
            })

    return (
        "Limite de chamadas de ferramenta atingido nesta pergunta. Tente reformula-la de forma mais direta.",
        ferramentas_executadas,
    )
