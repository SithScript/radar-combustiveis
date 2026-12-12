-- Postos com gasolina mais cara em relação à média do próprio município (último mês)
WITH
    preco_por_posto AS (
        SELECT
            uf,
            municipio,
            cnpj,
            revenda,
            AVG(preco_venda) AS preco_posto
        FROM prata
        WHERE
            produto = 'GASOLINA'
            AND ano_mes = '2026-11'
        GROUP BY
            uf,
            municipio,
            cnpj,
            revenda
    ),
    comparado AS (
        SELECT
            *,
            AVG(preco_posto) OVER (
                PARTITION BY
                    uf,
                    municipio
            ) AS media_municipio,
            COUNT(*) OVER (
                PARTITION BY
                    uf,
                    municipio
            ) AS postos_no_municipio
        FROM preco_por_posto
    )
SELECT
    uf,
    municipio,
    revenda,
    ROUND(preco_posto, 2) AS preco_posto,
    ROUND(media_municipio, 2) AS media_municipio,
    ROUND(
        preco_posto - media_municipio,
        2
    ) AS acima_da_media,
    postos_no_municipio
FROM comparado
WHERE
    postos_no_municipio >= 10
ORDER BY acima_da_media DESC
LIMIT 10;