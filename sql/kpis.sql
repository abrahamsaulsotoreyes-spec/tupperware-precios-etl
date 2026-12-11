-- KPIs del monitor de precios (SQLite: data/processed/tupperware.db)

-- 1. Productos y descuento promedio por campaña
SELECT c.orden, c.campana,
       COUNT(*)                         AS filas,
       COUNT(DISTINCT f.clave)          AS claves,
       ROUND(AVG(f.descuento_pct), 1)   AS descuento_prom_pct,
       ROUND(AVG(f.precio_oferta), 2)   AS precio_oferta_prom
FROM fact_precio f
JOIN dim_campana c USING (catalogo)
GROUP BY c.orden, c.campana
ORDER BY c.orden;

-- 2. Descuento promedio por categoría
SELECT p.categoria,
       COUNT(DISTINCT f.clave)        AS claves,
       ROUND(AVG(f.descuento_pct), 1) AS descuento_prom_pct,
       ROUND(MAX(f.descuento_pct), 1) AS descuento_max_pct
FROM fact_precio f
JOIN dim_producto p USING (clave)
WHERE f.descuento_pct IS NOT NULL
GROUP BY p.categoria
ORDER BY descuento_prom_pct DESC;

-- 3. Productos que más se repiten entre campañas
SELECT f.clave, p.nombre, COUNT(DISTINCT f.catalogo) AS campanas,
       MIN(f.precio_oferta) AS oferta_min, MAX(f.precio_oferta) AS oferta_max
FROM fact_precio f
JOIN dim_producto p USING (clave)
GROUP BY f.clave, p.nombre
HAVING campanas >= 3
ORDER BY campanas DESC, f.clave;

-- 4. Cambio de precio de oferta contra la campaña anterior (window functions)
WITH precio AS (
    SELECT f.clave, c.orden, c.campana, MIN(f.precio_oferta) AS oferta
    FROM fact_precio f JOIN dim_campana c USING (catalogo)
    WHERE f.precio_oferta IS NOT NULL
    GROUP BY f.clave, c.orden, c.campana
)
SELECT clave, campana, oferta,
       LAG(oferta) OVER (PARTITION BY clave ORDER BY orden)            AS oferta_anterior,
       ROUND(oferta - LAG(oferta) OVER (PARTITION BY clave ORDER BY orden), 2) AS cambio
FROM precio
ORDER BY clave, orden;

-- 5. Claves nuevas por campaña (primera vez que aparecen)
WITH primera AS (
    SELECT f.clave, MIN(c.orden) AS orden_inicial
    FROM fact_precio f JOIN dim_campana c USING (catalogo)
    GROUP BY f.clave
)
SELECT c.campana, COUNT(*) AS claves_nuevas
FROM primera p JOIN dim_campana c ON c.orden = p.orden_inicial
GROUP BY c.orden, c.campana
ORDER BY c.orden;
