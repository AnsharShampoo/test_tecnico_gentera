import pandas as pd
import json
import sys
import os

# Función para dividir el archivo de excel en diferentes dataframes
def extraccion_de_datos(file_path: str) -> tuple[pd.DataFrame]:
    try:
        features_df = pd.read_excel(file_path, sheet_name="Descripción Campos")
        dataset_df = pd.read_excel(file_path, sheet_name="Base de datos")
        catalogos_df = pd.read_excel(file_path, sheet_name="Catalogos")
    except ValueError as e:
        raise RuntimeError(
            f"Error: No se encontraron las hojas esperadas en el archivo {file_path}. "
            "Se requieren: 'Descripción Campos', 'Base de datos', 'Catalogos'."
        ) from e
    return features_df, dataset_df, catalogos_df

# Función que permite extraer las diferentes tablas contenidas en la tabla "catálogos"
def extraer_catalogos(catalogos_df: pd.DataFrame) -> tuple[pd.DataFrame]:
    try:
        entidades_df = catalogos_df.loc[0:31, ["ENTIDAD", "NOMBRE_ENTIDAD"]]
        egreso_df = catalogos_df.loc[0:7, ["MOTIVO_EGRESO", "MOTIVO_EGRESO_DESC"]]
        enfermedad_df = catalogos_df.loc[0:12642, ["CODIGO_ENFERMEDAD", "CODIGO_ENFERMEDAD_DESC"]]
    except KeyError as e:
        raise RuntimeError("Error: El DataFrame 'Catalogos' no contiene las columnas esperadas.") from e
    return entidades_df, egreso_df, enfermedad_df

# Función que transforma catálogos en diccionarios
def convertir_catalogos(entidades_df: pd.DataFrame, egreso_df: pd.DataFrame, enfermedad_df: pd.DataFrame) -> tuple[dict]:
    entidades_dict = dict(zip(entidades_df["ENTIDAD"], entidades_df["NOMBRE_ENTIDAD"]))
    egreso_dict = dict(zip(egreso_df["MOTIVO_EGRESO"], egreso_df["MOTIVO_EGRESO_DESC"]))
    enfermedad_dict = dict(zip(enfermedad_df["CODIGO_ENFERMEDAD"], enfermedad_df["CODIGO_ENFERMEDAD_DESC"]))
    return entidades_dict, egreso_dict, enfermedad_dict

# Función que permite exportar los dataframes en parquet
def exportar_dataframes(dataframes: dict[str, pd.DataFrame], output_dir: str) -> None:
    os.makedirs(output_dir, exist_ok=True)
    for name, dataframe in dataframes.items():
        for col in dataframe.columns:
            if dataframe[col].dtype == "object":
                dataframe[col] = dataframe[col].astype(str)
        dataframe.to_parquet(os.path.join(output_dir, f"{name}.parquet"), index=False)

# Función que genera un reporte estadístico como diccionario
def generar_reporte_estadistico(dataset_df: pd.DataFrame) -> dict:
    reporte = {}
    reporte["NaN_por_columna"] = dataset_df.isna().sum().to_dict()
    reporte["describe"] = dataset_df.describe(include="all").transpose().to_dict()

    numeric_cols = dataset_df.select_dtypes(include="number").columns
    reporte["medias"] = dataset_df[numeric_cols].mean().to_dict()
    reporte["medianas"] = dataset_df[numeric_cols].median().to_dict()
    reporte["modas"] = dataset_df[numeric_cols].mode().iloc[0].to_dict()

    object_cols = dataset_df.select_dtypes(include="object").columns
    top_frecuencias = {}
    for col in object_cols:
        top_frecuencias[col] = dataset_df[col].value_counts().head(20).to_dict()
    reporte["frecuencias_categoricas"] = top_frecuencias

    return reporte

# Función que exporta el reporte a un archivo de texto legible
def exportar_reporte_txt(reporte: dict, file_name: str = "reporte.txt") -> None:
    with open(file_name, "w", encoding="utf-8") as f:
        f.write("==== REPORTE ESTADÍSTICO ====\n\n")
        f.write(">> Valores Nulos por Columna:\n")
        for col, val in reporte["NaN_por_columna"].items():
            f.write(f"  {col}: {val}\n")
        f.write("\n")

        f.write(">> Estadísticos Básicos (describe):\n")
        f.write(json.dumps(reporte["describe"], indent=2, ensure_ascii=False))
        f.write("\n\n")

        f.write(">> Media, Mediana y Moda (numéricos):\n")
        for col in reporte["medias"]:
            f.write(f"  {col}: Media={reporte['medias'][col]}, Mediana={reporte['medianas'][col]}, Moda={reporte['modas'][col]}\n")
        f.write("\n")

        f.write(">> Top Frecuencias en Variables Categóricas:\n")
        for col, freqs in reporte["frecuencias_categoricas"].items():
            f.write(f"  {col}:\n")
            for val, count in freqs.items():
                f.write(f"    {val}: {count}\n")
        f.write("\n")

# Función que exporta el reporte estadístico guardado en un diccionario como parquet
def generar_reporte_dataframe(reporte: dict) -> pd.DataFrame:
    flat_data = []
    for col, val in reporte["NaN_por_columna"].items():
        flat_data.append({"seccion": "NaN_por_columna", "columna": col, "valor": val})

    for col, stats in reporte["describe"].items():
        for stat, val in stats.items():
            flat_data.append({"seccion": "describe", "columna": col, "metrica": stat, "valor": val})

    for col in reporte["medias"]:
        flat_data.append({"seccion": "medias", "columna": col, "valor": reporte["medias"][col]})
        flat_data.append({"seccion": "medianas", "columna": col, "valor": reporte["medianas"][col]})
        flat_data.append({"seccion": "modas", "columna": col, "valor": reporte["modas"][col]})

    for col, freqs in reporte["frecuencias_categoricas"].items():
        for val, count in freqs.items():
            flat_data.append({"seccion": "frecuencias_categoricas", "columna": col, "valor_categoria": val, "conteo": count})

    df_reporte = pd.DataFrame(flat_data)

    return df_reporte

def main():
    if len(sys.argv) != 2:
        print("Uso: python script.py <archivo.xlsx>")
        sys.exit(1)

    file_path = sys.argv[1]

    if not file_path.endswith(".xlsx"):
        print("Error: El archivo debe tener extensión .xlsx")
        sys.exit(1)

    if not os.path.exists(file_path):
        print(f"Error: El archivo '{file_path}' no existe.")
        sys.exit(1)

    try:
        features_df, dataset_df, catalogos_df = extraccion_de_datos(file_path)
        entidades_df, egreso_df, enfermedad_df = extraer_catalogos(catalogos_df)
        entidades_dict, egreso_dict, enfermedad_dict = convertir_catalogos(entidades_df, egreso_df, enfermedad_df)

        # Generar reporte
        reporte = generar_reporte_estadistico(dataset_df)
        reporte_df = generar_reporte_dataframe(reporte)
        # Exportar DataFrames en parquet
        nombres_dataframes = {
            "features": features_df,
            "dataset": dataset_df,
            "entidades": entidades_df,
            "egreso": egreso_df,
            "enfermedad": enfermedad_df,
            "reporte": reporte_df,
        }
        exportar_dataframes(nombres_dataframes, "data_parquets")

        # Exportar en TXT y PARQUET (al directorio principal)
        exportar_reporte_txt(reporte, "reporte.txt")
        print("Proceso completado exitosamente.")

    except Exception as e:
        print(f"Ocurrió un error durante la ejecución: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
