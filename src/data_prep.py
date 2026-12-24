"""Camada de preparacao e limpeza de dados do Data Pilot.

Le data/raw/sales.csv, converte datas, padroniza status/textos, remove
duplicados e registros invalidos, cria a coluna `receita` e salva o
arquivo limpo em data/processed/sales_clean.csv com `;` como separador
e `,` como separador decimal.
"""

from pathlib import Path
import unicodedata
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_PATH = BASE_DIR / "data" / "raw" / "sales.csv"
CLEAN_PATH = BASE_DIR / "data" / "processed" / "sales_clean.csv"


def _normalizar_texto(valor: str) -> str:
    """Remove espacos extras, acentos e converte para minusculas."""
    texto = str(valor).strip().lower()
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return texto


def _converter_data(serie: pd.Series) -> pd.Series:
    """Converte datas mistas (YYYY-MM-DD e DD/MM/YYYY) para datetime."""
    datas = pd.to_datetime(serie, format="%Y-%m-%d", errors="coerce")
    faltantes = datas.isna()
    if faltantes.any():
        datas_br = pd.to_datetime(serie[faltantes], format="%d/%m/%Y", errors="coerce")
        datas = datas.fillna(datas_br)
    return datas


def prepare_data(raw_path: Path = RAW_PATH, clean_path: Path = CLEAN_PATH) -> tuple[pd.DataFrame, dict]:
    """Executa toda a limpeza da base e salva o CSV limpo (; e virgula)."""
    if not raw_path.exists():
        raise FileNotFoundError(
            f"Arquivo bruto nao encontrado em {raw_path}. "
            "Execute `python -m src.generate_sample_data` ou coloque seu sales.csv la."
        )

    df = pd.read_csv(raw_path, encoding="utf-8")
    linhas_iniciais = len(df)

    # Remove duplicados exatos e depois por pedido_id caso haja repeticao
    df = df.drop_duplicates()
    if "pedido_id" in df.columns:
        df = df.drop_duplicates(subset=["pedido_id"], keep="first")
    apos_duplicados = len(df)

    # Padroniza colunas textuais e status
    for col in ["categoria", "produto", "cidade"]:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()

    df["status"] = df["status"].apply(_normalizar_texto)

    # Converte datas e tipos numericos
    df["data"] = _converter_data(df["data"])
    df["quantidade"] = pd.to_numeric(df["quantidade"], errors="coerce")
    df["preco_unitario"] = pd.to_numeric(df["preco_unitario"], errors="coerce")

    # Remove linhas invalidas sem data, quantidade ou preco valido
    df = df.dropna(subset=["data", "quantidade", "preco_unitario"])
    df = df[(df["quantidade"] > 0) & (df["preco_unitario"] > 0)].copy()

    df["quantidade"] = df["quantidade"].astype(int)
    df["receita"] = (df["quantidade"] * df["preco_unitario"]).round(2)
    df["mes"] = df["data"].dt.to_period("M").astype(str)

    # Ordena cronologicamente
    df = df.sort_values(by=["data", "pedido_id"]).reset_index(drop=True)

    # Salva com ';' como separador e ',' como decimal conforme especificado
    clean_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(clean_path, sep=";", decimal=",", index=False, encoding="utf-8")

    resumo = {
        "linhas_brutas": linhas_iniciais,
        "duplicados_removidos": linhas_iniciais - apos_duplicados,
        "invalidos_removidos": apos_duplicados - len(df),
        "linhas_finais": len(df),
        "caminho_saida": str(clean_path),
    }
    return df, resumo


def load_clean_data(clean_path: Path = CLEAN_PATH) -> pd.DataFrame:
    """Carrega o arquivo limpo usando os mesmos separadores (; e virgula)."""
    if not clean_path.exists():
        df, _ = prepare_data(clean_path=clean_path)
        return df

    df = pd.read_csv(clean_path, sep=";", decimal=",", encoding="utf-8")
    df["data"] = pd.to_datetime(df["data"])
    df["quantidade"] = df["quantidade"].astype(int)
    df["preco_unitario"] = df["preco_unitario"].astype(float)
    df["receita"] = df["receita"].astype(float)
    return df


if __name__ == "__main__":
    _, relatorio = prepare_data()
    print("Limpeza concluida!")
    for chave, valor in relatorio.items():
        print(f"  - {chave}: {valor}")
