-- Dimensão produto: um registro por combustível
CREATE OR REPLACE TABLE dim_produto AS
SELECT
    ROW_NUMBER() OVER (ORDER BY produto)  AS produto_id,
    produto,
    CASE
        WHEN produto LIKE 'GASOLINA%' THEN 'GASOLINA'
        ELSE 'ETANOL'
    END                                   AS combustivel
FROM (SELECT DISTINCT produto FROM prata);