-- Visão geral da camada Prata: volume, período e cobertura
SELECT
    COUNT(*)                                AS coletas,
    MIN(data_coleta)                        AS primeira_coleta,
    MAX(data_coleta)                        AS ultima_coleta,
    COUNT(DISTINCT ano_mes)                 AS meses,
    COUNT(DISTINCT cnpj)                    AS postos,
    COUNT(DISTINCT uf || '-' || municipio)  AS municipios,
    COUNT(DISTINCT uf)                      AS ufs
FROM prata;