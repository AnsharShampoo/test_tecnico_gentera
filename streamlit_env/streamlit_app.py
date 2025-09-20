import streamlit as st
import pandas as pd
import plotly.express as px

# Función para dividir el archivo de excel en diferentes dataframes
def extraccion_de_datos(file_path: str) -> tuple[pd.DataFrame]:
    features_df = pd.read_excel(file_path, sheet_name="Descripción Campos")
    dataset_df = pd.read_excel(file_path, sheet_name="Base de datos")
    catalogos_df = pd.read_excel(file_path, sheet_name="Catalogos")

    return features_df, dataset_df, catalogos_df

# Función que permite extraer las diferentes tablas contenidas en la tabla "catálogos",
def extraer_catalogos(catalogos_df: pd.DataFrame) -> tuple[pd.DataFrame]:
    entidades_df = catalogos_df.loc[0:31, ["ENTIDAD", "NOMBRE_ENTIDAD"]]
    egreso_df = catalogos_df.loc[0:7, ["MOTIVO_EGRESO", "MOTIVO_EGRESO_DESC"]]
    enfermedad_df = catalogos_df.loc[0:12642, ["CODIGO_ENFERMEDAD", "CODIGO_ENFERMEDAD_DESC"]]
    return entidades_df, egreso_df, enfermedad_df

# Función que transforma catálogos en diccionarios
def convertir_catalogos(entidades_df: pd.DataFrame, egreso_df: pd.DataFrame, enfermedad_df: pd.DataFrame) -> tuple[dict]:
    entidades_dict = dict(zip(entidades_df["ENTIDAD"], entidades_df["NOMBRE_ENTIDAD"]))
    egreso_dict = dict(zip(egreso_df["MOTIVO_EGRESO"], egreso_df["MOTIVO_EGRESO_DESC"]))
    enfermedad_dict = dict(zip(enfermedad_df["CODIGO_ENFERMEDAD"], enfermedad_df["CODIGO_ENFERMEDAD_DESC"]))
    return entidades_dict, egreso_dict, enfermedad_dict

# Función que permite exportar los dataframes en parquets
def exportar_dataframes(dataframes: dict[str, pd.DataFrame]) -> None:
    for name, dataframe in dataframes.items():
        dataframe.to_parquet(f"{name}.parquet", index=False)

# FUnción que genera un reporte estadístico básico sobre el dataset y lo devuelve como un diccionario
def generar_reporte_estadistico(dataset_df: pd.DataFrame, enfermedad_dict: dict[str, str]) -> dict:
    reporte = {}

    # Cantidad de valores nulos
    reporte["NaN_por_columna"] = dataset_df.isna().sum().to_dict()

    # Estadísticos básicos de pandas (describe)
    reporte["describe"] = dataset_df.describe(include="all").transpose().to_dict()

    # Media, mediana, moda 
    columnas_numericas = dataset_df.select_dtypes(include="number").columns
    reporte["medias"] = dataset_df[columnas_numericas].mean().to_dict()
    reporte["medianas"] = dataset_df[columnas_numericas].median().to_dict()
    reporte["modas"] = dataset_df[columnas_numericas].mode().iloc[0].to_dict()

    # Frecuencia de valores para variables categóricas
    object_cols = dataset_df.select_dtypes(include="object").columns
    top_frecuencias = {}
    for col in object_cols:
        frecuencias = dataset_df[col].value_counts().head(5).to_dict()
        # Remapeamos las keys usando el diccionario de descripciones
        frecuencias_desc = {enfermedad_dict.get(k, k): v for k, v in frecuencias.items()}
        top_frecuencias[col] = frecuencias_desc
    reporte["frecuencias_categoricas"] = top_frecuencias["CODIGO_ENFERMEDAD"]

    return reporte

def main():
    file_path = "Hospitales.xlsx"
    features_df, dataset_df, catalogos_df = extraccion_de_datos(file_path=file_path)
    entidades_df, egreso_df, enfermedad_df = extraer_catalogos(catalogos_df=catalogos_df)
    entidades_dict, egreso_dict, enfermedad_dict = convertir_catalogos(entidades_df, egreso_df, enfermedad_df)

    nombres_dataframes = {
        "features": features_df,
        "dataset": dataset_df,
        "entidades": entidades_df,
        "egreso": egreso_df,
        "enfermedad": enfermedad_df
    }

    # UI en Streamlit
    st.title("Gentera: Exploración de datos Hospitalarios")

    # Selección de DataFrame
    nombre_df = "dataset"
    df = dataset_df

    # 1. Mostrar cantidad de observaciones por dataframe
    st.header("Cantidad de Observaciones por DataFrame")
    obs = {name: {"Filas": df.shape[0], "Columnas": df.shape[1]} for name, df in nombres_dataframes.items()}
    st.dataframe(pd.DataFrame(obs).T)

    # 2. Reporte estadístico del dataset
    st.header("Reporte Estadístico del Dataset")
    reporte = generar_reporte_estadistico(dataset_df, enfermedad_dict)

    st.subheader("Valores Nulos por Columna")
    st.write(reporte["NaN_por_columna"])

    st.subheader("Estadísticas básicas")
    st.write(pd.DataFrame(reporte["describe"]))

    st.subheader("Media, Mediana y Moda")
    resumen = pd.DataFrame({
        "Media": reporte["medias"],
        "Mediana": reporte["medianas"],
        "Moda": reporte["modas"]
    })
    st.dataframe(resumen)

    st.subheader("Top de enfermedades más frecuentes")
    st.write(reporte["frecuencias_categoricas"])

    st.subheader("Análisis Gráfico del Dataset principal")
    st.write(f"Mostrando primeras filas del **{nombre_df}**:")
    st.dataframe(df.head())

    # Selección de columna para histograma
    columnas_numericas = df.select_dtypes(include=["number"]).columns.tolist()
    if columnas_numericas:
        nombre_columna = st.selectbox("Selecciona qué feature quieres analizar", columnas_numericas)
        fig = px.histogram(df, x=nombre_columna, nbins=30, title=f"Distribución de los datos por {nombre_columna}")
        st.plotly_chart(fig)
    else:
        st.info("Este DataFrame no contiene columnas numéricas para graficar.")

    # Relación entre dos variables (scatter plot)
    st.subheader("Análisis de la relación entre dos variables")

    columnas_numericas = dataset_df.select_dtypes(include=["number"]).columns.tolist()
    if len(columnas_numericas) >= 2:
        col_x = st.selectbox("Selecciona variable para eje X", columnas_numericas, key="x_axis")
        columnas_sobrantes = [c for c in columnas_numericas if c != col_x]
        col_y = st.selectbox("Selecciona variable para eje Y", columnas_sobrantes, key="y_axis")

        fig_scatter = px.scatter(
            dataset_df,
            x=col_x,
            y=col_y,
            opacity=0.6,
            title=f"Relación entre {col_x} y {col_y}"
        )
        st.plotly_chart(fig_scatter)
    else:
        st.info("No hay suficientes variables numéricas en `dataset` para comparar.")


if __name__ == '__main__':
    main()
