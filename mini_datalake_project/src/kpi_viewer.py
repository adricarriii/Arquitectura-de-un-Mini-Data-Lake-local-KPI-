from flask import Flask, render_template_string
import pandas as pd

from config import SERVING_DIR, FIGS_DIR


TEMPLATE = """
<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <title>Mini Data Lake - Visor KPI</title>
  <style>
    body { font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
           margin: 2rem; background: #f9fafb; }
    h1 { margin-bottom: 0.2rem; }
    .cards { display: flex; flex-wrap: wrap; gap: 1rem; margin: 1rem 0; }
    .card { background: white; border-radius: 0.75rem; padding: 1rem 1.5rem;
            box-shadow: 0 4px 12px rgba(0,0,0,0.06); min-width: 180px; }
    .card-title { font-size: 0.8rem; text-transform: uppercase; color: #6b7280; }
    .card-value { font-size: 1.3rem; font-weight: 700; }
    table { border-collapse: collapse; width: 100%; margin-top: 1rem; background: white;
            border-radius: 0.75rem; overflow: hidden; box-shadow: 0 4px 12px rgba(0,0,0,0.04); }
    th, td { padding: 0.4rem 0.6rem; border-bottom: 1px solid #e5e7eb; text-align: right; }
    th { background: #f3f4f6; text-align: right; font-size: 0.8rem; text-transform: uppercase; }
    th:first-child, td:first-child { text-align: left; }
    tr:last-child td { border-bottom: none; }
    .charts { margin-top: 2rem; display: flex; flex-wrap: wrap; gap: 2rem; }
    .chart { flex: 1 1 300px; }
    img { max-width: 100%; height: auto; border-radius: 0.5rem; border: 1px solid #e5e7eb; }
    small { color: #6b7280; }
  </style>
</head>
<body>
  <h1>Visor KPI – Mini Data Lake local</h1>
  <small>Fuente: data/serving/daily_country_kpi.parquet</small>

  <div class="cards">
    <div class="card">
      <div class="card-title">Países</div>
      <div class="card-value">{{ resumen.num_paises }}</div>
    </div>
    <div class="card">
      <div class="card-title">Rango de fechas</div>
      <div class="card-value">{{ resumen.fecha_min }} – {{ resumen.fecha_max }}</div>
    </div>
    <div class="card">
      <div class="card-title">Ventas totales</div>
      <div class="card-value">{{ '{:,.0f}'.format(resumen.ventas_totales) }} €</div>
    </div>
    <div class="card">
      <div class="card-title">Eventos totales</div>
      <div class="card-value">{{ '{:,.0f}'.format(resumen.eventos_totales) }}</div>
    </div>
  </div>

  <h2>KPIs por país</h2>
  <table>
    <thead>
      <tr>
        <th>País</th>
        <th>Ventas totales</th>
        <th>Eventos totales</th>
        <th>% éxito eventos</th>
        <th>Ventas per cápita</th>
      </tr>
    </thead>
    <tbody>
      {% for row in tabla %}
      <tr>
        <td>{{ row.pais }}</td>
        <td>{{ '{:,.0f}'.format(row.ventas_totales) }}</td>
        <td>{{ '{:,.0f}'.format(row.eventos_totales) }}</td>
        <td>{{ '{:.1%}'.format(row.ok_pct) }}</td>
        <td>
          {% if row.ventas_per_capita is not none %}
            {{ '{:.4f}'.format(row.ventas_per_capita) }}
          {% else %}
            –
          {% endif %}
        </td>
      </tr>
      {% endfor %}
    </tbody>
  </table>

  <div class="charts">
    <div class="chart">
      <h3>Evolución mensual del importe de ventas (top 2 países)</h3>
      <img src="/static/evolucion_ventas_paises.png" alt="Evolución ventas" />
    </div>
    <div class="chart">
      <h3>Ventas per cápita por país</h3>
      <img src="/static/ventas_percapita_paises.png" alt="Ventas per cápita" />
    </div>
  </div>

</body>
</html>
"""


def cargar_tabla_servicio():
    path = SERVING_DIR / "daily_country_kpi.parquet"
    df = pd.read_parquet(path)
    return df


def construir_resumen(df: pd.DataFrame):
    df = df.copy()
    df["fecha"] = pd.to_datetime(df["fecha"])

    resumen = {
        "num_paises": df["pais"].nunique(),
        "fecha_min": df["fecha"].min().date().isoformat(),
        "fecha_max": df["fecha"].max().date().isoformat(),
        "ventas_totales": float(df["importe_total"].sum()),
        "eventos_totales": float(df["eventos_total"].sum() if "eventos_total" in df.columns else len(df)),
    }
    return resumen


def construir_tabla_kpi(df: pd.DataFrame):
    df = df.copy()
    df["fecha"] = pd.to_datetime(df["fecha"])

    # Agregamos por país
    agg = df.groupby("pais").agg(
        ventas_totales=("importe_total", "sum"),
        eventos_totales=("eventos_total", "sum"),
        ok_pct=("eventos_ok_pct", "mean"),
        population=("population", "mean"),
    ).reset_index()

    if "population" in agg.columns:
        agg["ventas_per_capita"] = agg["ventas_totales"] / agg["population"]
    else:
        agg["ventas_per_capita"] = None

    # Orden por ventas totales descendente
    agg = agg.sort_values("ventas_totales", ascending=False)

    # Convertimos a lista de diccionarios sencilla para Jinja
    registros = []
    for _, row in agg.iterrows():
        registros.append({
            "pais": row["pais"],
            "ventas_totales": float(row["ventas_totales"]),
            "eventos_totales": float(row["eventos_totales"]),
            "ok_pct": float(row["ok_pct"]),
            "ventas_per_capita": float(row["ventas_per_capita"]) if row["ventas_per_capita"] == row["ventas_per_capita"] else None,
        })
    return registros


def create_app():
    app = Flask(__name__, static_folder=str(FIGS_DIR))

    @app.route("/")
    def index():
        df = cargar_tabla_servicio()
        resumen = construir_resumen(df)
        tabla = construir_tabla_kpi(df)
        return render_template_string(TEMPLATE, resumen=resumen, tabla=tabla)

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)