from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


RAW_DIR = Path("data/raw")
ANALYTICS_DIR = Path("data/analytics")
OUTPUT_PATH = ANALYTICS_DIR / "comercial.parquet"


def _read_required_parquet(path: Path, table_name: str) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(
            f"Missing required input file for {table_name}: {path.as_posix()}"
        )
    return pd.read_parquet(path)


def _trim_text_columns(df: pd.DataFrame) -> pd.DataFrame:
    cleaned = df.copy()
    text_columns = cleaned.select_dtypes(include=["object", "string"]).columns
    for column in text_columns:
        cleaned[column] = cleaned[column].map(
            lambda value: value.strip() if isinstance(value, str) else value
        )
    return cleaned


def _normalize_inputs(
    customers: pd.DataFrame,
    products: pd.DataFrame,
    sales: pd.DataFrame,
    shops: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    customers = _trim_text_columns(customers)
    products = _trim_text_columns(products)
    sales = _trim_text_columns(sales)
    shops = _trim_text_columns(shops)

    if "estado" in customers.columns:
        customers["estado"] = customers["estado"].map(
            lambda value: value.lower() if isinstance(value, str) else value
        )

    if "fecha_venta" in sales.columns:
        sales["fecha_venta"] = pd.to_datetime(sales["fecha_venta"], errors="coerce")

    return customers, products, sales, shops


def build_comercial(
    customers: pd.DataFrame,
    products: pd.DataFrame,
    sales: pd.DataFrame,
    shops: pd.DataFrame,
) -> pd.DataFrame:
    customers_dim = customers.rename(
        columns={
            "id_cliente": "cliente_id",
            "identificacion": "customer_identificacion",
            "nombre": "customer_nombre",
            "email": "customer_email",
            "telefono": "customer_telefono",
            "direccion": "customer_direccion",
            "estado": "customer_estado",
        }
    )[
        [
            "cliente_id",
            "customer_identificacion",
            "customer_nombre",
            "customer_email",
            "customer_telefono",
            "customer_direccion",
            "customer_estado",
        ]
    ]

    products_dim = products.rename(
        columns={
            "id_producto": "producto_id",
            "nombre_producto": "product_nombre",
            "descripcion": "product_descripcion",
            "marca": "product_marca",
            "precio_unitario": "product_precio_catalogo",
            "stock": "product_stock",
        }
    )[
        [
            "producto_id",
            "product_nombre",
            "product_descripcion",
            "product_marca",
            "product_precio_catalogo",
            "product_stock",
        ]
    ]

    shops_dim = shops.rename(
        columns={
            "id_sucursal": "sucursal_id",
            "nombre_sucursal": "shop_nombre",
            "ciudad": "shop_ciudad",
            "latitud": "shop_latitud",
            "longitud": "shop_longitud",
        }
    )[
        ["sucursal_id", "shop_nombre", "shop_ciudad", "shop_latitud", "shop_longitud"]
    ]

    comercial = sales.rename(
        columns={
            "cod_factura": "factura_id",
            "cod_cliente": "cliente_id",
            "cod_producto": "producto_id",
            "cod_sucursal": "sucursal_id",
            "precio_unitario": "precio_unitario_venta",
        }
    )

    comercial = comercial.merge(customers_dim, on="cliente_id", how="left")
    comercial = comercial.merge(products_dim, on="producto_id", how="left")
    comercial = comercial.merge(shops_dim, on="sucursal_id", how="left")

    comercial["total_linea"] = (
        comercial["cantidad"].astype(float) * comercial["precio_unitario_venta"].astype(float)
    )
    comercial["shop_missing"] = comercial["shop_nombre"].isna()
    comercial["build_ts_utc"] = datetime.now(timezone.utc)

    ordered_columns = [
        "factura_id",
        "fecha_venta",
        "cliente_id",
        "producto_id",
        "sucursal_id",
        "cantidad",
        "precio_unitario_venta",
        "total_linea",
        "customer_identificacion",
        "customer_nombre",
        "customer_email",
        "customer_telefono",
        "customer_direccion",
        "customer_estado",
        "product_nombre",
        "product_descripcion",
        "product_marca",
        "product_precio_catalogo",
        "product_stock",
        "shop_nombre",
        "shop_ciudad",
        "shop_latitud",
        "shop_longitud",
        "shop_missing",
        "source_table",
        "ingestion_ts",
        "build_ts_utc",
    ]
    return comercial[ordered_columns]


def _validate_output(comercial: pd.DataFrame, sales_rows: int) -> None:
    if len(comercial) != sales_rows:
        raise ValueError(
            f"Row count mismatch. Expected {sales_rows} rows from sales, got {len(comercial)}"
        )


def main() -> None:
    customers = _read_required_parquet(RAW_DIR / "customers.parquet", "customers")
    products = _read_required_parquet(RAW_DIR / "products.parquet", "products")
    sales = _read_required_parquet(RAW_DIR / "sales.parquet", "sales")
    shops = _read_required_parquet(RAW_DIR / "shops.parquet", "shops")

    customers, products, sales, shops = _normalize_inputs(
        customers=customers,
        products=products,
        sales=sales,
        shops=shops,
    )

    comercial = build_comercial(
        customers=customers,
        products=products,
        sales=sales,
        shops=shops,
    )
    _validate_output(comercial, sales_rows=len(sales))

    ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)
    comercial.to_parquet(OUTPUT_PATH, index=False)

    print(f"Built comercial dataset: {len(comercial)} rows -> {OUTPUT_PATH.as_posix()}")
    print(f"Total vendido: {comercial['total_linea'].sum():.2f}")
    print(f"Ventas con sucursal faltante: {int(comercial['shop_missing'].sum())}")


if __name__ == "__main__":
    main()
