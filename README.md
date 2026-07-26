# Análisis de cobertura agrícola con Python

## Descripción

Este proyecto desarrolla un flujo de análisis geoespacial en Python para estudiar la cobertura agrícola de una región seleccionada de la provincia de Buenos Aires, Argentina.

El análisis integra información raster del Mapa Nacional de Cultivos del INTA con límites administrativos del Instituto Geográfico Nacional (IGN).

A partir de una región de estudio definida mediante coordenadas geográficas, se realiza el recorte y reproyección de los datos, la integración de información raster y vectorial y el cálculo de superficies correspondientes a distintas coberturas agrícolas.

La región analizada comprende sectores de los partidos de Rojas, Pergamino y Colón.

## Objetivo

El objetivo del proyecto es desarrollar y documentar un flujo reproducible de análisis geoespacial utilizando Python y datos reales del territorio argentino.

En particular, se busca:

- definir una región de estudio mediante coordenadas geográficas;
- integrar información raster y vectorial;
- reproyectar los datos a un sistema de coordenadas métrico;
- identificar las coberturas presentes dentro de la región;
- estimar superficies en hectáreas;
- analizar la distribución de las coberturas por partido;
- generar tablas y mapas como productos finales del análisis.

## Región de estudio

La Región de Estudio 001 fue definida mediante tres vértices expresados en coordenadas geográficas (longitud, latitud):

- A: (-61.084417, -33.919444)
- B: (-60.708500, -34.190694)
- C: (-60.606278, -33.947222)

La región intersecta sectores de tres partidos de la provincia de Buenos Aires:

- Rojas
- Pergamino
- Colón

La superficie de referencia calculada para el polígono es de aproximadamente **61.132,75 hectáreas**.

## Fuentes de datos

### Mapa Nacional de Cultivos — INTA

Se utiliza el Mapa Nacional de Cultivos correspondiente a la campaña de verano 2024 como fuente de información raster sobre las coberturas presentes en la región de estudio.

El raster original se encuentra en el sistema de coordenadas EPSG:4326.

### Límites administrativos — IGN

Se utilizan datos vectoriales de departamentos y partidos publicados por el Instituto Geográfico Nacional (IGN).

Estos datos permiten determinar qué partidos son intersectados por la región de estudio y realizar posteriormente el análisis de las coberturas agrícolas para cada uno de ellos.

## Metodología

El procesamiento se realizó en Python integrando datos raster y vectoriales. El flujo de trabajo se dividió en las siguientes etapas.

### 1. Definición de la región de estudio

A partir de tres coordenadas geográficas se construyó un polígono utilizando Shapely. Este polígono define la Región de Estudio 001 y funciona como límite espacial para el resto del análisis.

La región se definió inicialmente en EPSG:4326, sistema de coordenadas geográficas basado en latitud y longitud.

### 2. Identificación de los partidos

Los límites administrativos del IGN se cargaron mediante GeoPandas.

Se identificaron los partidos que intersectan la región de estudio y posteriormente se realizó una intersección espacial entre ambas geometrías.

De esta manera se obtuvieron únicamente las porciones de Rojas, Pergamino y Colón contenidas dentro de la Región de Estudio 001.

### 3. Recorte del raster

El Mapa Nacional de Cultivos del INTA corresponde a un raster que cubre una región mucho mayor que la necesaria para este análisis.

Mediante Rasterio se utilizó el polígono de estudio como máscara para recortar el raster y conservar únicamente los píxeles correspondientes a la Región de Estudio 001.

### 4. Reproyección a coordenadas UTM

Los datos originales se encuentran en EPSG:4326, donde las coordenadas están expresadas en grados.

Para realizar cálculos de superficie, el raster recortado y las geometrías vectoriales se reproyectaron a **EPSG:32720 (WGS 84 / UTM zona 20S)**.

En este sistema las coordenadas se expresan en metros, lo que permite calcular dimensiones y superficies de manera adecuada para la región estudiada.

El raster reproyectado obtuvo una resolución aproximada de **26,19 × 26,19 metros por píxel**.

### 5. Cálculo de superficie por píxel

A partir de la resolución espacial del raster reproyectado se calculó la superficie correspondiente a cada píxel.

Con una resolución aproximada de 26,19 × 26,19 metros, cada píxel representa aproximadamente 686 m², equivalentes a 0,0686 hectáreas.

Esta relación permite convertir la cantidad de píxeles pertenecientes a cada clase de cobertura en una estimación de superficie expresada en hectáreas.

### 6. Identificación de las coberturas

El Mapa Nacional de Cultivos almacena las coberturas mediante códigos numéricos asociados a distintas clases.

Dentro de la Región de Estudio 001 se identificaron principalmente las siguientes clases:

- 10: Maíz
- 11: Soja
- 18: Sorgo
- 22: No agrícola
- 255: Sin datos

Estos códigos fueron asociados a sus respectivos nombres para facilitar el procesamiento y la interpretación de los resultados.

### 7. Análisis de coberturas por partido

Para analizar la distribución territorial de las coberturas, las geometrías correspondientes a Rojas, Pergamino y Colón fueron utilizadas como máscaras sobre el raster reproyectado.

Para cada partido se contabilizó la cantidad de píxeles correspondiente a cada clase.

Posteriormente, la cantidad de píxeles fue multiplicada por la superficie estimada de cada píxel para obtener la superficie de cada cobertura en hectáreas.

Los valores correspondientes al fondo del raster y a píxeles sin datos fueron excluidos de las estadísticas de cobertura.

### 8. Organización de los resultados

Los resultados obtenidos fueron organizados mediante Pandas.

Se generó una tabla detallada con las siguientes variables:

- partido;
- tipo de cobertura;
- cantidad de píxeles;
- superficie estimada en hectáreas.

A partir de esta información se construyeron tablas resumen para comparar la distribución de las coberturas entre los diferentes partidos y calcular su participación porcentual.

### 9. Validación de superficies

Como control del procesamiento, la superficie de la Región de Estudio 001 fue calculada mediante dos procedimientos.

El área obtenida directamente a partir del polígono original fue de **61.132,75 ha**.

Por otro lado, la suma de las superficies resultantes de la intersección de la región con los tres partidos fue de **61.142,14 ha**.

La diferencia entre ambos procedimientos fue de aproximadamente **9,4 ha**, equivalente a cerca del 0,02 % de la superficie total.

Para los resultados generales del proyecto se adoptó como superficie de referencia el área calculada directamente a partir del polígono original de la Región de Estudio 001.

### 10. Productos generados

El script genera automáticamente los siguientes productos:

- `cultivos_por_partido.csv`: resultados detallados por partido y cobertura;
- `resumen_por_partido.csv`: tabla comparativa de superficies y porcentajes;
- `resumen_region_001.csv`: resumen general de la región estudiada;
- `mapa_region_001.png`: mapa de cobertura agrícola con límites administrativos.

Los archivos se almacenan en la carpeta `resultados/`.

## Resultados

La Región de Estudio 001 posee una superficie de referencia de aproximadamente **61.132,75 ha** y comprende sectores de los partidos de Rojas, Pergamino y Colón.

A partir del procesamiento del Mapa Nacional de Cultivos se obtuvo la siguiente distribución general de coberturas:

| Cobertura | Superficie (ha) | Porcentaje de la región |
|---|---:|---:|
| Soja | 39.603,28 | 64,78 % |
| No agrícola | 10.568,45 | 17,29 % |
| Maíz | 10.354,89 | 16,94 % |
| Sorgo | 56,73 | 0,09 % |

La soja constituye la cobertura predominante dentro de la región analizada, representando aproximadamente dos tercios de su superficie.

El maíz representa cerca del 17 % de la región, mientras que la superficie clasificada como no agrícola posee una participación similar. El sorgo presenta una presencia considerablemente menor dentro de la zona seleccionada.

### Distribución por partido

El análisis también permitió estudiar las coberturas de forma independiente dentro de las porciones de cada partido que intersectan la Región de Estudio 001.

#### Rojas

La porción correspondiente a Rojas presenta una marcada predominancia de soja, con aproximadamente **28.237,65 ha**, seguida por maíz con **7.959,46 ha**.

#### Pergamino

En el sector correspondiente a Pergamino se estimaron aproximadamente **9.274,04 ha de soja** y **1.935,03 ha de maíz**.

#### Colón

En la porción correspondiente a Colón se estimaron aproximadamente **2.091,59 ha de soja** y **460,40 ha de maíz**.

En los tres sectores analizados la soja aparece como la principal cobertura agrícola identificada.

### Mapa de cobertura

El siguiente mapa representa la distribución espacial de las principales coberturas identificadas dentro de la Región de Estudio 001, junto con los límites de los sectores correspondientes a Rojas, Pergamino y Colón.

![Mapa de cobertura agrícola](resultados/mapa_region_001.png)

## Tecnologías utilizadas

El proyecto fue desarrollado en Python utilizando principalmente las siguientes bibliotecas:

- **Rasterio:** lectura, recorte y reproyección de datos raster.
- **GeoPandas:** procesamiento y análisis de información vectorial.
- **Shapely:** creación y manipulación de geometrías.
- **NumPy:** procesamiento de matrices y conteo de valores del raster.
- **Pandas:** organización, resumen y exportación de resultados.
- **Matplotlib:** generación del mapa final.

Los principales formatos geoespaciales utilizados fueron:

- GeoTIFF para la información raster;
- GeoJSON para los límites administrativos;
- CSV para la exportación de resultados tabulares.

## Limitaciones

Este proyecto constituye una primera aproximación al análisis geoespacial de coberturas agrícolas mediante Python.

Entre sus principales limitaciones se encuentran:

- el análisis utiliza una clasificación de coberturas previamente generada por el INTA, por lo que no se realiza una clasificación propia a partir de imágenes satelitales;
- se analiza una única región seleccionada manualmente;
- se utiliza una única campaña del Mapa Nacional de Cultivos;
- las superficies calculadas a partir del raster dependen de su resolución espacial y del proceso de reproyección;
- los resultados representan únicamente las porciones de Rojas, Pergamino y Colón contenidas dentro de la región definida y no la totalidad de dichos partidos.

## Próximos pasos

Como continuación del proyecto se plantea avanzar hacia el procesamiento directo de información de teledetección óptica.

Entre las posibles líneas de trabajo se encuentran:

- incorporación de imágenes Sentinel-2;
- cálculo y análisis de índices espectrales como NDVI;
- comparación temporal de campañas agrícolas;
- automatización de la selección de regiones de estudio;
- incorporación de nuevas fuentes de información territorial;
- desarrollo de métodos propios de análisis y clasificación de coberturas.

