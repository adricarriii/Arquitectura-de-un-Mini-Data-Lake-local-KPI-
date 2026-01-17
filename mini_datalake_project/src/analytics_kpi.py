from pathlib import Path

import dask.dataframe as dd
import matplotlib.pyplot as plt

from config import SERVING_DIR, FIGS_DIR


def cargar_serving() -> dd.DataFrame:
    path = SERVING_DIR / "daily_country_kpi.parquet"
    print(f"Cargando tabla de servicio desde {path}")
    ddf = dd.read_parquet(path)
    return ddf


def calcular_kpis(ddf: dd.DataFrame):
    # Aseguramos tipos
    ddf["fecha"] = dd.to_datetime(ddf["fecha"])

    # KPI 1: importe total de ventas por país y mes
    ddf["anio_mes"] = ddf["fecha"].dt.to_period("M").dt.to_timestamp()
    kpi_ventas_mes = (
        ddf.groupby(["pais", "anio_mes"])["importe_total"]
        .sum()
        .compute()
        .reset_index()
    )

    # KPI 2: porcentaje medio de eventos ok por país
    kpi_ok_pais = (
        ddf.groupby("pais")["eventos_ok_pct"]
        .mean()
        .compute()
        .reset_index()
    )

    # KPI 3: bytes totales por país
    if "bytes_total" in ddf.columns:
        kpi_bytes_pais = (
            ddf.groupby("pais")["bytes_total"]
            .sum()
            .compute()
            .reset_index()
        )
    else:
        kpi_bytes_pais = None

    # KPI 4: ventas per cápita (si hay población)
    if "population" in ddf.columns:
        ddf_pop = ddf[["pais", "importe_total", "population"]].dropna()
        kpi_percapita = (
            ddf_pop.groupby("pais")[["importe_total", "population"]]
            .mean()
            .compute()
            .reset_index()
        )
        kpi_percapita["ventas_per_capita"] = (
            kpi_percapita["importe_total"] / kpi_percapita["population"]
        )
    else:
        kpi_percapita = None

    return kpi_ventas_mes, kpi_ok_pais, kpi_bytes_pais, kpi_percapita


def grafico_evolucion_ventas(kpi_ventas_mes):
    """Gráfico de líneas: evolución ventas para dos países con mayores ventas totales."""
    FIGS_DIR.mkdir(parents=True, exist_ok=True)
    totales = (
        kpi_ventas_mes.groupby("pais")["importe_total"]
        .sum()
        .sort_values(ascending=False)
    )
    paises_top = list(totales.head(2).index)
    if len(paises_top) < 2:
        print("No hay suficientes países para el gráfico de evolución (se necesitan al menos 2).")
        return

    plt.figure()
    for pais in paises_top:
        df_pais = kpi_ventas_mes[kpi_ventas_mes["pais"] == pais].sort_values("anio_mes")
        plt.plot(df_pais["anio_mes"], df_pais["importe_total"], label=pais)

    plt.xlabel("Mes")
    plt.ylabel("Importe total de ventas")
    plt.title("Evolución mensual del importe de ventas (top 2 países)")
    plt.legend()
    out_path = FIGS_DIR / "evolucion_ventas_paises.png"
    plt.savefig(out_path, bbox_inches="tight")
    plt.close()
    print(f"Gráfico guardado en {out_path}")


def grafico_ventas_percapita(kpi_percapita):
    """Gráfico de barras: ventas per cápita por país."""
    if kpi_percapita is None or kpi_percapita.empty:
        print("No se puede calcular ventas per cápita: falta columna population.")
        return

    FIGS_DIR.mkdir(parents=True, exist_ok=True)
    df = kpi_percapita.sort_values("ventas_per_capita", ascending=False)

    plt.figure()
    plt.bar(df["pais"], df["ventas_per_capita"])
    plt.xlabel("País")
    plt.ylabel("Ventas per cápita")
    plt.title("Comparativa de ventas per cápita por país")
    plt.xticks(rotation=45, ha="right")
    out_path = FIGS_DIR / "ventas_percapita_paises.png"
    plt.savefig(out_path, bbox_inches="tight")
    plt.close()
    print(f"Gráfico guardado en {out_path}")


def main():
    ddf = cargar_serving()
    kpi_ventas_mes, kpi_ok_pais, kpi_bytes_pais, kpi_percapita = calcular_kpis(ddf)

    print("KPI: ventas por país y mes (primeras filas):")
    print(kpi_ventas_mes.head())

    print("\nKPI: porcentaje medio de eventos ok por país:")
    print(kpi_ok_pais.head())

    if kpi_bytes_pais is not None:
        print("\nKPI: bytes totales por país:")
        print(kpi_bytes_pais.head())

    if kpi_percapita is not None:
        print("\nKPI: ventas per cápita (primeras filas):")
        print(kpi_percapita.head())

    grafico_evolucion_ventas(kpi_ventas_mes)
    grafico_ventas_percapita(kpi_percapita)


if __name__ == "__main__":
    main()