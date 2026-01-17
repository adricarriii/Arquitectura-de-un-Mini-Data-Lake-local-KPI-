# GeoNames ETL – Unificación de Códigos Postales

Este repositorio contiene un **proceso ETL (Extract, Transform, Load)** desarrollado en Python que permite extraer, unificar y consultar de forma homogénea los códigos postales de varios países europeos utilizando datos públicos de **GeoNames**.

El proyecto se ha realizado como práctica individual, con el objetivo de aplicar conceptos de ingeniería de datos, tratamiento de datos reales y diseño de procesos ETL robustos.

---

## Objetivos del proyecto

- Extraer automáticamente los datos de códigos postales desde GeoNames.
- Unificar la información de distintos países en un formato común.
- Permitir búsquedas homogéneas independientemente del país.
- Garantizar la robustez frente a datos incompletos o inconsistentes.
- Utilizar España como país obligatorio dentro del conjunto de datos.

---

## Países incluidos

- 🇪🇸 España (ES)
- 🇫🇷 Francia (FR)
- 🇩🇪 Alemania (DE)

---

## Tecnologías utilizadas

- **Python 3**
- **WSL (Windows Subsystem for Linux)**
- **Entorno virtual (`venv`)**
- Librerías estándar de Python:
  - `os`
  - `zipfile`
  - `urllib.request`
  - `csv`

No se utilizan librerías externas para mantener el proyecto ligero y reproducible.

---

## Estructura del proyecto

```text
mini_datalake_project_v2/
├─ README.md
├─ requirements.txt
├─ data/
│  ├─ raw/
│  │  ├─ ventas.csv
│  │  ├─ eventos.jsonl
│  │  └─ paises_open_data.csv
│  ├─ processed/          # Se rellena al ejecutar pipeline.py
│  └─ serving/            # Contendrá daily_country_kpi.parquet
├─ src/
│  ├─ config.py
│  ├─ pipeline.py
│  ├─ analytics_kpi.py
│  └─ kpi_viewer.py
└─ figs/                  # Gráficos PNG generados por analytics_kpi.py
```

## Requisitos

Instala las dependencias con:

```bash
pip install -r requirements.txt
```

Contenido de `requirements.txt`:

- pandas
- pyarrow
- dask[dataframe]
- matplotlib
- flask


## Ejecución del proyecto

### 1. Activar entorno virtual

```bash
source venv/bin/activate
```

### 2. Ejecutar el ETL completo
```bash
python main.py
```
Al finalizar:

Se generará el archivo data/processed/geonames_unified.csv

Se mostrarán ejemplos de búsquedas por consola

## Ejemplos de búsqueda

Búsqueda por código postal: 
```python 
search_by_postal_code(dataset, "28001")
```

Búsqueda por ciudad:
```python 
search_by_city(dataset, "Berlin")
```
   
Búsqueda por país:
```python 
search_by_country(dataset, "FR")
```

