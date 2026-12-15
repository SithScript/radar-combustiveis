-- Dimensão data: calendário completo do período, com atributos de tempo
CREATE OR REPLACE TABLE dim_data AS
WITH limites AS (
    SELECT
        MIN(data_coleta)::DATE  AS inicio,
        MAX(data_coleta)::DATE  AS fim
    FROM prata
),
dias AS (
    SELECT UNNEST(GENERATE_SERIES(inicio::TIMESTAMP, fim::TIMESTAMP, INTERVAL 1 DAY))::DATE AS data
    FROM limites
)
SELECT
    data,
    YEAR(data)                       AS ano,
    MONTH(data)                      AS mes,
    STRFTIME(data, '%Y-%m')          AS ano_mes,
    DATE_TRUNC('week', data)::DATE   AS semana,
    ISODOW(data)                     AS dia_semana
FROM dias
ORDER BY data;