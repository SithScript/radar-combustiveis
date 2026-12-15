-- Dimensão posto (SCD tipo 1): cadastro mais recente de cada CNPJ
CREATE OR REPLACE TABLE dim_posto AS
SELECT
    p.cnpj,
    p.revenda,
    p.bandeira          AS bandeira_atual,
    m.municipio_id,
    p.bairro,
    p.rua,
    p.numero,
    p.cep,
    p.data_coleta::DATE AS ultima_coleta
FROM prata AS p
    JOIN dim_municipio AS m
        ON m.uf = p.uf
        AND m.municipio = p.municipio
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY p.cnpj
    ORDER BY p.data_coleta DESC, p.produto
) = 1;