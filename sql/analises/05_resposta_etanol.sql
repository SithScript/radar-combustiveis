-- Pergunta 1: em novembro/2026, em que parcela das semanas e municípios o etanol compensou, por UF
SELECT
    uf,
    COUNT(DISTINCT municipio_id) AS municipios,
    COUNT(*) AS municipio_semanas,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE
                compensa_etanol
        ) / COUNT(*),
        1
    ) AS pct_compensa,
    ROUND(100 * MIN(razao), 1) AS menor_razao_pct,
    ROUND(100 * MAX(razao), 1) AS maior_razao_pct
FROM ouro.resp_etanol_municipio_semana
WHERE
    STRFTIME (semana, '%Y-%m') = '2026-11'
GROUP BY
    uf
ORDER BY pct_compensa DESC;