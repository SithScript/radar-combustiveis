-- Razão etanol/gasolina por UF no último mês: abaixo de 70% compensa o etanol
WITH
    medias AS (
        SELECT
            uf,
            AVG(preco_venda) FILTER (
                WHERE
                    produto = 'ETANOL'
            ) AS etanol,
            AVG(preco_venda) FILTER (
                WHERE
                    produto = 'GASOLINA'
            ) AS gasolina
        FROM prata
        WHERE
            ano_mes = '2026-11'
        GROUP BY
            uf
    )
SELECT
    uf,
    ROUND(etanol, 2) AS etanol,
    ROUND(gasolina, 2) AS gasolina,
    ROUND(etanol / gasolina * 100, 1) AS razao_pct,
    etanol / gasolina < 0.70 AS compensa_etanol
FROM medias
ORDER BY razao_pct;