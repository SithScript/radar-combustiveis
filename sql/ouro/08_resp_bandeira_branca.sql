-- Pergunta 3: postos de bandeira branca são mais baratos que os bandeirados?
-- Comparação controlada: só compara branca × bandeirada dentro do mesmo
-- município, semana e produto. Grão do resultado: UF × produto.
CREATE
OR
REPLACE
TABLE resp_bandeira_branca AS
WITH
    celulas AS (
        SELECT
            d.semana,
            f.municipio_id,
            f.produto_id,
            AVG(f.preco_venda) FILTER (
                WHERE
                    f.bandeira_na_coleta = 'BRANCA'
            ) AS preco_branca,
            AVG(f.preco_venda) FILTER (
                WHERE
                    f.bandeira_na_coleta <> 'BRANCA'
            ) AS preco_bandeirada
        FROM fato_preco AS f
            JOIN dim_data AS d USING (data)
        GROUP BY
            d.semana,
            f.municipio_id,
            f.produto_id
    )
SELECT
    m.uf,
    pr.produto,
    COUNT(*) AS comparacoes,
    AVG(
        c.preco_branca - c.preco_bandeirada
    ) AS diferenca_media,
    AVG(
        CASE
            WHEN c.preco_branca < c.preco_bandeirada THEN 1
            ELSE 0
        END
    ) AS pct_branca_mais_barata
FROM
    celulas AS c
    JOIN dim_municipio AS m USING (municipio_id)
    JOIN dim_produto AS pr USING (produto_id)
WHERE
    c.preco_branca IS NOT NULL
    AND c.preco_bandeirada IS NOT NULL
GROUP BY
    m.uf,
    pr.produto;