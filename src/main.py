import requests
import pandas as pd
from pathlib import Path
import logging

# Configuracion de logging
logging.basicConfig(
    level=logging.INFO, 
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# ----------------------------------
# PARTE 1 EXTRAER DATOS DE LA API
# ----------------------------------
# URL de la API
def extract_data():
    url = "https://dummyjson.com/products"

    limit = 30  # Número máximo de productos a descargar
    skip = 0   # Número de productos a omitir (para paginación)
    products = []

    logging.info("Iniciando extracción de productos")

    while True:
        params = {"limit": limit, "skip": skip}
        # Realizar petición HTTP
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
        skip += limit

    return products


# ----------------------------------
# PARTE 2 TRANSFORMAR DATOS
# ----------------------------------
def transform_data(products):
    logging.info("Iniciando transformación")
    df = pd.DataFrame(products)
    columns = ["id", "title", "category", "price", "rating", "stock"]

    df = df[columns]

    # Eliminamos los duplicados por 'id'
    df = df.drop_duplicates(subset="id")

    logging.info(
        f"Transformación completada: {len(df)} registros"
    )

    return df

# ---------------------------------
# PARTE 2.1 IMPLEMENTACION FUNCION EXTRACCION INCREMENTAL
# ---------------------------------
def load_existing_data():
    file_path = Path("data/raw/products.csv")
    if file_path.exists():
        data = pd.read_csv(file_path)
        return data
    else:
        df = pd.DataFrame(columns=["id", "title", "category", "price", "rating", "stock"])
        return df

def get_new_records(existing_df, new_df):
    new_records = new_df[
        ~new_df['id'].isin(existing_df['id'])
    ]
    return new_records

# ----------------------------------
# PARTE 3 LOAD DATA
# ----------------------------------
def load_data(df):
    # Definir la ruta del archivo de salida
    output_path = Path("data/raw/products.csv")

    # Crear el directorio si no existe
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Guardar el DataFrame en un archivo CSV
    df.to_csv(output_path, index=False, encoding="utf-8")

    print(f"Archivo guardado en: {output_path}")

    logging.info(f"Archivo guardado en: {output_path}")


def main():
    try:
        products = extract_data()
        df = transform_data(products)
        load_data(df)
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