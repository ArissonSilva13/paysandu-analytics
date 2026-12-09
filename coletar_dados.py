"""
Coletor de dados do Paysandu (Fase 2/3 do projeto paysandu-analytics).

Fonte: API pública da ESPN (a mesma que alimenta o site espn.com).
Por que não o FBref? O FBref está atrás do Cloudflare e devolve 403
para requisições automáticas (pd.read_html / requests).

Saída:
    data/paysandu_jogos.csv  -> uma linha por partida, já limpa
    data/raw/*.json          -> cache das respostas da API (evita baixar de novo)

Uso:
    python coletar_dados.py                 # temporadas padrão
    python coletar_dados.py 2023 2024 2025  # temporadas escolhidas
"""

import json
import sys
import time
from pathlib import Path

import pandas as pd
import requests

TEAM_ID = "15424"  # ID do Paysandu na ESPN
TEMPORADAS_PADRAO = [2024, 2025, 2026]

BASE = "https://site.api.espn.com/apis/site/v2/sports/soccer/all"
PASTA_DADOS = Path(__file__).parent / "data"
PASTA_RAW = PASTA_DADOS / "raw"

# Tradução dos nomes de competição da ESPN para o padrão do projeto
COMPETICOES = {
    "bra.1": "Série A",
    "bra.2": "Série B",
    "bra.3": "Série C",
    "bra.copa_do_brazil": "Copa do Brasil",
}

sessao = requests.Session()
sessao.headers["User-Agent"] = "paysandu-analytics/0.1 (projeto de estudo)"


def baixar_json(url: str, arquivo_cache: Path, usar_cache: bool = True) -> dict:
    """Baixa um JSON, guardando uma cópia local para não repetir a requisição."""
    if usar_cache and arquivo_cache.exists():
        return json.loads(arquivo_cache.read_text(encoding="utf-8"))

    resposta = sessao.get(url, timeout=30)
    resposta.raise_for_status()
    dados = resposta.json()

    arquivo_cache.parent.mkdir(parents=True, exist_ok=True)
    arquivo_cache.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
    time.sleep(0.3)  # educação com o servidor
    return dados


def buscar_calendario(temporada: int) -> list[dict]:
    """Lista de jogos do Paysandu em uma temporada (todas as competições na ESPN)."""
    url = f"{BASE}/teams/{TEAM_ID}/schedule?season={temporada}"
    # O calendário da temporada atual muda; não usamos cache para ela
    usar_cache = temporada < pd.Timestamp.today().year
    dados = baixar_json(url, PASTA_RAW / f"calendario_{temporada}.json", usar_cache)
    return dados.get("events", [])


def buscar_estatisticas(event_id: str) -> dict:
    """Estatísticas por time de uma partida (posse, chutes...). Jogos encerrados não mudam."""
    url = f"{BASE}/summary?event={event_id}"
    dados = baixar_json(url, PASTA_RAW / "jogos" / f"{event_id}.json")

    stats = {}
    for time_ in dados.get("boxscore", {}).get("teams", []):
        valores = {s["name"]: s.get("displayValue") for s in time_.get("statistics", [])}
        stats[time_["team"]["id"]] = valores
    return stats


def para_numero(valor):
    try:
        return float(valor)
    except (TypeError, ValueError):
        return None


def montar_linha(evento: dict) -> dict | None:
    """Transforma um evento da ESPN em uma linha da nossa tabela."""
    comp = evento["competitions"][0]
    if comp["status"]["type"]["name"] != "STATUS_FULL_TIME":
        return None  # jogo futuro, adiado ou em andamento

    paysandu = next(c for c in comp["competitors"] if c["team"]["id"] == TEAM_ID)
    adversario = next(c for c in comp["competitors"] if c["team"]["id"] != TEAM_ID)

    gols_pro = int(paysandu["score"]["value"])
    gols_contra = int(adversario["score"]["value"])
    resultado = "V" if gols_pro > gols_contra else "D" if gols_pro < gols_contra else "E"

    slug = evento.get("league", {}).get("slug", "")
    stats = buscar_estatisticas(evento["id"])
    s_pro = stats.get(TEAM_ID, {})
    s_contra = stats.get(adversario["team"]["id"], {})

    return {
        "Data": pd.to_datetime(evento["date"]).tz_convert("America/Belem").date(),
        "Temporada": evento.get("season", {}).get("year"),
        "Competicao": COMPETICOES.get(slug, evento.get("league", {}).get("name", slug)),
        "Mando": "Casa" if paysandu["homeAway"] == "home" else "Fora",
        "Estadio": comp.get("venue", {}).get("fullName"),
        "Adversario": adversario["team"]["displayName"],
        "Escudo_Adversario": (adversario["team"].get("logos") or [{}])[0].get("href")
                             or adversario["team"].get("logo"),
        "Gols_Pro": gols_pro,
        "Gols_Contra": gols_contra,
        "Resultado": resultado,
        "Posse": para_numero(s_pro.get("possessionPct")),
        "Chutes": para_numero(s_pro.get("totalShots")),
        "Chutes_Alvo": para_numero(s_pro.get("shotsOnTarget")),
        "Chutes_Contra": para_numero(s_contra.get("totalShots")),
        "Chutes_Alvo_Contra": para_numero(s_contra.get("shotsOnTarget")),
        "Escanteios": para_numero(s_pro.get("wonCorners")),
        "Publico": comp.get("attendance") or None,
        "ID_ESPN": evento["id"],
    }


def main():
    temporadas = [int(a) for a in sys.argv[1:]] or TEMPORADAS_PADRAO
    linhas = []

    for temporada in temporadas:
        eventos = buscar_calendario(temporada)
        print(f"Temporada {temporada}: {len(eventos)} jogos no calendário")
        for evento in eventos:
            try:
                linha = montar_linha(evento)
            except Exception as erro:  # um jogo com dado estranho não derruba a coleta
                print(f"  ! pulando jogo {evento.get('id')}: {erro}")
                continue
            if linha:
                linhas.append(linha)

    if not linhas:
        print("Nenhum jogo encerrado encontrado.")
        return

    df = (
        pd.DataFrame(linhas)
        .drop_duplicates(subset="ID_ESPN")
        .sort_values("Data")
        .reset_index(drop=True)
    )

    PASTA_DADOS.mkdir(exist_ok=True)
    saida = PASTA_DADOS / "paysandu_jogos.csv"
    df.to_csv(saida, index=False, encoding="utf-8-sig")  # utf-8-sig abre certo no Excel

    print(f"\nSucesso! {len(df)} jogos salvos em {saida}")
    print("\nJogos por competição:")
    print(df.groupby(["Temporada", "Competicao"]).size().to_string())
    print("\nÚltimos 5 jogos:")
    print(df[["Data", "Competicao", "Mando", "Adversario", "Gols_Pro", "Gols_Contra", "Resultado", "Posse"]].tail().to_string(index=False))


if __name__ == "__main__":
    main()
