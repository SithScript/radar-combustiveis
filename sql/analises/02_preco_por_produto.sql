-- Preço de venda por produto em todo o período
SELECT
    produto,
    COUNT(*) AS coletas,
    ROUND(AVG(preco_venda), 2) AS preco_medio,
    ROUND(MEDIAN (preco_venda), 2) AS preco_mediano,
    MIN(preco_venda) AS minimo,
    MAX(preco_venda) AS maximo
FROM prata
GROUP BY
    produto
ORDER BY preco_medio;