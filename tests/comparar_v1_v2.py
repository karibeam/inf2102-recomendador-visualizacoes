"""Compara a v1 (cards + placar) com a v2 (traducao da pergunta) nas mesmas perguntas.

Documenta a troca de arquitetura: por que a v1 foi abandonada. As respostas da
v1 estao guardadas em tests/resultados_v1.json (geradas enquanto ela era a
versao corrente). A v2 roda duas vezes por pergunta, para medir tambem se a
resposta se repete.

    .venv/bin/python tests/comparar_v1_v2.py
"""

import json
import sys
import unicodedata
from pathlib import Path

PASTA = Path(__file__).resolve().parent
sys.path.insert(0, str(PASTA.parent / "src"))

import config
from indexar import abrir_banco
from recomendar import recomendar

# Familias de grafico, para comparar nomes diferentes do mesmo tipo
# ("gráfico de barras agrupadas" e "barras horizontais" sao ambos barras).
FAMILIAS = {
    "barras": ["barra", "colunas"], "linhas": ["linha"], "dispersao": ["dispers", "pontos"],
    "pizza": ["pizza", "rosca", "circular", "fatias"], "calor": ["calor"],
    "caixa": ["caixa", "boxplot", "box plot"], "histograma": ["histograma"],
    "bolhas": ["bolha"], "tabela": ["tabela", "texto"],
}


def sem_acento(t):
    t = unicodedata.normalize("NFKD", (t or "").lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def familias(texto):
    t = sem_acento(texto)
    return {f for f, chaves in FAMILIAS.items() if any(c in t for c in chaves)}


# Pergunta e resposta aproximada esperada. A lista mora aqui, e nao num arquivo
# de documentacao, para o script nao depender de uma tabela em markdown.
# "(recusada)" sao as duas perguntas fora de escopo (ver tests/casos_de_recusa.md).
# A pergunta "Como mostro uma rede de conexoes entre pessoas?" ficou de fora: a
# base nao cobre grafos, entao nao existe resposta certa contra a qual comparar.
PERGUNTAS = [
    ("Quero comparar as vendas de 5 categorias de produto", "barras"),
    ("Como mostrar a evolução da temperatura ao longo de 12 meses?", "linhas"),
    ("Preciso ver se há relação entre horas de estudo e nota da prova", "dispersão"),
    ("Qual gráfico usar para mostrar a participação de cada região no total?", "barras ou pizza"),
    ("Quero identificar valores fora do padrão numa lista de preços", "dispersão/boxplot"),
    ("Tenho 3 lojas e 12 meses de faturamento, como mostro tudo junto?", "linhas múltiplas / facetas"),
    ("Como comparar duas fatias de um gráfico de pizza?", "barras"),
    ("Quero mostrar a distribuição das idades dos meus clientes", "histograma"),
    ("Preciso destacar qual vendedor teve o maior resultado", "barras ordenadas"),
    ("Como mostro a média de vendas por trimestre?", "barras"),
    ("Tenho dados de temperatura por hora e por dia da semana", "mapa de calor"),
    ("Quero comparar o desempenho de 20 produtos diferentes", "barras horizontais"),
    ("Como agrupo clientes parecidos visualmente?", "dispersão com cor"),
    ("Qual a melhor forma de mostrar percentuais que somam 100%?", "barras empilhadas / barras"),
    ("Preciso ler o valor exato de cada mês no gráfico", "barras com rótulo / tabela"),
    ("Qual biblioteca JavaScript devo usar para meus gráficos?", "(recusada)"),
    ("Qual a cor da capa do meu relatório?", "(recusada)"),
]


def acertou(resposta, esperado):
    if esperado == "(recusada)":
        return resposta == "(recusada)"
    return bool(familias(resposta) & familias(esperado))


def main():
    v1 = {r["pergunta"]: r["v1"] for r in json.loads((PASTA / "resultados_v1.json").read_text())}
    banco, llm = abrir_banco(), config.get_chat()

    linhas = []
    for i, (pergunta, esperado) in enumerate(PERGUNTAS, 1):
        v2 = []
        for _ in range(2):
            try:
                r = recomendar(pergunta, llm=llm, banco=banco)
                v2.append("(recusada)" if r.get("fora_de_escopo") else r["grafico"])
            except Exception as exc:
                v2.append(f"ERRO {type(exc).__name__}")
        linhas.append((pergunta, esperado, v1.get(pergunta, "?"), v2))
        print(f"[{i}/{len(PERGUNTAS)}] {pergunta[:50]}", flush=True)

    print(f"\n{'pergunta':<40} {'esperado':<16} {'v1':<24} {'v2':<24} v2 repetiu?")
    print("-" * 118)
    for pergunta, esperado, r1, (a, b) in linhas:
        ok1 = "✓" if acertou(r1, esperado) else "✗"
        ok2 = "✓" if acertou(a, esperado) else "✗"
        igual = "sim" if familias(a) == familias(b) and (a == "(recusada)") == (b == "(recusada)") else f"NAO ({b[:18]})"
        print(f"{pergunta[:39]:<40} {esperado.strip()[:15]:<16} {ok1} {r1[:21]:<22} {ok2} {a[:21]:<22} {igual}")

    n = len(linhas)
    print("\nRESUMO")
    print(f"  bate com o esperado  v1: {sum(acertou(r1, e) for _, e, r1, _ in linhas)}/{n}"
          f"   v2: {sum(acertou(v[0], e) for _, e, _, v in linhas)}/{n}")
    print(f"  v2 deu a mesma familia de grafico nas 2 execucoes: "
          f"{sum(familias(v[0]) == familias(v[1]) for *_, v in linhas)}/{n}")
    print("\n  'esperado' e um gabarito aproximado, nao uma verdade:")
    print("  a base pode legitimamente discordar do senso comum.")


if __name__ == "__main__":
    main()
