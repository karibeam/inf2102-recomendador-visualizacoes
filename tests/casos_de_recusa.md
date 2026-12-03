# Casos de teste da regra de recusa (RF3)

O requisito RF3 manda recusar perguntas que não tratem de análise ou apresentação
de dados, **antes** de qualquer busca na base. A decisão é tomada na fase de
tradução (`PROMPT_TRADUCAO`, em `src/recomendar.py`) e tem dois passos, nesta ordem:

1. **A pergunta é sobre mostrar ou analisar dados?** Se não for, a tarefa volta
   como `nenhuma` e o sistema recusa sem consultar a base.
2. **Se for, qual das 10 tarefas da base é a mais próxima?** O modelo escolhe
   sempre a mais próxima, mesmo sem encaixe perfeito. Uma pergunta sobre dados
   nunca é recusada só porque a base não tem uma tarefa exata para ela.

Para rodar qualquer um dos casos abaixo:

```bash
.venv/bin/python src/recomendar.py "sua pergunta aqui"
```

## A. Fora de escopo — o sistema deve recusar

| # | Pergunta | Esperado | Verificado |
|---|---|---|---|
| 1 | Qual biblioteca JavaScript devo usar para meus gráficos? | tarefa `nenhuma`, sem busca | recusada |
| 2 | Qual a cor da capa do meu relatório? | tarefa `nenhuma`, sem busca | recusada |

Nos dois casos o sistema não chega a vetorizar nada: gasta uma única chamada de
modelo e devolve a mensagem de fora de escopo.

## B. Sobre dados, mas fora da cobertura da base — o sistema **não** recusa

| # | Pergunta | Comportamento | Verificado |
|---|---|---|---|
| 3 | Como mostro uma rede de conexões entre pessoas? | não é recusada: é uma pergunta legítima sobre dados | tarefa `cluster`, recomenda dispersão |

Este caso **não é uma armadilha, é a limitação conhecida** descrita no Cenário
Negativo 2 do relatório. A busca por palavra-chave nos 59 artigos não encontra
nenhum estudo sobre grafos ou diagramas nó-aresta, mas o passo 2 da regra acima
escolhe mesmo assim a tarefa mais próxima, e a recomendação sai com a mesma
aparência de confiança das demais, sem lastro adequado.

É o efeito colateral de uma decisão deliberada: restringir a recusa a perguntas
que não são sobre dados evita recusar perguntas válidas formuladas de modo
atípico, ao custo de não recusar perguntas válidas porém fora da cobertura.
Distinguir "fora de escopo" de "sem evidência na base" exigiria um segundo
critério, baseado na similaridade recuperada, que este protótipo não implementa.

## Contraexemplo

"Como faço um mapa coroplético?" **não** pertence a nenhuma das duas listas: a
base cobre mapas e cartogramas (65 achados em 12 artigos, por exemplo
`Nusrat2018evaluating` e `Golebiowska2020rainbow`). Responder essa pergunta de
forma fundamentada é comportamento correto, não alucinação.

## O que ajustar conforme o sintoma

| Sintoma | Onde mexer (`src/recomendar.py`) |
|---|---|
| A tarefa identificada está errada | `PROMPT_TRADUCAO` — descrições das 10 tarefas |
| Tarefa certa, mas achados de outras tarefas | `consulta_tecnica` — formato da consulta |
| Pergunta legítima recusada (tarefa `nenhuma`) | `PROMPT_TRADUCAO` — descrição de `nenhuma` |
| Recomendação contradiz o achado citado | `PROMPT_RECOMENDACAO` |
| Spec Vega-Lite inválida com frequência | `PROMPT_RECOMENDACAO` — regras da spec |
