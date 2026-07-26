import os

import rasterio
import geopandas as gpd
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from shapely.geometry import Polygon
from rasterio.mask import mask
from rasterio.warp import calculate_default_transform, reproject, Resampling
from rasterio.io import MemoryFile
from matplotlib.patches import Patch
from matplotlib.colors import ListedColormap


os.environ["OGR_GEOJSON_MAX_OBJ_SIZE"] = "0"


# ---------------------------------------------------------
# ZONA DE ESTUDIO
# ---------------------------------------------------------

vertices = [
    (-61.084417, -33.919444),
    (-60.708500, -34.190694),
    (-60.606278, -33.947222)
]

crs_destino = "EPSG:32720"

zona_estudio = Polygon(vertices)


# ---------------------------------------------------------
# DATOS VECTORIALES - IGN
# ---------------------------------------------------------

ruta_departamentos = "mapas/vector/departamento.geojson"

departamentos = gpd.read_file(ruta_departamentos)

departamentos_intersectados = departamentos[
    departamentos.intersects(zona_estudio)
].copy()


# ---------------------------------------------------------
# INTERSECCIÓN ENTRE PARTIDOS Y ZONA DE ESTUDIO
# ---------------------------------------------------------

# Convertimos nuestra zona de estudio en un GeoDataFrame.
zona_gdf = gpd.GeoDataFrame(
    {"zona": ["Región de estudio 001"]},
    geometry=[zona_estudio],
    crs="EPSG:4326"
)

# Reproyectamos la Región 001 directamente a UTM
# para calcular su superficie en metros cuadrados.
zona_utm = zona_gdf.to_crs(crs_destino)

area_region_directa_ha = (
    zona_utm.geometry.area.iloc[0] / 10000
)

print(
    "\nÁrea directa de la Región 001:",
    round(area_region_directa_ha, 2),
    "ha"
)

# Recortamos los partidos utilizando nuestra zona de estudio.
# El resultado contiene solamente la parte de Rojas,
# Pergamino y Colón que cae dentro del triángulo.
partidos_zona = gpd.overlay(
    departamentos_intersectados,
    zona_gdf,
    how="intersection"
)

print("\nPartidos dentro de la zona:")
print(partidos_zona["nam"].tolist())

# ---------------------------------------------------------
# RASTER DE CULTIVOS - INTA
# ---------------------------------------------------------

ruta_raster = "mapas/MNC_verano-2024.tif"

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

# ---------------------------------------------------------
# RECORTE Y REPROYECCIÓN DEL RASTER
# ---------------------------------------------------------

with rasterio.open(ruta_raster) as mapa:

    # Primero recortamos el raster nacional utilizando
    # solamente nuestra Región de Estudio 001.
    recorte, transformacion_recorte = mask(
        mapa,
        [zona_estudio],
        crop=True
    )

    print("\nRaster original:")
    print("CRS:", mapa.crs)

    print("\nRecorte de la Región 001:")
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

    # Reproyectamos solamente nuestra región.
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

                if valor not in [0, 255]:

                    nombre_cultivo = cultivos.get(
                        valor,
                        "Desconocido"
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
    "Área directa del polígono:",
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

tabla_resumen["Area total"] = (
    areas_partidos["Area_total_ha"]
)

tabla_resumen["Soja (%)"] = (
    tabla_resumen["Soja"]
    / tabla_resumen["Area total"]
    * 100
)

tabla_resumen["Maíz (%)"] = (
    tabla_resumen["Maíz"]
    / tabla_resumen["Area total"]
    * 100
)

tabla_resumen = tabla_resumen.round(2)

print("\nTABLA FINAL:")
print(tabla_resumen)

# ---------------------------------------------------------
# RESUMEN GENERAL DE LA REGIÓN 001
# ---------------------------------------------------------

# Superficie total de la región según las geometrías vectoriales.
area_region_ha = area_region_directa_ha

# Sumamos las hectáreas de cada cobertura en los tres partidos.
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

print("\nRESUMEN REGIÓN 001:")
print("Superficie total:", round(area_region_ha, 2), "ha")

print("\nCobertura:")
print(resumen_final)

# ---------------------------------------------------------
# EXPORTACIÓN DE RESULTADOS
# ---------------------------------------------------------

df.to_csv(
    "resultados/cultivos_por_partido.csv",
    index=False
)

tabla_resumen.to_csv(
    "resultados/resumen_por_partido.csv"
)

resumen_final.to_csv(
    "resultados/resumen_region_001.csv"
)

print("\nResultados CSV guardados correctamente.")

# ---------------------------------------------------------
# MAPA DE COBERTURA AGRÍCOLA
# ---------------------------------------------------------

# Seleccionamos solamente las clases presentes
# que queremos mostrar.
clases_mapa = {
    10: "Maíz",
    11: "Soja",
    18: "Sorgo",
    22: "No agrícola"
}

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

mapa_clases[datos_mapa == 10] = 0
mapa_clases[datos_mapa == 11] = 1
mapa_clases[datos_mapa == 18] = 2
mapa_clases[datos_mapa == 22] = 3

fig, ax = plt.subplots(
    figsize=(10, 8)
)

cmap = ListedColormap([
    "gold",
    "green",
    "purple",
    "lightgray"
])

limites_utm = rasterio.transform.array_bounds(
    alto_utm,
    ancho_utm,
    transformacion_utm
)

ax.imshow(
    mapa_clases,
    cmap=cmap,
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

leyenda = [
    Patch(facecolor="gold", label="Maíz"),
    Patch(facecolor="green", label="Soja"),
    Patch(facecolor="purple", label="Sorgo"),
    Patch(facecolor="lightgray", label="No agrícola")
]

ax.legend(
    handles=leyenda,
    title="Cobertura",
    loc="lower left",
    bbox_to_anchor=(0.01, 0.10),
    frameon=True
)

ax.set_title(
    "Cobertura agrícola — Región de Estudio 001\n"
    "Rojas, Pergamino y Colón | Verano 2024",
    fontsize=14
)

ax.text(
    0.01,
    0.02,
    "Superficie analizada: 61.132,75 ha\n"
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
    "resultados/mapa_region_001.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close()

print("\nMapa guardado correctamente.")

