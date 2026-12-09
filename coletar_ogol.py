"""
Coletor da OGol (ogol.com.br) - todas as competições do Paysandu numa temporada,
incluindo as que a ESPN não cobre: Paraense, Copa Norte/Copa Verde e Série C.

Para cada jogo, entra na página da partida e pega as estatísticas por time
(posse, chutes, grandes chances, passes, escanteios, faltas...).

Saída:
    data/ogol_jogos_<ano>.csv   -> uma linha por partida
    data/raw/ogol/*.html        -> cache das páginas (cada página é baixada uma vez só)

Uso:
    python coletar_ogol.py          # 2026
    python coletar_ogol.py 2025     # outra temporada
"""

import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE = "https://www.ogol.com.br"
EQUIPE = "/equipe/paysandu/8920"
TIME_NOME = "Paysandu"

PASTA_DADOS = Path(__file__).parent / "data"
PASTA_CACHE = PASTA_DADOS / "raw" / "ogol"
PAUSA_SEGUNDOS = 1.5  # intervalo entre requisições: não sobrecarregar o site

sessao = requests.Session()
sessao.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "Accept-Language": "pt-BR,pt;q=0.9",
})

# Nome da competição na OGol -> nome padronizado no projeto
def padronizar_competicao(nome: str) -> str:
    nome = re.sub(r"\s*\d{4}(/\d{2,4})?$", "", nome).strip()  # tira o ano do fim
    mapa = {
        "Brasileirão Série A": "Série A",
        "Brasileirão Série B": "Série B",
        "Brasileirão Série C": "Série C",
        "Paraense": "Parazão",
    }
    return mapa.get(nome, nome)

# Estatísticas da página do jogo que viram colunas (nome na OGol -> coluna)
ESTATISTICAS = {
    "Posse de Bola": "Posse",
    "Chutes": "Chutes",
    "Chutes a gol": "Chutes_Alvo",
    "Chutes de dentro da área": "Chutes_Dentro_Area",
    "Grandes chances criadas": "Grandes_Chances",
    "Grandes chances perdidas": "Grandes_Chances_Perdidas",
    "Escanteios": "Escanteios",
    "Faltas": "Faltas",
    "Total Passes": "Passes",
    "Passes Certos": "Passes_Certos",
    "Passes Chave": "Passes_Chave",
    "Cruzamentos": "Cruzamentos",
    "Divididas ganhas": "Divididas_Ganhas",
    "Interceptações": "Interceptacoes",
    "Defesas": "Defesas_Goleiro",
    "Impedimentos": "Impedimentos",
}


def baixar_html(caminho: str, arquivo_cache: Path, usar_cache: bool = True) -> str:
    if usar_cache and arquivo_cache.exists():
        return arquivo_cache.read_text(encoding="utf-8")

    for tentativa in range(3):  # o site às vezes demora: tenta de novo
        try:
            resposta = sessao.get(BASE + caminho, timeout=45)
            resposta.raise_for_status()
            break
        except requests.RequestException:
            if tentativa == 2:
                raise
            time.sleep(5 * (tentativa + 1))
    html = resposta.content.decode("utf-8")

    arquivo_cache.parent.mkdir(parents=True, exist_ok=True)
    arquivo_cache.write_text(html, encoding="utf-8")
    time.sleep(PAUSA_SEGUNDOS)
    return html


def listar_jogos(ano: int) -> list[dict]:
    """Lê a lista 'todos os jogos' do ano (com paginação)."""
    jogos, pagina = {}, 1
    # Temporada em andamento muda toda semana: não reaproveita o cache da lista
    usar_cache = ano < pd.Timestamp.today().year

    while True:
        caminho = (f"{EQUIPE}/todos-os-jogos?grp=1&compet_id_jogos=0&ano={ano}"
                   f"&ano_fim={ano}&type=year&page={pagina}")
        html = baixar_html(caminho, PASTA_CACHE / f"lista_{ano}_p{pagina}.html", usar_cache)
        sopa = BeautifulSoup(html, "lxml")

        novos = 0
        for tr in sopa.select("tr.parent[id]"):
            tds = tr.find_all("td")
            link = tr.select_one("td.result a")
            if len(tds) < 9 or link is None:
                continue
            jogo_id = tr["id"]
            if jogo_id in jogos:
                continue
            jogos[jogo_id] = {
                "ID_OGOL": jogo_id,
                "Data": tds[1].get_text(strip=True),
                "Hora": tds[2].get_text(strip=True),
                "Mando_bruto": tds[3].get_text(strip=True),   # (C), (F) ou (N)
                "Adversario": tds[5].get_text(strip=True),
                "Escudo_Adversario": escudo_ogol(tds[4]),
                "Placar": link.get_text(strip=True),           # mandante-visitante
                "Competicao_bruta": tds[7].get_text(strip=True),
                "Fase": tds[8].get_text(strip=True),
                "link": link["href"],
            }
            novos += 1

        tem_proxima = sopa.find("a", href=re.compile(rf"page={pagina + 1}\b"))
        if novos == 0 or not tem_proxima:
            break
        pagina += 1

    return list(jogos.values())


def escudo_ogol(td) -> str | None:
    """URL do escudo em boa resolução (a lista usa miniaturas 50x50)."""
    img = td.find("img")
    if not img or "logos/equipas/" not in img.get("src", ""):
        return None
    return "https://cdn-img.staticzz.com/img/logos/" + img["src"].split("/logos/", 1)[1]


def numero(texto: str):
    m = re.search(r"-?\d+(?:[.,]\d+)?", texto)
    return float(m.group().replace(",", ".")) if m else None


def estatisticas_do_jogo(jogo: dict) -> dict:
    """Extrai as estatísticas do Paysandu e do adversário da página da partida."""
    html = baixar_html(jogo["link"], PASTA_CACHE / "jogos" / f"{jogo['ID_OGOL']}.html")
    sopa = BeautifulSoup(html, "lxml")

    # Cada número aparece como <div class="num" title="{Estatística} {Time} {valor}">
    pro, contra = {}, {}
    titulos = [d["title"] for d in sopa.select("div.num[title]")]
    for i in range(0, len(titulos) - 1, 2):
        t1, t2 = titulos[i], titulos[i + 1]
        # Um dos dois títulos é do Paysandu; dele tiramos o nome da estatística
        if f" {TIME_NOME} " in t1:
            t_pay, t_adv = t1, t2
        elif f" {TIME_NOME} " in t2:
            t_pay, t_adv = t2, t1
        else:
            continue
        nome_stat = t_pay.split(f" {TIME_NOME} ")[0]
        if nome_stat in ESTATISTICAS and nome_stat not in pro:  # a 1ª ocorrência vale
            pro[nome_stat] = numero(t_pay.rsplit(" ", 1)[-1])
            contra[nome_stat] = numero(t_adv.rsplit(" ", 1)[-1])

    linha = {}
    for nome_ogol, coluna in ESTATISTICAS.items():
        linha[coluna] = pro.get(nome_ogol)
        linha[coluna + "_Contra"] = contra.get(nome_ogol)
    linha["Tem_Estatisticas"] = bool(pro)
    return linha


def montar_linha(jogo: dict) -> dict | None:
    m = re.fullmatch(r"(\d+)-(\d+)", jogo["Placar"])
    if not m:
        return None  # jogo ainda não disputado / adiado

    gols_mandante, gols_visitante = int(m[1]), int(m[2])
    em_casa = jogo["Mando_bruto"] == "(C)"
    # No mando neutro a OGol também mostra o Paysandu na ordem do placar oficial;
    # tratamos como "Neutro" e usamos o resultado (V/E/D) para orientar o placar.
    if em_casa:
        gols_pro, gols_contra = gols_mandante, gols_visitante
    else:
        gols_pro, gols_contra = gols_visitante, gols_mandante

    resultado = "V" if gols_pro > gols_contra else "D" if gols_pro < gols_contra else "E"

    return {
        "Data": jogo["Data"],
        "Temporada": int(jogo["Data"][:4]),
        "Competicao": padronizar_competicao(jogo["Competicao_bruta"]),
        "Fase": jogo["Fase"],
        "Mando": {"(C)": "Casa", "(F)": "Fora"}.get(jogo["Mando_bruto"], "Neutro"),
        "Adversario": jogo["Adversario"],
        "Escudo_Adversario": jogo["Escudo_Adversario"],
        "Gols_Pro": gols_pro,
        "Gols_Contra": gols_contra,
        "Resultado": resultado,
        **estatisticas_do_jogo(jogo),
        "ID_OGOL": jogo["ID_OGOL"],
        "Link_OGOL": BASE + jogo["link"],
    }


def main():
    ano = int(sys.argv[1]) if len(sys.argv) > 1 else 2026

    jogos = listar_jogos(ano)
    print(f"{len(jogos)} jogos encontrados em {ano}. Lendo as páginas das partidas...")

    linhas = []
    for n, jogo in enumerate(jogos, 1):
        try:
            linha = montar_linha(jogo)
        except Exception as erro:
            print(f"  ! pulando {jogo['link']}: {erro}")
            continue
        if linha:
            linhas.append(linha)
        if n % 10 == 0:
            print(f"  {n}/{len(jogos)}")

    df = pd.DataFrame(linhas).sort_values("Data").reset_index(drop=True)
    PASTA_DADOS.mkdir(exist_ok=True)
    saida = PASTA_DADOS / f"ogol_jogos_{ano}.csv"
    df.to_csv(saida, index=False, encoding="utf-8-sig")

    print(f"\nSucesso! {len(df)} jogos salvos em {saida}")
    resumo = df.groupby("Competicao").agg(
        Jogos=("Resultado", "size"),
        V=("Resultado", lambda r: (r == "V").sum()),
        E=("Resultado", lambda r: (r == "E").sum()),
        D=("Resultado", lambda r: (r == "D").sum()),
        GP=("Gols_Pro", "sum"),
        GC=("Gols_Contra", "sum"),
        Com_Stats=("Tem_Estatisticas", "sum"),
    )
    print(resumo.to_string())


if __name__ == "__main__":
    main()
