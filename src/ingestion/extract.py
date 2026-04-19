from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from src.ingestion.db import get_engine, test_connection

TABLES = ["customers", "products", "sales", "shops"]


def normalize_data(df: pd.DataFrame, table_name: str) -> pd.DataFrame:
    normalized = df.copy()

    for column in normalized.select_dtypes(include=["object"]).columns:
        normalized[column] = normalized[column].map(
            lambda value: value.strip() if isinstance(value, str) else value
        )

    if table_name == "customers" and "estado" in normalized.columns:
        normalized["estado"] = normalized["estado"].map(
            lambda value: value.lower().strip() if isinstance(value, str) else value
        )

    if "fecha_venta" in normalized.columns:
        normalized["fecha_venta"] = pd.to_datetime(
            normalized["fecha_venta"], errors="coerce"
        )

    for timestamp_col in ["_loadtime"]:
        if timestamp_col in normalized.columns:
            normalized[timestamp_col] = pd.to_datetime(
                normalized[timestamp_col], errors="coerce"
            )

    return normalized


def profile_table(
    df: pd.DataFrame,
    table_name: str,
    customers: pd.DataFrame | None = None,
    products: pd.DataFrame | None = None,
    shops: pd.DataFrame | None = None,
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []

    records.append({"table": table_name, "metric": "rows", "value": int(len(df))})
    records.append(
        {"table": table_name, "metric": "columns", "value": int(len(df.columns))}
    )

    null_counts = df.isna().sum()
    for col, null_count in null_counts.items():
        records.append(
            {
                "table": table_name,
                "metric": f"nulls::{col}",
                "value": int(null_count),
            }
        )

    pk_map = {
        "customers": "id_cliente",
        "products": "id_producto",
        "shops": "id_sucursal",
    }
    if table_name in pk_map and pk_map[table_name] in df.columns:
        key_col = pk_map[table_name]
        duplicated = int(df.duplicated(subset=[key_col]).sum())
        records.append(
            {
                "table": table_name,
                "metric": f"duplicates::{key_col}",
                "value": duplicated,
            }
        )

    if table_name == "sales":
        if "fecha_venta" in df.columns:
            min_date = df["fecha_venta"].min()
            max_date = df["fecha_venta"].max()
            records.append(
                {
                    "table": table_name,
                    "metric": "fecha_venta_min",
                    "value": min_date.strftime("%Y-%m-%d")
                    if pd.notna(min_date)
                    else None,
                }
            )
            records.append(
                {
                    "table": table_name,
                    "metric": "fecha_venta_max",
                    "value": max_date.strftime("%Y-%m-%d")
                    if pd.notna(max_date)
                    else None,
                }
            )

        if customers is not None and "cod_cliente" in df.columns:
            invalid_customer = int(
                (~df["cod_cliente"].isin(customers["id_cliente"])).sum()
            )
            records.append(
                {
                    "table": table_name,
                    "metric": "fk_missing::cod_cliente",
                    "value": invalid_customer,
                }
            )

        if products is not None and "cod_producto" in df.columns:
            invalid_product = int((~df["cod_producto"].isin(products["id_producto"])).sum())
            records.append(
                {
                    "table": table_name,
                    "metric": "fk_missing::cod_producto",
                    "value": invalid_product,
                }
            )

        if shops is not None and "cod_sucursal" in df.columns:
            invalid_shop = int((~df["cod_sucursal"].isin(shops["id_sucursal"])).sum())
            records.append(
                {
                    "table": table_name,
                    "metric": "fk_missing::cod_sucursal",
                    "value": invalid_shop,
                }
            )

    return records


def main() -> None:
    raw_dir = Path("data/raw")
    raw_dir.mkdir(parents=True, exist_ok=True)

    engine = get_engine()
    test_connection(engine)
    print("Connection OK")

    extracted: dict[str, pd.DataFrame] = {}
    all_profile_records: list[dict[str, Any]] = []

    ingestion_ts = datetime.now(timezone.utc)

    for table_name in TABLES:
        query = f"SELECT * FROM `{table_name}`"
        df = pd.read_sql_query(query, con=engine)
        df = normalize_data(df, table_name)
        df["source_table"] = table_name
        df["ingestion_ts"] = ingestion_ts

        output_path = raw_dir / f"{table_name}.parquet"
        df.to_parquet(output_path, index=False)
        extracted[table_name] = df

        print(f"Extracted {table_name}: {len(df)} rows -> {output_path}")

    for table_name in TABLES:
        records = profile_table(
            extracted[table_name],
            table_name,
            customers=extracted.get("customers"),
            products=extracted.get("products"),
            shops=extracted.get("shops"),
        )
        all_profile_records.extend(records)

    profiling_df = pd.DataFrame(all_profile_records)
    profiling_path = raw_dir / "profiling_summary.csv"
    profiling_df.to_csv(profiling_path, index=False)
    print(f"Wrote profiling summary: {profiling_path}")


if __name__ == "__main__":
    main()
