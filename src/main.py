
import requests
import pandas as pd
from pathlib import Path
import logging

# ----------------------------------
# CONFIGURACIÓN
# ----------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

OUTPUT_PATH = Path("data/raw/products.csv")

COLUMNS = ["id", "title", "category", "price", "rating", "stock"]


# ----------------------------------
# PARTE 1: EXTRAER DATOS
# ----------------------------------

def extract_data():
    url = "https://dummyjson.com/products"

    limit = 30
    skip = 0
    products = []

    logging.info("Iniciando extracción de productos")

    while True:
        params = {"limit": limit, "skip": skip}

        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()

        data = response.json()

        batch = data["products"]
        total = data["total"]

        if not batch and len(products) < total:
            raise ValueError("La API devolvió una página vacía")

        products.extend(batch)

        logging.info(
            f"Productos descargados: {len(products)} / {total}"
        )

        if len(products) >= total:
            break

        skip += len(batch)

    return products


# ----------------------------------
# PARTE 2: TRANSFORMAR DATOS
# ----------------------------------

def transform_data(products):
    logging.info("Iniciando transformación")

    df = pd.DataFrame(products)

    df = df[COLUMNS]

    df = df.drop_duplicates(subset="id")

    logging.info(
        f"Transformación completada: {len(df)} registros"
    )

    return df


# ----------------------------------
# PARTE 3: CARGAR DATOS EXISTENTES
# ----------------------------------

def load_existing_data():
    if OUTPUT_PATH.exists():
        logging.info("Leyendo datos existentes")

        df = pd.read_csv(OUTPUT_PATH)

        return df

    logging.info("No existe un CSV anterior. Primera ejecución.")

    return pd.DataFrame(columns=COLUMNS)


# ----------------------------------
# PARTE 4: IDENTIFICAR REGISTROS NUEVOS
# ----------------------------------

def get_new_records(existing_df, new_df):

    new_records = new_df[
        ~new_df["id"].isin(existing_df["id"])
    ]

    logging.info(
        f"Registros nuevos identificados: {len(new_records)}"
    )

    return new_records


# ----------------------------------
# PARTE 5: GUARDAR DATOS
# ----------------------------------

def load_data(existing_df, new_records):

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    all_records = pd.concat(
        [existing_df, new_records],
        ignore_index=True
    )

    all_records.to_csv(
        OUTPUT_PATH,
        index=False,
        encoding="utf-8"
    )

    logging.info(
        f"Total de productos almacenados: {len(all_records)}"
    )

    logging.info(f"Archivo guardado en: {OUTPUT_PATH}")


# ----------------------------------
# PARTE 6: EJECUTAR PIPELINE
# ----------------------------------

def main():

    try:
        # 1. Extraer productos de la API
        products = extract_data()

        # 2. Transformar los productos
        new_df = transform_data(products)

        # 3. Leer los productos que ya tenemos
        existing_df = load_existing_data()

        # 4. Identificar únicamente los productos nuevos
        new_records = get_new_records(existing_df, new_df)

        # 5. Guardar los nuevos productos
        if not new_records.empty:

            load_data(existing_df, new_records)

        else:
            logging.info("No hay productos nuevos para agregar")

        logging.info("Pipeline ejecutado correctamente")

    except requests.exceptions.RequestException:
        logging.exception("Error durante la petición HTTP")

    except (ValueError, KeyError, TypeError):
        logging.exception("Error procesando los datos")

    except OSError:
        logging.exception("Error guardando el archivo")

    except Exception:
        logging.exception("Error inesperado")


if __name__ == "__main__":
    main()
