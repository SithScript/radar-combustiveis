-- Pergunta 4: cidades onde o preço da gasolina mais varia entre postos
SELECT
    uf,
    municipio,
    semanas,
    ROUND(postos_por_semana, 0) AS postos_por_semana,
    ROUND(amplitude_media, 2) AS amplitude_media,
    ROUND(100 * coef_variacao_medio, 1) AS cv_pct
FROM ouro.resp_dispersao_municipio
WHERE
    produto = 'GASOLINA'
    AND semanas >= 20
ORDER BY cv_pct DESC
LIMIT 15;