"""
Junta as coletas numa base única: data/fato_partidas.csv

Regra: para cada temporada, se existe coleta da OGol ela é usada (cobre todas as
competições, inclusive Parazão, Copa Norte/Verde e Série C); senão, usa a ESPN.

Rode antes:  python coletar_dados.py   e   python coletar_ogol.py 2026
"""

from pathlib import Path

import pandas as pd

PASTA = Path(__file__).parent / "data"

COLUNAS = [
    "Data", "Temporada", "Competicao", "Fase", "Mando", "Adversario",
    "Gols_Pro", "Gols_Contra", "Resultado",
    "Posse", "Chutes", "Chutes_Alvo", "Chutes_Contra", "Chutes_Alvo_Contra",
    "Grandes_Chances", "Grandes_Chances_Contra", "Escanteios", "Escanteios_Contra",
    "Faltas", "Passes", "Passes_Certos",
    "Escudo_Adversario", "Fonte",
]


def main():
    ogol = pd.concat(
        [pd.read_csv(f).assign(Fonte="OGol") for f in sorted(PASTA.glob("ogol_jogos_*.csv"))],
        ignore_index=True,
    ) if list(PASTA.glob("ogol_jogos_*.csv")) else pd.DataFrame()

    espn = pd.read_csv(PASTA / "paysandu_jogos.csv").assign(Fonte="ESPN")
    if not ogol.empty:
        espn = espn[~espn["Temporada"].isin(ogol["Temporada"].unique())]

    base = pd.concat([espn, ogol], ignore_index=True).reindex(columns=COLUNAS)
    base["Data"] = pd.to_datetime(base["Data"])
    base = base.sort_values("Data").reset_index(drop=True)
    base.insert(0, "ID_Jogo", range(1, len(base) + 1))

    saida = PASTA / "fato_partidas.csv"
    base.to_csv(saida, index=False, encoding="utf-8-sig")

    print(f"{len(base)} jogos em {saida}\n")
    print(base.groupby(["Temporada", "Competicao", "Fonte"]).agg(
        Jogos=("ID_Jogo", "size"),
        Com_Posse=("Posse", "count"),
    ).to_string())


if __name__ == "__main__":
    main()
