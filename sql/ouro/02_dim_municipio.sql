-- Dimensão município: identificado por UF + nome (existem homônimos, ex.: Valença/BA e Valença/RJ)
CREATE OR REPLACE TABLE dim_municipio AS
SELECT
    ROW_NUMBER() OVER (ORDER BY uf, municipio)  AS municipio_id,
    regiao,
    uf,
    municipio
FROM (SELECT DISTINCT regiao, uf, municipio FROM prata);