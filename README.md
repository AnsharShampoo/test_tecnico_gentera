# Test técnico Gentera: Ingeniero de ML C2
**Anshar Barrón**

## Prerrequisitos
Para ejecutar el script de python analisis_hospitales.py, es recomendable crear un ambiente virtual mediante el comando:
```
$ python3 -m venv env
```
Posteriormente, inicializar el ambiente a través del comando: 
```
$ source env/bin/activate
```

Una vez inicializado, por favor instalar las bibliotecas adicionales necesarias para la ejecución del código, puede utilizar el comando desde el directorio principal del entregable (test_anshar):
```
$ pip install -r src/requirements.txt
```

## Funcionamiento
El script debe ser ejecutado en la línea de comandos añadiendo la dirección donde se encuentra el archivo Hospitales.xlsx, al estar posicionados en el directorio principal del entregable, basta con utilizar el comando:
```
$ python3 src/analisis_hospitales.py Hospitales.xlsx 
```

El script exportará los datos obtenidos del archivo xlsx en diferentes parquets, guardados dentro de la carpeta "data_parquets" (divididos en features, dataset, entidades, egreso y enfermedad), de la misma forma se generará un parquet con los resultados del análisis estadístico del dataset (llamado reporte). Una versión en texto plano del análisis estadístico se guardará en la carpeta principal. 

Aunado a esto, puede consultarse un pequeño dashboard interactivo en desplegado en Streamlit, donde se podrá acceder a la información del reporte y explorar los datos a través de gráficas básicas. 