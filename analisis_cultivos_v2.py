import rasterio          # Lectura y manejo de archivos ráster geoespaciales
import numpy as np       # Trabajo con matrices y operaciones numéricas
import pandas as pd      # Creación y análisis de tablas de datos
import matplotlib.pyplot as plt  # Creación de gráficos y visualizaciones
import geopandas as gpd  # Lectura y procesamiento de datos vectoriales geográficos

from rasterio.features import geometry_mask
# Permite crear máscaras ráster a partir de geometrías vectoriales.
from pathlib import Path
# Permite manejar rutas y carpetas de forma más segura y ordenada.

# ============================================================
# CONFIGURACIÓN DE CARPETAS DE SALIDA
# Objetivo: definir y crear automáticamente las carpetas donde
# se guardarán los productos generados por V2.
# ============================================================

carpeta_resultados = Path("resultados/V2")
# Carpeta principal de resultados de la versión V2.

carpeta_tablas = carpeta_resultados / "tablas"
# Carpeta para archivos CSV.

carpeta_graficos = carpeta_resultados / "graficos"
# Carpeta para gráficos PNG.

carpeta_rasters = carpeta_resultados / "rasters"
# Carpeta para GeoTIFF generados por Python.


carpeta_tablas.mkdir(parents=True, exist_ok=True)
carpeta_graficos.mkdir(parents=True, exist_ok=True)
carpeta_rasters.mkdir(parents=True, exist_ok=True)
# .mkdir() crea cada carpeta.
# parents=True crea también las carpetas superiores si faltan.
# exist_ok=True evita errores si las carpetas ya existen.

# ============================================================
# BLOQUE 1 - Definición de archivos de entrada
# Objetivo: indicar dónde están los dos rásteres que vamos
# a comparar: NDVI de Sentinel-2 y cultivos del MNC de INTA.
# ============================================================

ruta_ndvi = r"Sentinel/Productos/NDVI_20240111.tif"  # Ráster NDVI del 11/01/2024
ruta_mnc = r"mapas/Procesados/MNC_2024_3partidos_alineado_NDVI.tif"  # MNC alineado al NDVI


# ============================================================
# BLOQUE 2 - Lectura del NDVI
# Objetivo: abrir el ráster NDVI y convertir su banda 1
# en una matriz NumPy para poder analizar sus píxeles.
# ============================================================

with rasterio.open(ruta_ndvi) as src_ndvi:   # Abre el archivo ráster
    ndvi = src_ndvi.read(1)                   # Lee la banda 1 como matriz NumPy
    transform_ndvi = src_ndvi.transform

    print("NDVI")
    print("Forma:", ndvi.shape)               # Cantidad de filas y columnas
    print("CRS:", src_ndvi.crs)               # Sistema de coordenadas
    print("Resolución:", src_ndvi.res)         # Tamaño de cada píxel


# ============================================================
# BLOQUE 3 - Lectura del MNC
# Objetivo: abrir el mapa de cultivos de INTA ya alineado
# espacialmente con el NDVI y convertirlo en una matriz.
# ============================================================

with rasterio.open(ruta_mnc) as src_mnc:      # Abre el ráster categórico del INTA
    cultivos = src_mnc.read(1)                # Lee la banda 1 como matriz NumPy

    print("\nMNC")
    print("Forma:", cultivos.shape)            # Cantidad de filas y columnas
    print("CRS:", src_mnc.crs)                 # Sistema de coordenadas
    print("Resolución:", src_mnc.res)           # Tamaño de cada píxel

# ============================================================
# BLOQUE 4 - Identificación de clases presentes en el MNC
# Objetivo: detectar qué códigos de clasificación del INTA
# existen dentro de nuestra zona de estudio.
# ============================================================

codigos, cantidades = np.unique(cultivos, return_counts=True)
# np.unique identifica los valores distintos de la matriz.
# return_counts=True cuenta cuántos píxeles pertenecen a cada valor.

print("\nCódigos presentes en el MNC:")

for codigo, cantidad in zip(codigos, cantidades):
    # zip relaciona cada código encontrado con su cantidad de píxeles.
    print(codigo, "->", cantidad, "píxeles")

# ============================================================
# BLOQUE 5 - Diccionario de clases del MNC
# Objetivo: relacionar los códigos numéricos del ráster del INTA
# con el nombre real de cada cultivo según la leyenda oficial.
# ============================================================

clases_mnc = {
    10: "Maíz",
    11: "Soja",
    12: "Girasol",
    18: "Sorgo",
    22: "No agrícola"
}

# ============================================================
# BLOQUE 6 - Función de análisis estadístico por cultivo
# Objetivo: extraer los valores NDVI de un cultivo, eliminar
# valores inválidos y calcular sus estadísticas descriptivas.
# ============================================================

def analizar_cultivo(codigo, nombre):
    # Recibe el código numérico del MNC y el nombre del cultivo.

    mascara_cultivo = cultivos == codigo
    # Crea una matriz True/False.
    # True indica los píxeles pertenecientes al cultivo.

    valores_ndvi = ndvi[mascara_cultivo]
    # Extrae del ráster NDVI solamente esos píxeles.

    mascara_valida = (valores_ndvi >= -1) & (valores_ndvi <= 1)
    # Identifica los valores dentro del rango válido del NDVI.

    valores_validos = valores_ndvi[mascara_valida]
    # Conserva solamente los valores NDVI válidos.

    if valores_validos.size == 0:
        # Comprueba si quedaron píxeles válidos.
        # Si no existen, evita calcular estadísticas sobre un array vacío.

        return None
        # Finaliza la función indicando que no hay resultado.

    resultado = {
        "codigo": codigo,
        "cultivo": nombre,
        "pixeles_mnc": valores_ndvi.size,
        "pixeles_validos": valores_validos.size,
        "media": np.mean(valores_validos),
        "mediana": np.median(valores_validos),
        "desvio": np.std(valores_validos),
        "p25": np.percentile(valores_validos, 25),
        "p75": np.percentile(valores_validos, 75)
    }
    # Reúne todas las estadísticas en un diccionario.

    return resultado
    # Devuelve el resultado para utilizarlo fuera de la función.

# ============================================================
# BLOQUE 7 - Análisis automático de todos los cultivos
# Objetivo: recorrer las clases agrícolas del MNC, aplicar
# la función analizar_cultivo() y almacenar cada resultado.
# ============================================================

resultados = []
# Crea una lista vacía donde guardaremos el resultado de cada cultivo.

for codigo, nombre in clases_mnc.items():
    # .items() permite recorrer cada pareja código:nombre
    # almacenada en el diccionario clases_mnc.

    if nombre != "No agrícola":
        # Excluye la clase 22 porque nuestro análisis estadístico
        # está enfocado en los cultivos.

        resultado = analizar_cultivo(codigo, nombre)
        # Ejecuta la función de análisis para el cultivo actual.

        if resultado is not None:
            # Comprueba que existan píxeles NDVI válidos.

            resultados.append(resultado)
            # Agrega el resultado a la lista general.

# ============================================================
# BLOQUE 8 - Creación de tabla de resultados
# Objetivo: convertir la lista de resultados en un DataFrame
# de Pandas para poder analizar, visualizar y exportar datos.
# ============================================================

df_resultados = pd.DataFrame(resultados)
# pd.DataFrame() convierte la lista de diccionarios en una tabla.

print("\nResumen NDVI por cultivo")
print(df_resultados)
# Muestra la tabla completa en la terminal.

# ============================================================
# BLOQUE 9 - Preparación y exportación de resultados
# Objetivo: mejorar la presentación de la tabla y guardarla
# como archivo CSV dentro de la carpeta de resultados de V2.
# ============================================================

df_exportar = df_resultados.copy()
# .copy() crea una copia del DataFrame para no modificar el original.

columnas_ndvi = ["media", "mediana", "desvio", "p25", "p75"]
# Guarda en una lista los nombres de las columnas con valores NDVI.

df_exportar[columnas_ndvi] = df_exportar[columnas_ndvi].round(4)
# .round(4) redondea esas columnas a cuatro decimales.

ruta_salida = (
    carpeta_tablas / "resumen_ndvi_por_cultivo_20240111.csv"
)
# Define dónde y con qué nombre se guardará el archivo.

df_exportar.to_csv(ruta_salida, index=False)
# .to_csv() guarda el DataFrame como CSV.
# index=False evita guardar la columna 0, 1, 2, 3 del índice de Pandas.

print("\nTabla exportada:")
print(df_exportar)


# ============================================================
# BLOQUE 10 - Comparación normalizada de NDVI entre cultivos
# Objetivo: comparar la forma de las distribuciones de NDVI
# independientemente de la cantidad de píxeles de cada cultivo.
# ============================================================

cultivos_grafico = {
    10: "Maíz",
    11: "Soja",
    18: "Sorgo"
}

plt.figure(figsize=(10, 6))
# Crea una única figura donde dibujaremos los tres cultivos.


for codigo, nombre in cultivos_grafico.items():
    # Recorre Maíz, Soja y Sorgo.

    mascara = cultivos == codigo
    # Selecciona las posiciones correspondientes al cultivo.

    valores_ndvi = ndvi[mascara]
    # Extrae el NDVI de esas mismas posiciones.

    valores_validos = valores_ndvi[
        (valores_ndvi >= -1) & (valores_ndvi <= 1)
    ]
    # Elimina NoData y valores fuera del rango válido.

    plt.hist(
        valores_validos,
        bins=50,
        density=True,
        histtype="step",
        linewidth=2,
        label=nombre
    )
    # density=True normaliza el histograma.
    # histtype="step" dibuja solamente el contorno.
    # label guarda el nombre para identificar cada distribución.


plt.title("Distribución normalizada de NDVI por cultivo - 11/01/2024")
# Título general del gráfico.

plt.xlabel("NDVI")
# Eje X = valor del índice NDVI.

plt.ylabel("Densidad")
# Eje Y = densidad, no cantidad absoluta de píxeles.

plt.legend()
# Muestra qué línea corresponde a cada cultivo.

plt.grid(alpha=0.2)
# Agrega una cuadrícula suave para facilitar la lectura.

plt.tight_layout()
# Ajusta automáticamente los márgenes.


ruta_grafico_distribuciones = (
    r"resultados/V2/graficos/distribucion_ndvi_cultivos_20240111.png"
)
# Define dónde se guardará el gráfico.


plt.savefig(
    ruta_grafico_distribuciones,
    dpi=300,
    bbox_inches="tight"
)
# Guarda el gráfico ANTES de mostrarlo.
# dpi=300 genera una imagen de alta resolución.
# bbox_inches="tight" elimina márgenes innecesarios.


print("\nGráfico de distribuciones exportado:")
print(ruta_grafico_distribuciones)
# Confirma en la terminal dónde se guardó.


plt.close()
# Cierra la figura después de exportarla.

# ============================================================
# BLOQUE 11 - Clasificación espacial del NDVI de soja
# Objetivo: separar los píxeles de soja en rangos de NDVI
# para estudiar posteriormente dónde se localiza cada grupo.
# ============================================================

mascara_soja = cultivos == 11
# True únicamente donde el MNC clasifica el píxel como soja.

mascara_ndvi_valido = (ndvi >= -1) & (ndvi <= 1)
# True únicamente donde el NDVI tiene un valor válido.

soja_valida = mascara_soja & mascara_ndvi_valido
# True solamente donde coinciden:
# soja según MNC + NDVI válido.


soja_bajo = soja_valida & (ndvi < 0.30)
# Selecciona soja con NDVI menor a 0.30.

soja_medio_bajo = soja_valida & (ndvi >= 0.30) & (ndvi < 0.50)
# Selecciona soja entre 0.30 y 0.50.

soja_medio_alto = soja_valida & (ndvi >= 0.50) & (ndvi < 0.65)
# Selecciona soja entre 0.50 y 0.65.

soja_alto = soja_valida & (ndvi >= 0.65)
# Selecciona soja con NDVI igual o mayor a 0.65.

cantidad_bajo = np.count_nonzero(soja_bajo)
# Cuenta cuántos True existen en la máscara.

cantidad_medio_bajo = np.count_nonzero(soja_medio_bajo)
cantidad_medio_alto = np.count_nonzero(soja_medio_alto)
cantidad_alto = np.count_nonzero(soja_alto)

total_soja_valida = np.count_nonzero(soja_valida)

print("\nDistribución de soja por rangos NDVI")
print("NDVI < 0.30:", cantidad_bajo)
print("0.30 - 0.50:", cantidad_medio_bajo)
print("0.50 - 0.65:", cantidad_medio_alto)
print("NDVI >= 0.65:", cantidad_alto)

print("\nControl")
print("Total soja válida:", total_soja_valida)
print(
    "Suma de clases:",
    cantidad_bajo
    + cantidad_medio_bajo
    + cantidad_medio_alto
    + cantidad_alto
)

# ============================================================
# BLOQUE 12 - Creación del mapa de clases NDVI de soja
# Objetivo: convertir las máscaras de NDVI en un ráster
# categórico georreferenciado para visualizarlo en QGIS.
# ============================================================

clasificacion_soja = np.zeros(ndvi.shape, dtype=np.uint8)
# Crea una matriz del mismo tamaño que el NDVI.
# Inicialmente todos los píxeles tienen valor 0.
# uint8 permite almacenar valores enteros entre 0 y 255.

clasificacion_soja[soja_bajo] = 1
# Clase 1 = NDVI < 0.30

clasificacion_soja[soja_medio_bajo] = 2
# Clase 2 = NDVI entre 0.30 y 0.50

clasificacion_soja[soja_medio_alto] = 3
# Clase 3 = NDVI entre 0.50 y 0.65

clasificacion_soja[soja_alto] = 4
# Clase 4 = NDVI >= 0.65

ruta_clasificacion = (
    carpeta_rasters / "soja_clases_ndvi_20240111.tif"
)

with rasterio.open(ruta_ndvi) as src:
    # Abre el NDVI original para copiar su información geográfica.

    perfil = src.profile.copy()
    # Copia los metadatos del ráster: dimensiones, CRS,
    # transformación espacial, formato, etc.

    perfil.update(
        dtype=rasterio.uint8,
        count=1,
        nodata=0
    )
    # Modifica únicamente lo necesario para nuestro nuevo ráster.

with rasterio.open(
    ruta_clasificacion,
    "w",
    **perfil
) as dst:
    # "w" significa write: abrir el archivo para escritura.
    # **perfil pasa los parámetros geográficos almacenados
    # dentro del diccionario perfil.

    dst.write(clasificacion_soja, 1)
    # Escribe nuestra matriz como la banda 1 del GeoTIFF.

print("\nRaster de clases NDVI de soja exportado:")
print(ruta_clasificacion)

# ============================================================
# BLOQUE 13 - Lectura de los partidos de estudio
# Objetivo: cargar los límites vectoriales de Rojas,
# Pergamino y Colón para cruzarlos con el MNC y el NDVI.
# ============================================================

ruta_partidos = r"mapas/vector/partidos_estudio.geojson"
# Define la ubicación del archivo vectorial.

partidos = gpd.read_file(ruta_partidos)
# gpd.read_file() lee el GeoJSON y lo convierte en un GeoDataFrame.

print("\nPartidos de estudio")
print(partidos)
# Muestra los registros y atributos del archivo.

print("\nCRS de partidos:")
print(partidos.crs)
# Muestra el sistema de coordenadas del vector.

# ============================================================
# BLOQUE 14 - Reproyección de los partidos
# Objetivo: transformar los límites de los partidos al mismo
# CRS utilizado por los rásteres NDVI y MNC: EPSG:32720.
# ============================================================

partidos_utm = partidos.to_crs("EPSG:32720")
# .to_crs() reproyecta las geometrías al CRS indicado.
# En este caso pasamos de EPSG:4326 a UTM 20S.

print("\nCRS de partidos reproyectados:")
print(partidos_utm.crs)

print("\nPartidos:")
print(partidos_utm["fna"])
# Selecciona solamente la columna que contiene los nombres.

# ============================================================
# BLOQUE 15 - Análisis NDVI por partido y cultivo
# Objetivo: combinar la ubicación geográfica de cada partido
# con las clases del MNC y los valores válidos de NDVI.
# ============================================================

resultados_partidos = []
# Lista donde guardaremos cada combinación partido-cultivo.

mascara_ndvi_valido = (ndvi >= -1) & (ndvi <= 1)
# Identifica todos los píxeles con NDVI válido.
# Se calcula una sola vez porque no depende del partido ni del cultivo.

for _, partido in partidos_utm.iterrows():
    # Recorre los tres partidos, una fila del GeoDataFrame por vez.

    nombre_partido = partido["fna"]
    # Extrae el nombre del partido.

    geometria = [partido.geometry]
    # Guarda la geometría como una lista para geometry_mask().

    mascara_partido = geometry_mask(
        geometria,
        out_shape=ndvi.shape,
        transform=transform_ndvi,
        invert=True
    )
    # Convierte el polígono del partido en una máscara True/False
    # con exactamente la misma grilla que el NDVI.

    for codigo, nombre_cultivo in clases_mnc.items():
        # Recorre las clases del MNC.

        if nombre_cultivo != "No agrícola":
            # Excluye la clase 22 porque no representa un cultivo.

            mascara_cultivo = cultivos == codigo
            # True donde el MNC identifica el cultivo actual.

            mascara_final = (
                mascara_partido
                & mascara_cultivo
                & mascara_ndvi_valido
            )
            # Conserva únicamente los píxeles que:
            # 1. están dentro del partido,
            # 2. pertenecen al cultivo,
            # 3. tienen un NDVI válido.

            valores = ndvi[mascara_final]
            # Extrae los NDVI de esa combinación partido-cultivo.

            if valores.size > 0:
                # Solo calcula estadísticas si existen píxeles.

                resultado = {
                    "partido": nombre_partido,
                    "codigo": codigo,
                    "cultivo": nombre_cultivo,
                    "pixeles": valores.size,
                    "hectareas": valores.size * 0.01,
                    "media": np.mean(valores),
                    "mediana": np.median(valores),
                    "desvio": np.std(valores),
                    "p25": np.percentile(valores, 25),
                    "p75": np.percentile(valores, 75)
                }
                # Guarda las estadísticas en un diccionario.

                resultados_partidos.append(resultado)
                # Agrega el resultado a la lista general.

# ============================================================
# BLOQUE 16 - Tabla NDVI por partido y cultivo
# Objetivo: convertir los resultados espaciales en una tabla
# para comparar cultivos entre Rojas, Pergamino y Colón.
# ============================================================

df_partidos = pd.DataFrame(resultados_partidos)
# Convierte la lista de diccionarios en un DataFrame.

columnas_redondear = [
    "hectareas", "media", "mediana", "desvio", "p25", "p75"
]
# Define qué columnas numéricas queremos presentar redondeadas.

df_partidos[columnas_redondear] = (
    df_partidos[columnas_redondear].round(4)
)
# Redondea esas columnas a cuatro decimales.

print("\nNDVI por partido y cultivo")
print(df_partidos)

# ============================================================
# BLOQUE 17 - Exportación de resultados por partido y cultivo
# Objetivo: guardar la tabla final del cruce espacial entre
# partidos, cultivos del MNC y NDVI Sentinel-2.
# ============================================================

ruta_tabla_partidos = (
    carpeta_tablas / "ndvi_por_partido_cultivo_20240111.csv"
)
# Define la ubicación y el nombre del archivo de salida.

df_partidos.to_csv(
    ruta_tabla_partidos,
    index=False
)
# .to_csv() exporta el DataFrame a formato CSV.
# index=False evita guardar el índice interno 0, 1, 2...

print("\nTabla por partido y cultivo exportada:")
print(ruta_tabla_partidos)

# ============================================================
# BLOQUE 18 - Comparación de NDVI por partido y cultivo
# Objetivo: visualizar cómo cambia el NDVI mediano de los
# principales cultivos entre Rojas, Pergamino y Colón.
# ============================================================

df_grafico = df_partidos[
    df_partidos["cultivo"].isin(["Maíz", "Soja", "Sorgo"])
].copy()
# .isin() selecciona solamente las filas cuyos cultivos
# pertenecen a la lista indicada.
# .copy() crea una copia independiente del resultado.


tabla_grafico = df_grafico.pivot(
    index="partido",
    columns="cultivo",
    values="mediana"
)
# .pivot() reorganiza la tabla:
# filas = partidos
# columnas = cultivos
# valores = NDVI mediano.


print("\nTabla utilizada para el gráfico:")
print(tabla_grafico)
# Muestra en la terminal los datos que se van a graficar.


tabla_grafico.plot(
    kind="bar",
    figsize=(10, 6)
)
# .plot() crea el gráfico a partir del DataFrame.
# kind="bar" genera barras verticales.
# figsize=(10, 6) define el tamaño de la figura.


plt.title("NDVI mediano por partido y cultivo - 11/01/2024")
# Define el título.

plt.xlabel("Partido")
# Define el nombre del eje X.

plt.ylabel("NDVI mediano")
# Define el nombre del eje Y.

plt.xticks(rotation=0)
# Mantiene horizontales los nombres de los partidos.

plt.legend(title="Cultivo")
# Agrega la leyenda correspondiente a cada cultivo.

plt.tight_layout()
# Ajusta automáticamente los márgenes.


ruta_grafico_partidos = (
    carpeta_graficos / "ndvi_mediano_por_partido_20240111.png"
)
# Define dónde se guardará el gráfico.


plt.savefig(
    ruta_grafico_partidos,
    dpi=300,
    bbox_inches="tight"
)
# Guarda el gráfico ANTES de mostrarlo.
# dpi=300 genera una imagen de alta resolución.
# bbox_inches="tight" elimina márgenes innecesarios.


print("\nGráfico por partido exportado:")
print(ruta_grafico_partidos)
# Confirma en la terminal dónde se guardó.


plt.close()
# Cierra la figura después de exportarla.
# Lo hacemos DESPUÉS de haberlo guardado.