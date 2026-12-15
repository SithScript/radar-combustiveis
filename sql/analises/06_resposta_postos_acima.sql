-- Pergunta 2: postos de gasolina sistematicamente acima da mediana do próprio município
SELECT
    uf,
    municipio,
    revenda,
    bandeira_atual,
    semanas_observadas,
    ROUND(100 * pct_semanas_acima, 0) AS pct_semanas_acima,
    ROUND(diferenca_media, 2) AS acima_da_mediana
FROM ouro.resp_postos_acima_media
WHERE
    produto = 'GASOLINA'
    AND sistematicamente_acima
ORDER BY acima_da_mediana DESC
LIMIT 15;