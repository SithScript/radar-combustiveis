-- Pergunta 3: bandeira branca × bandeirados no Brasil (comparação controlada)
-- Média ponderada pelo número de comparações de cada UF
SELECT
    produto,
    SUM(comparacoes) AS comparacoes,
    ROUND(
        SUM(diferenca_media * comparacoes) / SUM(comparacoes),
        3
    ) AS diferenca_media,
    ROUND(
        100 * SUM(
            pct_branca_mais_barata * comparacoes
        ) / SUM(comparacoes),
        1
    ) AS pct_branca_mais_barata
FROM ouro.resp_bandeira_branca
GROUP BY
    produto
ORDER BY produto;