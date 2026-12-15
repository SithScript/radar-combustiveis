-- Pergunta 1: vale a pena abastecer com etanol?
-- Grão: município × semana. Compensa quando etanol / gasolina < 0,70.
CREATE
OR
REPLACE
TABLE resp_etanol_municipio_semana AS
WITH
    precos AS (
        SELECT
            d.semana,
            f.municipio_id,
            AVG(f.preco_venda) FILTER (
                WHERE
                    pr.produto = 'ETANOL'
            ) AS preco_etanol,
            AVG(f.preco_venda) FILTER (
                WHERE
                    pr.produto = 'GASOLINA'
            ) AS preco_gasolina,
            COUNT(DISTINCT f.cnpj) FILTER (
                WHERE
                    pr.produto = 'ETANOL'
            ) AS postos_etanol,
            COUNT(DISTINCT f.cnpj) FILTER (
                WHERE
                    pr.produto = 'GASOLINA'
            ) AS postos_gasolina
        FROM
            fato_preco AS f
            JOIN dim_data AS d USING (data)
            JOIN dim_produto AS pr USING (produto_id)
        GROUP BY
            d.semana,
            f.municipio_id
    )
SELECT
    p.semana,
    m.municipio_id,
    m.regiao,
    m.uf,
    m.municipio,
    p.preco_etanol,
    p.preco_gasolina,
    p.preco_etanol / p.preco_gasolina AS razao,
    p.preco_etanol / p.preco_gasolina < 0.70 AS compensa_etanol,
    p.postos_etanol,
    p.postos_gasolina
FROM precos AS p
    JOIN dim_municipio AS m USING (municipio_id)
WHERE
    p.preco_etanol IS NOT NULL
    AND p.preco_gasolina IS NOT NULL;