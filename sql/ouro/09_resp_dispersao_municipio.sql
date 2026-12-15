-- Pergunta 4: em quais cidades o preço varia mais entre postos?
-- Mede a dispersão por município × semana × produto (com pelo menos 5 postos)
-- e resume por município × produto.
CREATE
OR
REPLACE
TABLE resp_dispersao_municipio AS
WITH
    semanal AS (
        SELECT d.semana, f.municipio_id, f.produto_id, f.cnpj, AVG(f.preco_venda) AS preco_posto
        FROM fato_preco AS f
            JOIN dim_data AS d USING (data)
        GROUP BY
            d.semana,
            f.municipio_id,
            f.produto_id,
            f.cnpj
    ),
    celulas AS (
        SELECT
            semana,
            municipio_id,
            produto_id,
            COUNT(*) AS postos,
            MAX(preco_posto) - MIN(preco_posto) AS amplitude,
            STDDEV_SAMP(preco_posto) / AVG(preco_posto) AS coef_variacao
        FROM semanal
        GROUP BY
            semana,
            municipio_id,
            produto_id
        HAVING
            COUNT(*) >= 5
    )
SELECT
    m.regiao,
    m.uf,
    m.municipio,
    pr.produto,
    COUNT(*) AS semanas,
    AVG(c.postos) AS postos_por_semana,
    AVG(c.amplitude) AS amplitude_media,
    AVG(c.coef_variacao) AS coef_variacao_medio
FROM
    celulas AS c
    JOIN dim_municipio AS m USING (municipio_id)
    JOIN dim_produto AS pr USING (produto_id)
GROUP BY
    m.regiao,
    m.uf,
    m.municipio,
    pr.produto;