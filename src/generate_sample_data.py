"""Gera uma base sintetica realista de vendas em data/raw/sales.csv.

Inclui propositalmente inconsistencias comuns de planilhas reais (variacoes
de maiusculas/minusculas e acentos no status, espacos extras e linhas
duplicadas) para demonstrar a etapa de limpeza em src/data_prep.py.
"""

from pathlib import Path
import random
from datetime import datetime, timedelta
import pandas as pd

SEED = 42
TOTAL_LINHAS = 360
DATA_INICIO = datetime(2025, 1, 1)
DATA_FIM = datetime(2025, 12, 28)

CATALOGO = {
    "Eletronicos": [
        ("Fone Bluetooth", 189.90),
        ("Teclado Mecanico", 329.00),
        ("Mouse Sem Fio", 119.50),
        ("Monitor 24pol", 899.00),
        ("Webcam Full HD", 249.00),
    ],
    "Casa e Decoracao": [
        ("Luminaria de Mesa", 129.90),
        ("Jogo de Toalhas", 159.00),
        ("Cafeteira Eletrica", 279.00),
        ("Quadro Minimalista", 95.00),
        ("Kit Organizadores", 84.90),
    ],
    "Moda": [
        ("Camiseta Basica", 69.90),
        ("Jaqueta Jeans", 249.90),
        ("Tenis Casual", 299.00),
        ("Mochila Urbana", 189.00),
        ("Bone Aba Curva", 59.90),
    ],
    "Esportes": [
        ("Tapete de Yoga", 109.90),
        ("Garrafa Termica", 89.90),
        ("Kit Elasticos", 79.50),
        ("Bola de Futebol", 139.00),
        ("Smartband Esportiva", 219.90),
    ],
    "Livros": [
        ("Python para Dados", 89.00),
        ("Estatistica Pratica", 115.00),
        ("Arquitetura de Software", 129.00),
        ("Storytelling com Dados", 98.00),
        ("IA Aplicada", 135.00),
    ],
}

CIDADES_PESOS = [
    ("Sao Paulo", 0.28),
    ("Rio de Janeiro", 0.18),
    ("Belo Horizonte", 0.13),
    ("Curitiba", 0.11),
    ("Porto Alegre", 0.09),
    ("Salvador", 0.08),
    ("Recife", 0.07),
    ("Florianopolis", 0.06),
]

STATUS_VARIACOES = {
    "concluido": ["concluido", "Concluído", "CONCLUIDO", " concluido "],
    "cancelado": ["cancelado", "Cancelado", "CANCELADO"],
    "pendente": ["pendente", "Pendente", " pendente"],
}


def gerar_base() -> Path:
    rng = random.Random(SEED)
    cidades = [c for c, _ in CIDADES_PESOS]
    pesos_cidades = [p for _, p in CIDADES_PESOS]
    categorias = list(CATALOGO.keys())
    pesos_categorias = [0.30, 0.20, 0.22, 0.16, 0.12]
    dias_totais = (DATA_FIM - DATA_INICIO).days

    clientes = [f"CLI-{i:03d}" for i in range(1, 121)]
    linhas = []

    for idx in range(1, TOTAL_LINHAS + 1):
        # Sazonalidade leve: mais pedidos no 2o semestre (especialmente nov/dez)
        peso_dia = rng.random() ** 0.85
        data_pedido = DATA_INICIO + timedelta(days=int(peso_dia * dias_totais))

        categoria = rng.choices(categorias, weights=pesos_categorias, k=1)[0]
        produto, preco_base = rng.choice(CATALOGO[categoria])
        # Pequena variacao promocional de preco
        preco = round(preco_base * rng.choice([0.90, 0.95, 1.0, 1.0, 1.05]), 2)
        quantidade = rng.choices([1, 2, 3, 4], weights=[0.56, 0.26, 0.12, 0.06], k=1)[0]
        cidade = rng.choices(cidades, weights=pesos_cidades, k=1)[0]
        cliente_id = rng.choice(clientes)

        status_base = rng.choices(
            ["concluido", "cancelado", "pendente"],
            weights=[0.80, 0.12, 0.08],
            k=1,
        )[0]
        status = rng.choice(STATUS_VARIACOES[status_base])

        # Alterna formatos de data para testar conversao com pandas
        if idx % 10 == 0:
            data_str = data_pedido.strftime("%d/%m/%Y")
        else:
            data_str = data_pedido.strftime("%Y-%m-%d")

        # Pequeno ruido de espacos em categoria/cidade
        if idx % 17 == 0:
            categoria = f" {categoria} "
        if idx % 23 == 0:
            cidade = f" {cidade}"

        linhas.append({
            "pedido_id": f"PED-{idx:04d}",
            "data": data_str,
            "cliente_id": cliente_id,
            "categoria": categoria,
            "produto": produto,
            "quantidade": quantidade,
            "preco_unitario": preco,
            "cidade": cidade,
            "status": status,
        })

    # Adiciona 12 registros duplicados intencionais para testar remocao de duplicatas
    duplicados = rng.sample(linhas, k=12)
    linhas.extend(duplicados)

    # Adiciona 2 registros invalidos (data/preco ausente) para testar limpeza
    linhas.append({
        "pedido_id": "PED-9001",
        "data": "",
        "cliente_id": "CLI-010",
        "categoria": "Eletronicos",
        "produto": "Mouse Sem Fio",
        "quantidade": 1,
        "preco_unitario": 119.50,
        "cidade": "Sao Paulo",
        "status": "concluido",
    })
    linhas.append({
        "pedido_id": "PED-9002",
        "data": "2025-06-15",
        "cliente_id": "CLI-022",
        "categoria": "Moda",
        "produto": "Camiseta Basica",
        "quantidade": 2,
        "preco_unitario": None,
        "cidade": "Curitiba",
        "status": "Concluído",
    })

    df = pd.DataFrame(linhas)
    destino = Path(__file__).resolve().parent.parent / "data" / "raw" / "sales.csv"
    destino.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(destino, index=False, encoding="utf-8")
    print(f"Base sintetica salva em: {destino} ({len(df)} linhas)")
    return destino


if __name__ == "__main__":
    gerar_base()
