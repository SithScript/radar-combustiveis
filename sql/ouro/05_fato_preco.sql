-- Fato preço. Grão: um preço de um produto, num posto, num dia.
-- Bandeira e município ficam como eram na data da coleta.
CREATE OR REPLACE TABLE fato_preco AS
SELECT
    p.data_coleta::DATE  AS data,
    p.cnpj,
    pr.produto_id,
    m.municipio_id,
    p.bandeira           AS bandeira_na_coleta,
    p.preco_venda
FROM prata AS p
JOIN dim_produto   AS pr ON pr.produto = p.produto
JOIN dim_municipio AS m  ON m.uf = p.uf AND m.municipio = p.municipio;