from pathlib import Path
import pandas as pd

from config import RAW_DIR, PROCESSED_DIR, SERVING_DIR


def _ensure_dirs() -> None:
   
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    SERVING_DIR.mkdir(parents=True, exist_ok=True)


def cargar_ventas(path: Path) -> pd.DataFrame:
    
    df = pd.read_csv(path)

    # Normalizamos nombres de columnas para evitar inconsistencias
    df.columns = [c.strip().lower() for c in df.columns]

    # Conversión robusta de fechas: valores inválidos pasan a NaT
    df["fecha"] = pd.to_datetime(df["fecha"], errors="coerce")

    # Conversión segura de importes a numérico
    df["importe"] = pd.to_numeric(df["importe"], errors="coerce")

    # Conversión de unidades si existe; si no, asumimos 1 unidad por venta
    if "unidades" in df.columns:
        df["unidades"] = pd.to_numeric(df["unidades"], errors="coerce")
    else:
        df["unidades"] = 1

    # Normalización del código de país
    df["pais"] = df["pais"].astype(str).str.upper().str.strip()

    # Eliminación de duplicados usando clave lógica
    if "id" in df.columns:
        df = df.drop_duplicates(subset=["id"])

    # Eliminación de registros incompletos o inválidos
    df = df.dropna(subset=["fecha", "pais", "importe"])
    df = df[df["importe"] >= 0]

    return df


def cargar_eventos(path: Path) -> pd.DataFrame:
   
    df = pd.read_json(path, lines=True)

    # Normalización de columnas
    df.columns = [c.strip().lower() for c in df.columns]

    # Conversión robusta de timestamps
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")

    # Conversión segura de bytes; valores faltantes se asumen como 0
    if "bytes" in df.columns:
        df["bytes"] = pd.to_numeric(df["bytes"], errors="coerce").fillna(0)

    # Normalización del código de país
    df["pais"] = df["pais"].astype(str).str.upper().str.strip()

    # Conversión del campo ok a booleano; si no existe, se asume éxito
    if "ok" in df.columns:
        df["ok"] = df["ok"].astype(bool)
    else:
        df["ok"] = True

    # Eliminación de duplicados por identificador de evento
    if "event_id" in df.columns:
        df = df.drop_duplicates(subset=["event_id"])

    # Eliminación de registros inválidos
    df = df.dropna(subset=["timestamp", "pais"])
    if "bytes" in df.columns:
        df = df[df["bytes"] >= 0]

    return df


def cargar_paises(path: Path) -> pd.DataFrame:
    
    df = pd.read_csv(path)
    df.columns = [c.strip().lower() for c in df.columns]

    # Normalización del código de país (ISO2 u otra variante)
    if "country_iso2" in df.columns:
        df["pais"] = df["country_iso2"].astype(str).str.upper().str.strip()
    elif "country_code" in df.columns:
        df["pais"] = df["country_code"].astype(str).str.upper().str.strip()
    else:
        raise ValueError("No se encuentra columna de código de país en paises_open_data.csv")

    # Conversión segura de variables numéricas externas
    if "population" in df.columns:
        df["population"] = pd.to_numeric(df["population"], errors="coerce")
    if "gdp" in df.columns:
        df["gdp"] = pd.to_numeric(df["gdp"], errors="coerce")

    return df


def guardar_ventas_procesadas(df: pd.DataFrame) -> None:
    
    out_path = PROCESSED_DIR / "ventas_clean.parquet"
    df.to_parquet(out_path, partition_cols=["fecha", "pais"], index=False)


def guardar_eventos_procesados(df: pd.DataFrame) -> None:
    
    df = df.copy()
    df["fecha"] = df["timestamp"].dt.date
    out_path = PROCESSED_DIR / "eventos_clean.parquet"
    df.to_parquet(out_path, partition_cols=["fecha", "pais"], index=False)


def construir_vista_serving(
    ventas: pd.DataFrame,
    eventos: pd.DataFrame,
    paises: pd.DataFrame
) -> None:
    

    # Agregación diaria de ventas
    ventas = ventas.copy()
    ventas["fecha"] = pd.to_datetime(ventas["fecha"]).dt.date
    agg_ventas = (
        ventas.groupby(["pais", "fecha"], as_index=False)
        .agg(
            importe_total=("importe", "sum"),
            unidades_total=("unidades", "sum"),
        )
    )

    # Agregación diaria de eventos
    eventos = eventos.copy()
    eventos["fecha"] = pd.to_datetime(eventos["timestamp"]).dt.date

    if "event_id" in eventos.columns:
        eventos_total = ("event_id", "count")
    else:
        eventos_total = ("timestamp", "count")

    agg_eventos = (
        eventos.groupby(["pais", "fecha"], as_index=False)
        .agg(
            eventos_total=eventos_total,
            eventos_ok_pct=("ok", "mean"),
            bytes_total=("bytes", "sum"),
        )
    )

    # Integración con datos externos de países
    paises = paises.copy()
    cols_externas = [c for c in paises.columns if c != "pais"]

    df_integrado = (
        agg_ventas
        .merge(agg_eventos, on=["pais", "fecha"], how="outer")
        .merge(paises[["pais"] + cols_externas], on="pais", how="left")
    )

    # KPI derivado: ventas medias por evento
    df_integrado["ventas_por_evento"] = (
        df_integrado["importe_total"] / df_integrado["eventos_total"]
    )

    # Evitamos infinitos o NaN por divisiones por cero
    df_integrado["ventas_por_evento"] = (
        df_integrado["ventas_por_evento"]
        .replace([float("inf"), -float("inf")], 0)
        .fillna(0)
    )

    # Escritura final en formato Parquet
    out_path = SERVING_DIR / "daily_country_kpi.parquet"
    df_integrado.to_parquet(out_path, index=False)


def run_pipeline() -> None:
    
    _ensure_dirs()

    ventas_path = RAW_DIR / "ventas.csv"
    eventos_path = RAW_DIR / "eventos.jsonl"
    paises_path = RAW_DIR / "paises_open_data.csv"

    print(f"Leyendo ventas desde {ventas_path}")
    ventas = cargar_ventas(ventas_path)

    print(f"Leyendo eventos desde {eventos_path}")
    eventos = cargar_eventos(eventos_path)

    print(f"Leyendo países desde {paises_path}")
    paises = cargar_paises(paises_path)

    print("Guardando datos procesados en data/processed/")
    guardar_ventas_procesadas(ventas)
    guardar_eventos_procesados(eventos)

    print("Construyendo vista diaria por país en data/serving/")
    construir_vista_serving(ventas, eventos, paises)

    print("Pipeline completado correctamente.")


if __name__ == "__main__":
    run_pipeline()
