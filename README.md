# ia-challenge

Proyecto final de Data Engineering para construir un dataset analítico `comercial` a partir de una base MySQL, almacenarlo en Parquet y publicar un dashboard HTML interactivo.

## Objetivo del proyecto

Implementar un flujo reproducible que:

1. Se conecte a la base de datos `fake` en MySQL.
2. Ingiera tablas fuente de negocio.
3. Construya una vista analítica unificada llamada `comercial`.
4. Genere un dashboard `index.html` con KPIs y gráficos interactivos.

## Tablas de origen usadas

Las tablas ingeridas desde MySQL son:

- `customers`
- `products`
- `sales`
- `shops`

## Estructura principal

- `src/ingestion/db.py`: conexión a base de datos.
- `src/ingestion/extract.py`: extracción de tablas fuente a Parquet en `data/raw`.
- `src/transform/build_comercial.py`: construcción del dataset analítico `comercial`.
- `src/dashboard/build_dashboard.py`: generación del dashboard HTML desde `comercial.parquet`.
- `data/raw/`: salidas de ingesta y profiling.
- `data/analytics/comercial.parquet`: dataset analítico final.
- `output/index.html`: dashboard interactivo final.
- `catalog/comercial/`: catálogo y modelo lógico del dataset.

## Cómo se construyó `comercial`

El dataset `comercial` tiene granularidad de **línea de venta** (1 fila por registro de `sales`) y se construye con:

1. Normalización de columnas de texto y fechas.
2. Renombre de columnas para nombres analíticos claros.
3. Joins `left` desde `sales` hacia dimensiones:
   - `customers` por `cliente_id`
   - `products` por `producto_id`
   - `shops` por `sucursal_id`
4. Cálculo de métricas:
   - `total_linea = cantidad * precio_unitario_venta`
   - `shop_missing` para trazabilidad de sucursal faltante
5. Escritura final en `data/analytics/comercial.parquet`.

## Dashboard (`index.html`)

Archivo: `output/index.html`

El dashboard se genera desde `data/analytics/comercial.parquet` y contiene:

- KPI de total vendido
- KPI de número de ventas
- KPI de ticket promedio
- KPI de clientes únicos
- Tendencia diaria de ventas (últimos 30 días)
- Participación de ventas por tienda (pastel)
- Ventas por producto (barras)
- Filtros multiselección por campos de texto:
  - tienda
  - ciudad
  - producto
  - marca
  - estado del cliente

## Requisitos

- Python 3.10+ (recomendado)
- Dependencias en `requirements.txt`

Instalación:

```bash
pip install -r requirements.txt
```

## Configuración de variables de entorno

Crear `.env` (puedes copiar `.env.example`):

```env
DB_HOST=www.bigdataybi.com
DB_PORT=3306
DB_NAME=fake
DB_USER=curso
DB_PASSWORD=tu_password
```

## Ejecución del flujo completo (end-to-end)

1. Ingesta:

```bash
python -m src.ingestion.extract
```

2. Transformación:

```bash
python -m src.transform.build_comercial
```

3. Dashboard:

```bash
python src/dashboard/build_dashboard.py
```

## Salidas esperadas

Después de ejecutar el flujo:

- `data/raw/customers.parquet`
- `data/raw/products.parquet`
- `data/raw/sales.parquet`
- `data/raw/shops.parquet`
- `data/raw/profiling_summary.csv`
- `data/analytics/comercial.parquet`
- `output/index.html`

## Estado de validación actual

Última validación end-to-end realizada:

- `comercial` con `100` filas y `27` columnas
- `total_vendido`: `3028.54`
- `shop_missing`: `20`
- rango `fecha_venta`: `2025-05-27` a `2025-06-25`
