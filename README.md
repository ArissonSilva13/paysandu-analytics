# ⚽ Paysandu Analytics

Dashboard interativo de desempenho do **Paysandu Sport Club** (Belém-PA), construído do zero em Python: coleta automatizada de dados, limpeza, modelagem e visualização.

Desenvolvido por **Árisson Rodrigues**.

**🔗 [Acesse o dashboard ao vivo](https://paysandu-analytics-ivebj8nwhrynwvxm8kyzmj.streamlit.app/)**

![Visão geral do dashboard](assets/dashboard.png)

## O que o dashboard mostra

- **Indicadores da temporada:** jogos, aproveitamento, campanha (V-E-D), gols pró e contra por jogo
- **Jogo a jogo:** saldo de gols de cada partida, colorido por resultado
- **Forma recente:** aproveitamento móvel dos últimos 5 jogos
- **Aproveitamento por competição** e **desempenho em casa x fora**
- **Estatísticas de jogo:** chutes, chutes no alvo, escanteios e posse de bola x resultado
- **Tabela de jogos** com escudo dos adversários e download em CSV
- Filtros por temporada, competição e mando de campo

![Estatísticas de jogo](assets/estatisticas.png)

## Dados

| Temporadas | Competições | Fonte |
|---|---|---|
| 2024–2025 | Série B, Copa do Brasil | API pública da ESPN |
| 2026 | Série C, Parazão, Copa Norte, Copa Verde, Copa do Brasil | [OGol](https://www.ogol.com.br) (web scraping) |

São **129 partidas** no total. Os números de 2026 foram conferidos com a campanha oficial: Série C 1ª fase com 29 pontos em 19 jogos e 2ª fase com 5 pontos em 6 jogos.

**Limitações conhecidas**
- Estatísticas detalhadas (posse, chutes) existem para 22 dos 49 jogos de 2026: a fonte não registra todas as partidas. O dashboard sempre informa o tamanho da amostra e só exibe médias com pelo menos 5 jogos.
- Não há xG (gols esperados): nenhuma fonte gratuita acessível oferece o dado para a Série C e os estaduais.

## Como foi construído

```
coletar_dados.py   → ESPN API      → data/paysandu_jogos.csv
coletar_ogol.py    → OGol (HTML)   → data/ogol_jogos_2026.csv
montar_base.py     → junta tudo    → data/fato_partidas.csv
app.py             → dashboard Streamlit + Plotly
```

Decisões técnicas:
- **Fontes testadas antes de escolher:** FBref, Sofascore e zerozero bloqueiam acesso automatizado (Cloudflare/403); ESPN e OGol respondem e foram usadas.
- **Coleta responsável:** cache local de cada página (nada é baixado duas vezes), pausa entre requisições e novas tentativas em caso de timeout.
- **Uma linha por partida:** tabela fato com data, competição, fase, mando, adversário, placar, resultado e ~16 estatísticas por time.
- **Visualização:** paleta validada para daltonismo, cores do clube tiradas do próprio escudo.

**Stack:** Python · pandas · requests · BeautifulSoup · Streamlit · Plotly

## Rodando localmente

```bash
git clone https://github.com/ArissonSilva13/paysandu-analytics.git
cd paysandu-analytics
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt

streamlit run app.py
```

Para atualizar os dados:

```bash
python coletar_dados.py         # ESPN (2024-2026)
python coletar_ogol.py 2026     # OGol (temporada 2026)
python montar_base.py           # gera data/fato_partidas.csv
```

## Próximos passos

- [ ] Elenco e estatísticas por jogador (Transfermarkt / escalações da OGol)
- [ ] Temporadas anteriores com todas as competições
- [ ] Modelo simples de gols esperados a partir de chutes e grandes chances

## Autor

**Árisson Rodrigues**
GitHub: [@ArissonSilva13](https://github.com/ArissonSilva13)

Sugestões e feedback são bem-vindos: abra uma *issue* ou entre em contato.

---

Projeto de estudo, sem fins comerciais. Escudos e marcas pertencem aos respectivos clubes; dados de ESPN e OGol.
