from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


INPUT_PATH = Path("data/analytics/comercial.parquet")
OUTPUT_PATH = Path("output/index.html")

FILTER_FIELDS = [
    "shop_nombre",
    "shop_ciudad",
    "product_nombre",
    "product_marca",
    "customer_estado",
]


def _read_comercial(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Missing required input dataset: {path.as_posix()}")

    df = pd.read_parquet(path)
    df["fecha_venta"] = pd.to_datetime(df["fecha_venta"], errors="coerce")
    df = df.dropna(subset=["fecha_venta"]).copy()
    df["total_linea"] = pd.to_numeric(df["total_linea"], errors="coerce").fillna(0.0)

    for field in FILTER_FIELDS:
        if field not in df.columns:
            df[field] = "Sin dato"
        df[field] = (
            df[field]
            .fillna("Sin dato")
            .astype(str)
            .str.strip()
            .replace("", "Sin dato")
        )

    if "cliente_id" not in df.columns:
        df["cliente_id"] = "Sin dato"

    return df


def _build_records(df: pd.DataFrame) -> list[dict[str, object]]:
    records: list[dict[str, object]] = []
    for row in df.itertuples(index=False):
        records.append(
            {
                "fecha_venta": getattr(row, "fecha_venta").strftime("%Y-%m-%d"),
                "total_linea": float(getattr(row, "total_linea")),
                "cliente_id": str(getattr(row, "cliente_id")),
                "shop_nombre": str(getattr(row, "shop_nombre")),
                "shop_ciudad": str(getattr(row, "shop_ciudad")),
                "product_nombre": str(getattr(row, "product_nombre")),
                "product_marca": str(getattr(row, "product_marca")),
                "customer_estado": str(getattr(row, "customer_estado")),
            }
        )
    return records


def _build_filter_labels() -> dict[str, str]:
    return {
        "shop_nombre": "Tienda",
        "shop_ciudad": "Ciudad",
        "product_nombre": "Producto",
        "product_marca": "Marca",
        "customer_estado": "Estado Cliente",
    }


def build_dashboard_html(records: list[dict[str, object]]) -> str:
    data_json = json.dumps(records, ensure_ascii=False)
    labels_json = json.dumps(_build_filter_labels(), ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang=\"es\">
<head>
  <meta charset=\"UTF-8\" />
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\" />
  <title>Dashboard Comercial Interactivo</title>
  <link rel=\"preconnect\" href=\"https://fonts.googleapis.com\" />
  <link rel=\"preconnect\" href=\"https://fonts.gstatic.com\" crossorigin />
  <link href=\"https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap\" rel=\"stylesheet\" />
  <link rel=\"stylesheet\" href=\"https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css\" />
  <link rel=\"stylesheet\" href=\"https://cdn.jsdelivr.net/npm/bootstrap-select@1.14.0-beta3/dist/css/bootstrap-select.min.css\" />
  <style>
    :root {{
      --bg: #f3f7ff;
      --surface: #ffffff;
      --line: #d6e2f8;
      --text: #0f172a;
      --muted: #4b5563;
      --primary: #1d4ed8;
      --secondary: #0ea5e9;
      --radius: 16px;
    }}

    * {{ box-sizing: border-box; }}

    body {{
      margin: 0;
      min-height: 100vh;
      font-family: \"Plus Jakarta Sans\", \"Segoe UI\", sans-serif;
      color: var(--text);
      background:
        radial-gradient(circle at 10% 15%, rgba(29, 78, 216, 0.1), transparent 30%),
        radial-gradient(circle at 90% 10%, rgba(20, 184, 166, 0.1), transparent 35%),
        var(--bg);
      display: flex;
      flex-direction: column;
    }}

    .container {{ width: min(1440px, 96vw); margin: 0 auto; }}

    header {{
      padding: 18px 0 12px;
      border-bottom: 1px solid var(--line);
      background: rgba(255, 255, 255, 0.78);
      backdrop-filter: blur(6px);
    }}

    .title {{ margin: 0; font-size: 1.95rem; letter-spacing: 0.2px; }}

    .description {{
      margin: 6px 0 0;
      color: var(--muted);
      max-width: 940px;
      line-height: 1.4;
      font-size: 0.97rem;
    }}

    main {{
      flex: 1;
      padding: 16px 0;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }}

    .panel {{
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: var(--radius);
      padding: 14px;
      box-shadow: 0 12px 24px rgba(15, 23, 42, 0.06);
    }}

    .panel h2 {{
      margin: 0 0 10px;
      font-size: 1rem;
      color: #1e3a8a;
      font-weight: 650;
    }}

    .filters-row {{
      display: grid;
      grid-template-columns: repeat(5, minmax(180px, 1fr));
      gap: 10px;
    }}

    .filter-group label {{
      font-size: 0.8rem;
      color: var(--muted);
      margin-bottom: 4px;
      display: inline-block;
      font-weight: 600;
    }}

    .bootstrap-select {{ width: 100% !important; }}

    .bootstrap-select .dropdown-toggle {{
      border: 1px solid #cfdcf3;
      background: #fbfdff;
      min-height: 38px;
      border-radius: 10px;
      font-size: 0.84rem;
      color: #1e293b;
    }}

    .dropdown-menu {{
      border: 1px solid #d5e2f9;
      border-radius: 12px;
      box-shadow: 0 12px 24px rgba(15, 23, 42, 0.12);
    }}

    .bs-actionsbox .btn-group .btn {{ font-size: 0.78rem; }}

    .kpi-row {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 10px;
    }}

    .kpi-card {{
      border: 1px solid rgba(29, 78, 216, 0.22);
      border-radius: 12px;
      padding: 12px;
      background: linear-gradient(145deg, rgba(14,165,233,0.06), rgba(29,78,216,0.03));
    }}

    .kpi-label {{ color: var(--muted); font-size: 0.82rem; margin: 0 0 4px; }}

    .kpi-value {{
      margin: 0;
      font-size: 1.35rem;
      font-weight: 700;
      color: #0b3aa7;
    }}

    .full-chart {{ min-height: 370px; }}

    .bottom-row {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 14px;
    }}

    .plot {{ width: 100%; height: 320px; }}

    footer {{
      border-top: 1px solid var(--line);
      background: rgba(255, 255, 255, 0.72);
      padding: 10px 0;
      color: var(--muted);
      font-size: 0.88rem;
      text-align: center;
    }}

    @media (max-width: 1260px) {{
      .filters-row {{ grid-template-columns: repeat(3, minmax(180px, 1fr)); }}
    }}

    @media (max-width: 820px) {{
      .container {{ width: min(1440px, 94vw); }}
      .filters-row {{ grid-template-columns: 1fr 1fr; }}
      .kpi-row {{ grid-template-columns: 1fr 1fr; }}
      .bottom-row {{ grid-template-columns: 1fr; }}
    }}

    @media (max-width: 560px) {{
      .filters-row {{ grid-template-columns: 1fr; }}
      .kpi-row {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <header>
    <div class=\"container\">
      <h1 class=\"title\">Dashboard Comercial Interactivo</h1>
      <p class=\"description\">
        Vista analítica de ventas del dataset <code>comercial</code>. Permite filtrar por variables de texto
        (tienda, ciudad, producto, marca y estado de cliente) y actualiza en tiempo real KPIs, tendencia diaria,
        participación por tienda y ventas por producto.
      </p>
    </div>
  </header>

  <main class=\"container\">
    <section class=\"panel\">
      <h2>Filtros</h2>
      <div id=\"filtersContainer\" class=\"filters-row\"></div>
    </section>

    <section class=\"panel\">
      <h2>KPIs</h2>
      <div class=\"kpi-row\">
        <div class=\"kpi-card\"><p class=\"kpi-label\">Total Vendido</p><p id=\"kpiTotal\" class=\"kpi-value\">$0</p></div>
        <div class=\"kpi-card\"><p class=\"kpi-label\">Ventas</p><p id=\"kpiVentas\" class=\"kpi-value\">0</p></div>
        <div class=\"kpi-card\"><p class=\"kpi-label\">Ticket Promedio</p><p id=\"kpiTicket\" class=\"kpi-value\">$0</p></div>
        <div class=\"kpi-card\"><p class=\"kpi-label\">Clientes Únicos</p><p id=\"kpiClientes\" class=\"kpi-value\">0</p></div>
      </div>
    </section>

    <section class=\"panel full-chart\">
      <h2>Tendencia 30 Días</h2>
      <div id=\"trendChart\" class=\"plot\"></div>
    </section>

    <div class=\"bottom-row\">
      <section class=\"panel\">
        <h2>Participación por Tienda</h2>
        <div id=\"pieChart\" class=\"plot\"></div>
      </section>
      <section class=\"panel\">
        <h2>Ventas por Producto</h2>
        <div id=\"barChart\" class=\"plot\"></div>
      </section>
    </div>
  </main>

  <footer>
    <div class=\"container\">ia-challenge | Generado desde parquet con Python + HTML/JS</div>
  </footer>

  <script src=\"https://cdn.jsdelivr.net/npm/jquery@3.7.1/dist/jquery.min.js\"></script>
  <script src=\"https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js\"></script>
  <script src=\"https://cdn.jsdelivr.net/npm/bootstrap-select@1.14.0-beta3/dist/js/bootstrap-select.min.js\"></script>
  <script src=\"https://cdn.jsdelivr.net/npm/echarts@5.5.1/dist/echarts.min.js\"></script>
  <script>
    const rawData = {data_json};
    const filterLabels = {labels_json};
    const filterKeys = Object.keys(filterLabels);
    const allValues = {{}};

    const moneyFmt = new Intl.NumberFormat("es-CO", {{
      style: "currency",
      currency: "USD",
      maximumFractionDigits: 2,
    }});
    const numFmt = new Intl.NumberFormat("es-CO");

    function uniqueValues(data, key) {{
      return [...new Set(data.map((r) => r[key]))].sort((a, b) => a.localeCompare(b, "es"));
    }}

    function buildFilters() {{
      const container = document.getElementById("filtersContainer");
      container.innerHTML = "";

      filterKeys.forEach((key) => {{
        allValues[key] = uniqueValues(rawData, key);

        const group = document.createElement("div");
        group.className = "filter-group";

        const label = document.createElement("label");
        label.textContent = filterLabels[key];
        group.appendChild(label);

        const select = document.createElement("select");
        select.className = "selectpicker";
        select.multiple = true;
        select.id = `select-${{key}}`;
        select.setAttribute("data-live-search", "true");
        select.setAttribute("data-actions-box", "true");
        select.setAttribute("data-selected-text-format", "count > 2");
        select.setAttribute("data-size", "7");
        select.setAttribute("title", "Selecciona opciones");
        select.setAttribute("data-width", "100%");

        allValues[key].forEach((value) => {{
          const option = document.createElement("option");
          option.value = value;
          option.textContent = value;
          option.selected = true;
          select.appendChild(option);
        }});

        group.appendChild(select);
        container.appendChild(group);
      }});

      $(".selectpicker").selectpicker();
      $(".selectpicker").on("changed.bs.select", refresh);
    }}

    function filteredData() {{
      return rawData.filter((row) =>
        filterKeys.every((key) => {{
          const selectedValues = $(`#select-${{key}}`).val() || [];
          if (selectedValues.length === 0) return false;
          return selectedValues.includes(row[key]);
        }})
      );
    }}

    function updateKpis(data) {{
      const ventas = data.length;
      const total = data.reduce((acc, row) => acc + Number(row.total_linea || 0), 0);
      const ticket = ventas > 0 ? total / ventas : 0;
      const clientes = new Set(data.map((r) => r.cliente_id)).size;

      document.getElementById("kpiTotal").textContent = moneyFmt.format(total);
      document.getElementById("kpiVentas").textContent = numFmt.format(ventas);
      document.getElementById("kpiTicket").textContent = moneyFmt.format(ticket);
      document.getElementById("kpiClientes").textContent = numFmt.format(clientes);
    }}

    function aggregateBy(data, key) {{
      const map = new Map();
      data.forEach((row) => {{
        const name = row[key];
        map.set(name, (map.get(name) || 0) + Number(row.total_linea || 0));
      }});
      return [...map.entries()]
        .map(([name, value]) => ({{ name, value }}))
        .sort((a, b) => b.value - a.value);
    }}

    function buildTrend30(data) {{
      if (data.length === 0) return {{ fechas: [], ventas: [] }};

      const sortedDates = [...data].map((r) => r.fecha_venta).sort((a, b) => a.localeCompare(b));
      const maxDate = new Date(sortedDates.at(-1));
      const start = new Date(maxDate);
      start.setDate(start.getDate() - 29);

      const buckets = new Map();
      const keys = [];
      for (let i = 0; i < 30; i++) {{
        const d = new Date(start);
        d.setDate(start.getDate() + i);
        const key = d.toISOString().slice(0, 10);
        buckets.set(key, 0);
        keys.push(key);
      }}

      data.forEach((row) => {{
        if (row.fecha_venta >= keys[0] && row.fecha_venta <= keys.at(-1)) {{
          buckets.set(row.fecha_venta, (buckets.get(row.fecha_venta) || 0) + Number(row.total_linea || 0));
        }}
      }});

      const series = [...buckets.entries()];
      return {{
        fechas: series.map((d) => d[0]),
        ventas: series.map((d) => d[1]),
      }};
    }}

    const trendChart = echarts.init(document.getElementById("trendChart"));
    const pieChart = echarts.init(document.getElementById("pieChart"));
    const barChart = echarts.init(document.getElementById("barChart"));

    function renderCharts(data) {{
      const trend = buildTrend30(data);
      const byShop = aggregateBy(data, "shop_nombre");
      const byProduct = aggregateBy(data, "product_nombre");

      trendChart.setOption(
        {{
          animationDuration: 450,
          grid: {{ top: 30, left: 52, right: 20, bottom: 45 }},
          tooltip: {{ trigger: "axis" }},
          xAxis: {{
            type: "category",
            data: trend.fechas,
            axisLabel: {{ color: "#475569", fontSize: 11 }},
          }},
          yAxis: {{
            type: "value",
            axisLabel: {{ color: "#475569" }},
            splitLine: {{ lineStyle: {{ color: "#e2e8f0" }} }},
          }},
          series: [
            {{
              data: trend.ventas,
              type: "line",
              smooth: true,
              symbol: "circle",
              symbolSize: 7,
              lineStyle: {{ color: "#0ea5e9", width: 3 }},
              itemStyle: {{ color: "#0ea5e9" }},
              areaStyle: {{
                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                  {{ offset: 0, color: "rgba(14,165,233,0.26)" }},
                  {{ offset: 1, color: "rgba(14,165,233,0.02)" }},
                ]),
              }},
            }},
          ],
        }},
        true
      );

      pieChart.setOption(
        {{
          animationDuration: 450,
          tooltip: {{ trigger: "item", formatter: "{{b}}<br/>Ventas: {{c}}" }},
          legend: {{
            type: "scroll",
            orient: "vertical",
            right: 0,
            top: 20,
            bottom: 20,
            textStyle: {{ fontSize: 11, color: "#334155" }},
          }},
          series: [
            {{
              type: "pie",
              radius: ["35%", "68%"],
              center: ["36%", "54%"],
              itemStyle: {{ borderColor: "#fff", borderWidth: 2 }},
              data: byShop.map((d) => ({{ name: d.name, value: Number(d.value.toFixed(2)) }})),
              color: ["#0EA5E9", "#14B8A6", "#1D4ED8", "#38BDF8", "#0F766E", "#2563EB"],
              label: {{ show: false }},
            }},
          ],
        }},
        true
      );

      barChart.setOption(
        {{
          animationDuration: 450,
          grid: {{ top: 20, left: 52, right: 20, bottom: 86 }},
          tooltip: {{ trigger: "axis" }},
          xAxis: {{
            type: "category",
            data: byProduct.map((d) => d.name),
            axisLabel: {{ interval: 0, rotate: 22, color: "#475569", fontSize: 11 }},
          }},
          yAxis: {{
            type: "value",
            axisLabel: {{ color: "#475569" }},
            splitLine: {{ lineStyle: {{ color: "#e2e8f0" }} }},
          }},
          series: [
            {{
              type: "bar",
              data: byProduct.map((d) => Number(d.value.toFixed(2))),
              itemStyle: {{
                borderRadius: [8, 8, 0, 0],
                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                  {{ offset: 0, color: "#2563eb" }},
                  {{ offset: 1, color: "#0ea5e9" }},
                ]),
              }},
              barMaxWidth: 42,
            }},
          ],
        }},
        true
      );
    }}

    function refresh() {{
      const data = filteredData();
      updateKpis(data);
      renderCharts(data);
    }}

    buildFilters();
    refresh();

    window.addEventListener("resize", () => {{
      trendChart.resize();
      pieChart.resize();
      barChart.resize();
    }});
  </script>
</body>
</html>
"""


def main() -> None:
    df = _read_comercial(INPUT_PATH)
    records = _build_records(df)
    html = build_dashboard_html(records)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(html, encoding="utf-8")

    print(f"Dashboard generated: {OUTPUT_PATH.as_posix()}")
    print(f"Rows embedded: {len(records)}")


if __name__ == "__main__":
    main()
