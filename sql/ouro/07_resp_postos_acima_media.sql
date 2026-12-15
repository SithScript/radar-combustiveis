-- Pergunta 2: quais postos cobram sistematicamente acima da mediana do próprio município?
-- Grão: posto × produto × município.
-- Regra: observado em pelo menos 8 semanas e acima da mediana em pelo menos 80% delas,
-- considerando só semanas com pelo menos 5 postos no município.
CREATE
OR
REPLACE
TABLE resp_postos_acima_media AS
WITH
    semanal AS (
        SELECT d.semana, f.cnpj, f.produto_id, f.municipio_id, AVG(f.preco_venda) AS preco_posto
        FROM fato_preco AS f
            JOIN dim_data AS d USING (data)
        GROUP BY
            d.semana,
            f.cnpj,
            f.produto_id,
            f.municipio_id
    ),
    comparado AS (
        SELECT
            *,
            MEDIAN (preco_posto) OVER (
                PARTITION BY
                    semana,
                    produto_id,
                    municipio_id
            ) AS mediana_municipio,
            COUNT(*) OVER (
                PARTITION BY
                    semana,
                    produto_id,
                    municipio_id
            ) AS postos_na_semana
        FROM semanal
    ),
    agregado AS (
        SELECT
            cnpj,
            produto_id,
            municipio_id,
            COUNT(*) AS semanas_observadas,
            COUNT(*) FILTER (
                WHERE
                    preco_posto > mediana_municipio
            ) AS semanas_acima,
            AVG(
                preco_posto - mediana_municipio
            ) AS diferenca_media
        FROM comparado
        WHERE
            postos_na_semana >= 5
        GROUP BY
            cnpj,
            produto_id,
            municipio_id
    )
SELECT
    a.cnpj,
    pt.revenda,
    pt.bandeira_atual,
    m.uf,
    m.municipio,
    pr.produto,
    a.semanas_observadas,
    a.semanas_acima,
    a.semanas_acima / a.semanas_observadas AS pct_semanas_acima,
    a.diferenca_media,
    a.semanas_observadas >= 8
    AND a.semanas_acima / a.semanas_observadas >= 0.80 AS sistematicamente_acima
FROM
    agregado AS a
    JOIN dim_posto AS pt ON pt.cnpj = a.cnpj
    JOIN dim_municipio AS m ON m.municipio_id = a.municipio_id
    JOIN dim_produto AS pr ON pr.produto_id = a.produto_id;