import os

import rasterio
import geopandas as gpd
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from rasterio.mask import mask
from rasterio.warp import calculate_default_transform, reproject, Resampling
from rasterio.io import MemoryFile
from matplotlib.patches import Patch
from matplotlib.colors import ListedColormap

os.environ["OGR_GEOJSON_MAX_OBJ_SIZE"] = "0"

# ---------------------------------------------------------
# CONFIGURACIÓN DEL ANÁLISIS
# ---------------------------------------------------------

# Partidos que forman la zona de estudio.
partidos_objetivo = [
    "Partido de Rojas",
    "Partido de Pergamino",
    "Partido de Colón"
]

# Campaña / raster que se analizará.
ruta_raster = "mapas/MNC_verano-2024.tif"
periodo_analisis = "Verano 2024"

# Sistema de coordenadas métrico utilizado para calcular
# superficies y distancias.
# Debe elegirse una zona UTM adecuada para la región analizada.
crs_destino = "EPSG:32720"

# Carpeta donde se guardarán los resultados.
carpeta_resultados = "resultados_partidos"

# Porcentaje mínimo que debe alcanzar una cobertura
# en al menos un partido para aparecer en los gráficos.
umbral_visualizacion = 0.05

os.makedirs(
    carpeta_resultados,
    exist_ok=True
)

# ---------------------------------------------------------
# DATOS VECTORIALES - IGN
# ---------------------------------------------------------

ruta_departamentos = "mapas/vector/departamento.geojson"

departamentos = gpd.read_file(ruta_departamentos)

partidos_estudio = departamentos[
    departamentos["fna"].isin(partidos_objetivo)
].copy()

nombres_partidos = partidos_estudio["nam"].tolist()

nombre_zona = ", ".join(nombres_partidos)

# ---------------------------------------------------------
# SELECCIÓN AUTOMÁTICA DE LA ZONA UTM
# ---------------------------------------------------------

# Obtenemos los límites geográficos de toda la zona.
minx, miny, maxx, maxy = partidos_estudio.total_bounds

# Calculamos el centro aproximado de esos límites.
longitud_centro = (minx + maxx) / 2
latitud_centro = (miny + maxy) / 2

# Determinamos la zona UTM a partir de la longitud.
zona_utm_numero = int(
    (longitud_centro + 180) // 6
) + 1

# Seleccionamos el código EPSG según el hemisferio.
if latitud_centro < 0:
    codigo_epsg = 32700 + zona_utm_numero
else:
    codigo_epsg = 32600 + zona_utm_numero

crs_destino = f"EPSG:{codigo_epsg}"

print("\nSistema UTM seleccionado automáticamente:")
print(
    "Centro aproximado:",
    round(longitud_centro, 4),
    round(latitud_centro, 4)
)
print("Zona UTM:", zona_utm_numero)
print("CRS:", crs_destino)

# ---------------------------------------------------------
# DEFINICIÓN DE LA ZONA DE ESTUDIO
# ---------------------------------------------------------

# La zona de estudio está formada por las geometrías
# completas de los partidos seleccionados.

zona_gdf = partidos_estudio.copy()

print("\nNueva zona de estudio:")
print(zona_gdf[["nam", "geometry"]])

# Reproyectamos los partidos seleccionados
# a la zona UTM calculada automáticamente.
zona_utm = zona_gdf.to_crs(crs_destino)

# Calculamos la superficie completa de cada partido.
zona_utm["area_ha"] = zona_utm.geometry.area / 10000

print("\nSuperficie de los partidos:")
print(
    zona_utm[
        ["nam", "area_ha"]
    ].to_string(index=False)
)

# Calculamos la superficie total de la zona de estudio.
area_region_directa_ha = zona_utm["area_ha"].sum()

print(
    f"\nSuperficie total de {nombre_zona}:",
    round(area_region_directa_ha, 2),
    "ha"
)

# En esta versión no necesitamos realizar una intersección
# con un polígono externo, porque trabajamos directamente
# con las geometrías completas de los partidos seleccionados.
partidos_zona = zona_gdf.copy()

print("\nPartidos incluidos en el análisis:")
print(partidos_zona["nam"].tolist())

# ---------------------------------------------------------
# RASTER DE CULTIVOS - INTA
# ---------------------------------------------------------

cultivos = {
    10: "Maíz",
    11: "Soja",
    12: "Girasol",
    13: "Poroto",
    14: "Caña de azúcar",
    15: "Algodón",
    16: "Maní",
    17: "Arroz",
    18: "Sorgo",
    19: "Girasol-CV",
    21: "Barbecho",
    22: "No agrícola",
    26: "Papa",
    28: "Verdeo de Sorgo",
    30: "Tabaco",
    31: "Máscara",
    255: "Sin datos"
}

# Clases consideradas agrícolas para el cálculo
# de superficie productiva.
clases_agricolas = [
    "Maíz",
    "Soja",
    "Girasol",
    "Poroto",
    "Caña de azúcar",
    "Algodón",
    "Maní",
    "Arroz",
    "Sorgo",
    "Girasol-CV",
    "Barbecho",
    "Papa",
    "Verdeo de Sorgo",
    "Tabaco"
]

colores_cultivos = {
    "Maíz": "gold",
    "Soja": "green",
    "Girasol": "orange",
    "Poroto": "brown",
    "Caña de azúcar": "limegreen",
    "Algodón": "pink",
    "Maní": "sandybrown",
    "Arroz": "royalblue",
    "Sorgo": "purple",
    "Girasol-CV": "darkorange",
    "Barbecho": "tan",
    "No agrícola": "lightgray",
    "Sin datos": "white",
    "Papa": "red",
    "Verdeo de Sorgo": "yellowgreen",
    "Tabaco": "teal",
    "Máscara": "black",
}

# ---------------------------------------------------------
# RECORTE Y REPROYECCIÓN DEL RASTER
# ---------------------------------------------------------

with rasterio.open(ruta_raster) as mapa:

    # Recortamos el raster nacional utilizando las geometrías
    # completas de los partidos seleccionados.
    recorte, transformacion_recorte = mask(
    mapa,
    zona_gdf.geometry,
    crop=True
)

    print("\nRaster original:")
    print("CRS:", mapa.crs)

    print(f"\nRecorte de {nombre_zona}:")
    print("Forma:", recorte.shape)

    # Sistema de coordenadas métrico.

    alto = recorte.shape[1]
    ancho = recorte.shape[2]

    # Calculamos los límites del pequeño raster recortado.
    limites = rasterio.transform.array_bounds(
        alto,
        ancho,
        transformacion_recorte
    )

    # Calculamos cómo será la grilla reproyectada a UTM.
    transformacion_utm, ancho_utm, alto_utm = calculate_default_transform(
        mapa.crs,
        crs_destino,
        ancho,
        alto,
        *limites
    )

    # Creamos el array que recibirá el raster reproyectado.
    recorte_utm = np.empty(
        (alto_utm, ancho_utm),
        dtype=recorte.dtype
    )

    # Reproyectamos el raster recortado a UTM.
    reproject(
        source=recorte[0],
        destination=recorte_utm,
        src_transform=transformacion_recorte,
        src_crs=mapa.crs,
        dst_transform=transformacion_utm,
        dst_crs=crs_destino,
        resampling=Resampling.nearest
    )

    print("\nRaster reproyectado:")
    print("CRS:", crs_destino)
    print("Forma:", recorte_utm.shape)

    print(
        "Resolución:",
        transformacion_utm.a,
        "x",
        abs(transformacion_utm.e),
        "metros"
    )

# ---------------------------------------------------------
# PARTIDOS EN EL MISMO CRS QUE EL RASTER
# ---------------------------------------------------------

partidos_utm = partidos_zona.to_crs(crs_destino)


# ---------------------------------------------------------
# ESTADÍSTICAS DE CULTIVOS POR PARTIDO
# ---------------------------------------------------------

resultados = []

area_pixel_m2 = (
    transformacion_utm.a *
    abs(transformacion_utm.e)
)

area_pixel_ha = area_pixel_m2 / 10000

print("\nÁrea por píxel:")
print(area_pixel_ha, "ha")


with MemoryFile() as memoria:

    with memoria.open(
        driver="GTiff",
        height=alto_utm,
        width=ancho_utm,
        count=1,
        dtype=recorte_utm.dtype,
        crs=crs_destino,
        transform=transformacion_utm
    ) as raster_utm:

        raster_utm.write(recorte_utm, 1)

        for _, fila in partidos_utm.iterrows():

            nombre_partido = fila["nam"]

            recorte_partido, _ = mask(
                raster_utm,
                [fila.geometry],
                crop=True
            )

            datos = recorte_partido[0]

            valores, cantidades = np.unique(
                datos,
                return_counts=True
            )
            
            for valor, cantidad in zip(
                valores,
                cantidades
            ):

                if valor != 0:

                    nombre_cultivo = cultivos.get(
                        valor,
                         f"Clase {valor}"
                    )

                    hectareas = (
                        cantidad * area_pixel_ha
                    )

                    resultados.append({
                        "Partido": nombre_partido,
                        "Cultivo": nombre_cultivo,
                        "Pixeles": cantidad,
                        "Hectareas": round(hectareas, 2)
                    })

df = pd.DataFrame(resultados)

print("\nCultivos por partido:")
print(df)

# ---------------------------------------------------------
# TABLA RESUMEN
# ---------------------------------------------------------

tabla_resumen = df.pivot_table(
    index="Partido",
    columns="Cultivo",
    values="Hectareas",
    aggfunc="sum",
    fill_value=0
)

tabla_resumen["Total clasificado"] = tabla_resumen.sum(axis=1)

# Seleccionamos únicamente las clases agrícolas
# que realmente están presentes en esta zona.
clases_agricolas_presentes = [
    clase
    for clase in clases_agricolas
    if clase in tabla_resumen.columns
]

# Sumamos exclusivamente las coberturas agrícolas.
tabla_resumen["Area agricola"] = (
    tabla_resumen[clases_agricolas_presentes]
    .sum(axis=1)
)

# ---------------------------------------------------------
# SUPERFICIE GEOMÉTRICA POR PARTIDO
# ---------------------------------------------------------

areas_partidos = partidos_utm.copy()

areas_partidos["Area_total_ha"] = (
    areas_partidos.geometry.area / 10000
)

areas_partidos = areas_partidos.set_index("nam")

# ---------------------------------------------------------
# VALIDACIÓN DE SUPERFICIE
# ---------------------------------------------------------

area_suma_partidos_ha = (
    areas_partidos["Area_total_ha"].sum()
)

print("\nVALIDACIÓN DE SUPERFICIE")

print(
    "Área total de la zona de estudio:",
    round(area_region_directa_ha, 2),
    "ha"
)

print(
    "Suma de las áreas por partido:",
    round(area_suma_partidos_ha, 2),
    "ha"
)

print(
    "Diferencia:",
    round(
        area_suma_partidos_ha - area_region_directa_ha,
        2
    ),
    "ha"
)

# Agregamos la superficie total de cada partido.
tabla_resumen["Area total"] = (
    areas_partidos["Area_total_ha"]
)

# Superficie del partido para la cual el raster
# contiene información clasificada.
sin_datos = tabla_resumen.get(
    "Sin datos",
    pd.Series(0, index=tabla_resumen.index)
)

mascara = tabla_resumen.get(
    "Máscara",
    pd.Series(0, index=tabla_resumen.index)
)

tabla_resumen["Area valida"] = (
    tabla_resumen["Area total"]
    - sin_datos
    - mascara
)

tabla_resumen["Agricola sobre area valida (%)"] = (
    tabla_resumen["Area agricola"]
    / tabla_resumen["Area valida"]
    * 100
)

# Calculamos qué porcentaje del partido corresponde
# a las clases agrícolas identificadas.
tabla_resumen["Agricola (%)"] = (
    tabla_resumen["Area agricola"]
    / tabla_resumen["Area total"]
    * 100
)

soja = tabla_resumen.get(
    "Soja",
    pd.Series(0, index=tabla_resumen.index)
)

maiz = tabla_resumen.get(
    "Maíz",
    pd.Series(0, index=tabla_resumen.index)
)

tabla_resumen["Soja (%)"] = (
    soja
    / tabla_resumen["Area total"]
    * 100
)

tabla_resumen["Maíz (%)"] = (
    maiz
    / tabla_resumen["Area total"]
    * 100
)

tabla_resumen = tabla_resumen.round(2)

print("\nTABLA FINAL:")
print(tabla_resumen)

# ---------------------------------------------------------
# GRÁFICO COMPARATIVO POR PARTIDO
# ---------------------------------------------------------

# Columnas calculadas que no representan clases del raster.
columnas_indicadores = [
    "Total clasificado",
    "Area agricola",
    "Area total",
    "Area valida",
    "Agricola sobre area valida (%)",
    "Agricola (%)",
    "Soja (%)",
    "Maíz (%)"
]

# Identificamos automáticamente las clases presentes.
clases_presentes = [
    columna
    for columna in tabla_resumen.columns
    if columna not in columnas_indicadores
]

# Calculamos el porcentaje ocupado por cada clase.
comparacion = (
    tabla_resumen[clases_presentes]
    .div(tabla_resumen["Area total"], axis=0)
    * 100
)

# Conservamos solamente las clases que superan
# el umbral en al menos uno de los partidos.
clases_visibles = [
    clase
    for clase in clases_presentes
    if comparacion[clase].max() >= umbral_visualizacion
]

comparacion = comparacion[clases_visibles].round(2)

print("\nClases incluidas en los gráficos:")
print(clases_visibles)

print("\nCOMPARACIÓN PORCENTUAL:")
print(comparacion)

ax = comparacion.plot(
    kind="bar",
    stacked=True,
    figsize=(10, 6)
)

ax.set_title(
    "Composición de la cobertura por partido\n"
    f"{nombre_zona} | {periodo_analisis}"
)

ax.set_xlabel("Partido")
ax.set_ylabel("Porcentaje de la superficie total (%)")
ax.set_ylim(0, 100)

ax.tick_params(
    axis="x",
    rotation=0
)

ax.legend(
    title="Cobertura"
)

plt.tight_layout()

plt.savefig(
    os.path.join(
        carpeta_resultados,
        "comparacion_cobertura_partidos.png"
    ),
    dpi=300,
    bbox_inches="tight"
)

plt.close()

print("\nGráfico comparativo guardado correctamente.")

# ---------------------------------------------------------
# GRÁFICO COMPARATIVO DE SUPERFICIE ABSOLUTA
# ---------------------------------------------------------

# Seleccionamos las principales coberturas para comparar
# su superficie real en hectáreas entre los partidos.

comparacion_ha = tabla_resumen[
    clases_visibles
].copy()

ax = comparacion_ha.plot(
    kind="bar",
    figsize=(10, 6)
)

ax.set_title(
    "Superficie de cobertura por partido\n"
    f"{nombre_zona} | {periodo_analisis}"
)

ax.set_xlabel("Partido")
ax.set_ylabel("Superficie (ha)")

ax.tick_params(
    axis="x",
    rotation=0
)

ax.legend(
    title="Cobertura"
)

plt.tight_layout()

plt.savefig(
    os.path.join(
        carpeta_resultados,
        "comparacion_superficie_partidos.png"
    ),
    dpi=300,
    bbox_inches="tight"
)

plt.close()

print("\nGráfico de superficie absoluta guardado correctamente.")

# RESUMEN GENERAL DE LA ZONA DE ESTUDIO

# Superficie total de la región según las geometrías vectoriales.
area_region_ha = area_region_directa_ha

# Sumamos las hectáreas de cada cobertura
# en toda la zona de estudio.
resumen_region = df.groupby("Cultivo")["Hectareas"].sum()

# Calculamos qué porcentaje de la región representa cada cobertura.
porcentajes_region = (
    resumen_region / area_region_ha * 100
)

# Creamos una tabla resumen.
resumen_final = pd.DataFrame({
    "Hectareas": resumen_region,
    "Porcentaje_region": porcentajes_region
})

resumen_final = resumen_final.round(2)

print("\nRESUMEN DE LA ZONA DE ESTUDIO:")
print("Superficie total:", round(area_region_ha, 2), "ha")

print("\nCobertura:")
print(resumen_final)

# ---------------------------------------------------------
# EXPORTACIÓN DE RESULTADOS
# ---------------------------------------------------------

df.to_csv(
    os.path.join(
        carpeta_resultados,
        "cultivos_por_partido.csv"
    ),
    index=False
)

tabla_resumen.to_csv(
    os.path.join(
        carpeta_resultados,
        "resumen_por_partido.csv"
    )
)

resumen_final.to_csv(
    os.path.join(
        carpeta_resultados,
        "resumen_zona_estudio.csv"
    )
)

# ---------------------------------------------------------
# MAPA DE COBERTURA AGRÍCOLA
# ---------------------------------------------------------

# Seleccionamos solamente las clases presentes
# que queremos mostrar en el mapa.
# Excluimos "Sin datos" y "Máscara" de la visualización.
clases_mapa = {
    codigo: nombre
    for codigo, nombre in cultivos.items()
    if nombre in clases_visibles
    and nombre not in ["Sin datos", "Máscara"]
}

print("\nClases incluidas en el mapa:")
print(clases_mapa)

# Creamos una copia del raster para visualizar.
datos_mapa = recorte_utm.astype(float)

# Los valores que no queremos mostrar se convierten en NaN.
datos_mapa[
    ~np.isin(datos_mapa, list(clases_mapa.keys()))
] = np.nan

mapa_clases = np.full(
    datos_mapa.shape,
    np.nan
)

# Convertimos automáticamente los códigos originales
# del raster en índices consecutivos.
for indice, codigo in enumerate(clases_mapa.keys()):
    mapa_clases[datos_mapa == codigo] = indice

fig, ax = plt.subplots(
    figsize=(10, 8)
)

# Obtenemos automáticamente el color correspondiente
# a cada clase presente en el mapa.
colores_mapa = [
    colores_cultivos[nombre]
    for nombre in clases_mapa.values()
]

cmap = ListedColormap(
    colores_mapa
)

limites_utm = rasterio.transform.array_bounds(
    alto_utm,
    ancho_utm,
    transformacion_utm
)

ax.imshow(
    mapa_clases,
    cmap=cmap,
    vmin=-0.5,
    vmax=len(clases_mapa) - 0.5,
    extent=[
        limites_utm[0],
        limites_utm[2],
        limites_utm[1],
        limites_utm[3]
    ],
    origin="upper",
    interpolation="nearest"
)

partidos_utm.boundary.plot(
    ax=ax,
    color="black",
    linewidth=1.5
)

for _, fila in partidos_utm.iterrows():

    centro = fila.geometry.centroid

    ax.text(
    centro.x,
    centro.y,
    fila["nam"],
    ha="center",
    va="center",
    fontsize=10,
    fontweight="bold",
    bbox=dict(
        facecolor="white",
        alpha=0.7,
        edgecolor="none",
        pad=2
    )
)

# Creamos automáticamente la leyenda a partir
# de las clases presentes en el mapa.
leyenda = [
    Patch(
        facecolor=colores_cultivos[nombre],
        label=nombre
    )
    for nombre in clases_mapa.values()
]

ax.legend(
    handles=leyenda,
    title="Cobertura",
    loc="lower left",
    bbox_to_anchor=(0.01, 0.10),
    frameon=True
)

ax.set_title(
    "Cobertura agrícola por partido\n"
    f"{nombre_zona} | {periodo_analisis}",
    fontsize=14
)

ax.text(
    0.01,
    0.02,
    f"Superficie analizada: {area_region_directa_ha:,.2f} ha\n"
    "Fuente de cobertura: INTA — Mapa Nacional de Cultivos\n"
    "Límites administrativos: IGN",
    transform=ax.transAxes,
    fontsize=8,
    verticalalignment="bottom"
)

ax.set_xlabel("Este UTM (m)")
ax.set_ylabel("Norte UTM (m)")

ax.set_aspect("equal")

plt.tight_layout()

plt.savefig(
    os.path.join(
        carpeta_resultados,
        "mapa_cobertura_partidos.png"
    ),
    dpi=300,
    bbox_inches="tight"
)

plt.close()

print("\nMapa guardado correctamente.")

partidos_estudio.to_file(
    "mapas/vector/partidos_estudio.geojson",
    driver="GeoJSON"
)

print("GeoJSON de los partidos de estudio guardado.")