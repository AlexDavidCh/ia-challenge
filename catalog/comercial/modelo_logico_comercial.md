# Modelo Lógico del Dataset `comercial`

## Objetivo

Definir la estructura analítica única `comercial` a partir de las tablas fuente:

- `sales` (hechos base)
- `customers` (dimensión cliente)
- `products` (dimensión producto)
- `shops` (dimensión sucursal)

## Granularidad

Una fila por **línea de venta** (registro de `sales`).

## Estrategia de joins

Tabla base: `sales`.

1. `sales.cod_cliente = customers.id_cliente` (`left join`)
2. `sales.cod_producto = products.id_producto` (`left join`)
3. `sales.cod_sucursal = shops.id_sucursal` (`left join`)

Decisión: usar `left join` en las 3 dimensiones para no perder ventas por problemas de integridad referencial.  
Caso detectado: existen 20 registros con `cod_sucursal` sin match en `shops`.

## Reglas de negocio y calidad

1. Mantener 100% de filas de `sales`.
2. Estandarizar texto en columnas string con `trim`.
3. Mantener `estado` de cliente en minúscula.
4. Asegurar `fecha_venta` como fecha.
5. Crear métrica `total_linea = cantidad * precio_unitario`.
6. Marcar sucursal faltante con bandera `shop_missing` (true/false).
7. Evitar colisiones de nombres usando prefijos por dominio (`customer_`, `product_`, `shop_`).

## Esquema objetivo propuesto (`comercial`)

### Identificadores y tiempo

- `factura_id` (de `sales.cod_factura`)
- `fecha_venta`
- `cliente_id` (de `sales.cod_cliente`)
- `producto_id` (de `sales.cod_producto`)
- `sucursal_id` (de `sales.cod_sucursal`)

### Métricas de venta

- `cantidad`
- `precio_unitario_venta` (de `sales.precio_unitario`)
- `total_linea` (`cantidad * precio_unitario_venta`)

### Atributos de cliente

- `customer_identificacion`
- `customer_nombre`
- `customer_email`
- `customer_telefono`
- `customer_direccion`
- `customer_estado`

### Atributos de producto

- `product_nombre`
- `product_descripcion`
- `product_marca`
- `product_precio_catalogo` (de `products.precio_unitario`)
- `product_stock`

### Atributos de sucursal

- `shop_nombre`
- `shop_ciudad`
- `shop_latitud`
- `shop_longitud`
- `shop_missing` (boolean)

### Trazabilidad

- `source_table` (desde `sales`)
- `ingestion_ts` (desde `sales`)
- `build_ts_utc` (timestamp UTC de construcción de `comercial`)

## SQL lógico de referencia

```sql
SELECT
  s.cod_factura                            AS factura_id,
  s.fecha_venta                            AS fecha_venta,
  s.cod_cliente                            AS cliente_id,
  s.cod_producto                           AS producto_id,
  s.cod_sucursal                           AS sucursal_id,
  s.cantidad                               AS cantidad,
  s.precio_unitario                        AS precio_unitario_venta,
  s.cantidad * s.precio_unitario           AS total_linea,
  c.identificacion                         AS customer_identificacion,
  c.nombre                                 AS customer_nombre,
  c.email                                  AS customer_email,
  c.telefono                               AS customer_telefono,
  c.direccion                              AS customer_direccion,
  c.estado                                 AS customer_estado,
  p.nombre_producto                        AS product_nombre,
  p.descripcion                            AS product_descripcion,
  p.marca                                  AS product_marca,
  p.precio_unitario                        AS product_precio_catalogo,
  p.stock                                  AS product_stock,
  sh.nombre_sucursal                       AS shop_nombre,
  sh.ciudad                                AS shop_ciudad,
  sh.latitud                               AS shop_latitud,
  sh.longitud                              AS shop_longitud,
  CASE WHEN sh.id_sucursal IS NULL THEN 1 ELSE 0 END AS shop_missing,
  s.source_table,
  s.ingestion_ts
FROM sales s
LEFT JOIN customers c ON s.cod_cliente = c.id_cliente
LEFT JOIN products p ON s.cod_producto = p.id_producto
LEFT JOIN shops sh ON s.cod_sucursal = sh.id_sucursal;
```

## Criterios de aceptación del paso 2

1. Modelo lógico documentado y versionado.
2. Join strategy explícita y justificada.
3. Esquema de salida definido (columnas y semántica).
4. Reglas de calidad para construir `comercial` acordadas.
