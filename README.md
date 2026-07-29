# Análisis de cobertura agrícola con Python

## Descripción

Este proyecto desarrolla una herramienta reproducible de análisis geoespacial en Python para estudiar y comparar la cobertura agrícola de partidos de Argentina utilizando datos del **Mapa Nacional de Cultivos (MNC) del INTA** y límites administrativos del **Instituto Geográfico Nacional (IGN)**.

El usuario puede seleccionar los partidos que desea analizar y el programa realiza el procesamiento geoespacial necesario para:

- identificar las geometrías administrativas;
- construir la zona de estudio;
- recortar el raster de cultivos;
- seleccionar automáticamente una proyección UTM adecuada;
- reproyectar los datos a coordenadas métricas;
- calcular superficies en hectáreas;
- identificar las coberturas presentes;
- comparar partidos;
- generar tablas, gráficos y cartografía.

El proyecto fue desarrollado como parte de un proceso de aprendizaje de **Python, GIS y teledetección**, aplicando estas herramientas a datos reales del territorio argentino.

---

## Objetivo

El objetivo es construir un flujo reutilizable de análisis territorial que permita estudiar y comparar la composición de la cobertura agrícola entre diferentes partidos.

En particular, el proyecto permite:

- seleccionar dinámicamente los partidos de interés;
- integrar información raster y vectorial;
- seleccionar automáticamente una zona UTM según la ubicación de la región;
- reproyectar datos geográficos a coordenadas métricas;
- identificar las clases de cobertura presentes;
- estimar superficies en hectáreas;
- distinguir superficie agrícola, no agrícola y áreas sin datos;
- calcular indicadores relativos a la superficie total y al área válida;
- comparar coberturas en términos absolutos y porcentuales;
- generar automáticamente archivos CSV, gráficos y mapas.

---

## Fuentes de datos

### Mapa Nacional de Cultivos — INTA

Se utiliza el **Mapa Nacional de Cultivos correspondiente al verano 2024** como fuente raster de clasificación de coberturas.

El raster original se encuentra en **EPSG:4326**, sistema de coordenadas geográficas basado en longitud y latitud.

Las clases temáticas utilizadas por el programa se interpretan a partir del archivo de estilo QML asociado al producto.

### Límites administrativos — IGN

Se utiliza una capa vectorial de departamentos y partidos publicada por el **Instituto Geográfico Nacional (IGN)**.

Esta información permite seleccionar las unidades administrativas de interés y utilizar sus geometrías completas como límites espaciales del análisis.

---

## Selección de la zona de estudio

La zona de estudio se configura mediante una lista de partidos al comienzo del script.

Por ejemplo:

```python
partidos_objetivo = [
    "Partido de General Villegas",
    "Partido de Pehuajó",
    "Partido de Trenque Lauquen"
]
```

El programa identifica estas unidades dentro de la capa administrativa del IGN y utiliza sus geometrías completas para construir la zona de análisis.

Esto permite reutilizar el mismo flujo de procesamiento para diferentes regiones sin modificar la lógica principal del programa.

---

## Metodología

### 1. Selección de los partidos

La capa administrativa del IGN se carga mediante GeoPandas.

Los partidos definidos en `partidos_objetivo` son seleccionados utilizando su denominación administrativa.

A partir de sus geometrías se construye la zona completa de estudio.

### 2. Selección automática de la proyección UTM

Los datos originales se encuentran en EPSG:4326, donde las coordenadas están expresadas en grados.

Para calcular superficies es necesario trabajar con coordenadas métricas.

El programa obtiene los límites geográficos de la zona seleccionada, calcula su centro aproximado y determina automáticamente la zona UTM correspondiente según su longitud y hemisferio.

Por ejemplo, para General Villegas, Pehuajó y Trenque Lauquen:

```text
Centro aproximado: -62.4110, -35.4736
Zona UTM: 20
CRS: EPSG:32720
```

De esta manera, la proyección utilizada se adapta automáticamente a la ubicación de la zona analizada.

### 3. Recorte del raster

El Mapa Nacional de Cultivos cubre una extensión mucho mayor que la región necesaria para cada análisis.

Mediante Rasterio se utilizan las geometrías de los partidos seleccionados como máscara para recortar el raster y conservar la información correspondiente a la zona de estudio.

### 4. Reproyección

El raster recortado se reproyecta desde EPSG:4326 hacia la zona UTM seleccionada automáticamente.

Esto permite trabajar con una resolución expresada en metros y calcular superficies.

### 5. Cálculo de superficie por píxel

A partir de la resolución espacial del raster reproyectado se calcula la superficie correspondiente a cada píxel:

```text
superficie del píxel = resolución X × resolución Y
```

La superficie obtenida en metros cuadrados se convierte posteriormente a hectáreas.

De esta manera, la cantidad de píxeles pertenecientes a cada clase puede transformarse en una estimación de superficie.

### 6. Análisis por partido

Cada partido se utiliza como máscara sobre el raster reproyectado.

Para cada unidad administrativa se calcula:

- cantidad de píxeles por clase;
- superficie por cobertura;
- superficie agrícola;
- superficie total;
- superficie válida;
- porcentaje agrícola;
- porcentaje agrícola sobre superficie válida;
- participación de las principales coberturas.

### 7. Validación de superficies

Como control interno, el programa compara:

1. la superficie total calculada directamente a partir de las geometrías de los partidos;
2. la suma de las superficies individuales utilizadas posteriormente en el análisis.

En las pruebas realizadas ambas mediciones coinciden, permitiendo comprobar la consistencia geométrica del procesamiento.

---

## Interpretación de las clases

Las clases del raster se interpretan utilizando la información del archivo QML asociado al Mapa Nacional de Cultivos.

| Código | Clase |
|---:|---|
| 10 | Maíz |
| 11 | Soja |
| 12 | Girasol |
| 13 | Poroto |
| 14 | Caña de azúcar |
| 15 | Algodón |
| 16 | Maní |
| 17 | Arroz |
| 18 | Sorgo |
| 19 | Girasol-CV |
| 21 | Barbecho |
| 22 | No agrícola |
| 26 | Papa |
| 28 | Verdeo de Sorgo |
| 30 | Tabaco |
| 31 | Máscara |
| 255 | Sin datos* |

El valor `255` es representado con transparencia total en el archivo QML. Dentro del análisis se utiliza la denominación `Sin datos` para diferenciarlo de las coberturas temáticas.

Los códigos presentes en el raster que no poseen una interpretación definida en la tabla utilizada se conservan mediante una etiqueta genérica que mantiene su valor original.

Por ejemplo:

```text
Clase 20
```

Esto permite conservar la información encontrada en el raster sin asignar una interpretación temática que no esté respaldada por los metadatos disponibles.

---

## Definición de superficie agrícola

El programa utiliza una lista explícita de clases consideradas agrícolas.

Esto evita asumir que cualquier clase diferente de `No agrícola` o `Sin datos` debe considerarse automáticamente superficie agrícola.

Entre las clases consideradas se encuentran:

- Maíz
- Soja
- Girasol
- Poroto
- Caña de azúcar
- Algodón
- Maní
- Arroz
- Sorgo
- Girasol-CV
- Barbecho
- Papa
- Verdeo de Sorgo
- Tabaco

La inclusión de barbecho implica que el indicador debe interpretarse como una aproximación a **superficie de uso o cobertura agrícola**, y no estrictamente como superficie con un cultivo creciendo en el momento de observación.

---

## Selección dinámica de clases

Las coberturas presentes pueden variar considerablemente entre regiones.

Por esta razón, los gráficos y mapas no utilizan una lista fija de cultivos.

El programa identifica automáticamente las clases presentes y utiliza un umbral mínimo de superficie para decidir cuáles incluir en las visualizaciones.

Esto permite que, por ejemplo, una región donde el maní tenga una presencia relevante lo incorpore automáticamente a los gráficos sin modificar el código.

---

## Productos generados

El programa genera automáticamente:

- `cultivos_por_partido.csv`: superficie detallada por partido y cobertura;
- `resumen_por_partido.csv`: indicadores comparativos por partido;
- `resumen_zona_estudio.csv`: resumen agregado de la región;
- `comparacion_cobertura_partidos.png`: comparación porcentual de coberturas;
- `comparacion_superficie_partidos.png`: comparación de superficies absolutas;
- `mapa_cobertura_partidos.png`: distribución espacial de las principales coberturas.

Los resultados se almacenan en la carpeta:

```text
resultados_partidos/
```

---

## Caso de prueba: oeste de Buenos Aires

Como prueba de reutilización de la herramienta se analizaron:

- General Villegas;
- Pehuajó;
- Trenque Lauquen.

La superficie administrativa conjunta calculada fue de aproximadamente:

**1.723.989 ha**

La validación geométrica produjo:

```text
Área total de la zona de estudio: 1723989.17 ha
Suma de las áreas por partido:    1723989.17 ha
Diferencia:                       0.0 ha
```

### Principales resultados

| Partido | Soja | Maíz | Girasol | No agrícola | Sin datos |
|---|---:|---:|---:|---:|---:|
| General Villegas | 34,39 % | 23,26 % | 1,37 % | 36,35 % | 3,22 % |
| Pehuajó | 27,76 % | 20,45 % | 1,45 % | 40,49 % | 9,74 % |
| Trenque Lauquen | 23,32 % | 27,33 % | 4,56 % | 32,56 % | 12,17 % |

El análisis permite observar diferencias importantes en la composición territorial.

General Villegas presenta una mayor participación relativa de soja y también una presencia detectable de maní.

En Trenque Lauquen, el maíz supera porcentualmente a la soja y el girasol adquiere una participación considerablemente mayor que en otras regiones analizadas.

Estos resultados muestran la utilidad de la herramienta para explorar cómo cambia la composición de las coberturas agrícolas entre distintas zonas productivas.

Los porcentajes deben interpretarse dentro del contexto del producto utilizado y no representan por sí mismos aptitud agrícola permanente del territorio.

---

## Visualizaciones

El programa genera dos tipos principales de gráficos comparativos.

### Comparación porcentual

Permite comparar la participación relativa de las principales coberturas dentro de cada partido.

### Superficie absoluta

Permite comparar las hectáreas correspondientes a cada cobertura.

Esta segunda visualización es importante porque partidos con porcentajes similares pueden tener superficies absolutas muy diferentes.

### Mapa de cobertura

El mapa representa espacialmente las principales clases detectadas y superpone los límites administrativos y nombres de los partidos.

Las clases utilizadas en el mapa y su leyenda se generan dinámicamente a partir de las coberturas presentes.

![Mapa de cobertura agrícola](resultados_partidos/mapa_cobertura_partidos.png)

---

## Tecnologías utilizadas

El proyecto fue desarrollado en Python utilizando principalmente:

- **Rasterio:** lectura, recorte, transformación y reproyección de raster;
- **GeoPandas:** procesamiento de información vectorial;
- **Shapely:** operaciones geométricas utilizadas indirectamente en el flujo geoespacial;
- **NumPy:** procesamiento de matrices y conteo de píxeles;
- **Pandas:** organización, análisis y exportación de resultados;
- **Matplotlib:** generación de gráficos y cartografía.

### Formatos utilizados

- **GeoTIFF:** información raster;
- **GeoJSON:** límites administrativos;
- **QML:** simbología e interpretación de clases;
- **CSV:** resultados tabulares;
- **PNG:** gráficos y mapas.

---

## Estructura básica del proyecto

```text
analisis-cobertura-agricola-python/
│
├── analisis_partidos.py
├── README.md
├── .gitignore
│
├── mapas/
│   ├── MNC_verano-2024.tif
│   └── vector/
│       └── departamento.geojson
│
└── resultados_partidos/
    ├── cultivos_por_partido.csv
    ├── resumen_por_partido.csv
    ├── resumen_zona_estudio.csv
    ├── comparacion_cobertura_partidos.png
    ├── comparacion_superficie_partidos.png
    └── mapa_cobertura_partidos.png
```

Los archivos geoespaciales originales pueden no incluirse en el repositorio debido a su tamaño.

---

## Limitaciones

El proyecto constituye una herramienta de análisis sobre una clasificación de coberturas previamente generada.

Entre sus principales limitaciones se encuentran:

- no se realiza todavía una clasificación propia a partir de imágenes satelitales;
- los resultados dependen de la metodología y precisión del Mapa Nacional de Cultivos;
- las superficies rasterizadas dependen de la resolución espacial y del proceso de reproyección;
- pueden existir códigos presentes en el raster sin una interpretación temática definida en los metadatos utilizados;
- la presencia de píxeles sin datos debe considerarse al comparar regiones;
- los porcentajes de cobertura describen el producto y período analizado y no representan necesariamente la aptitud productiva permanente del suelo;
- la selección automática de una única zona UTM funciona como aproximación para regiones contenidas espacialmente dentro de una zona adecuada; análisis de extensiones muy grandes pueden requerir otra estrategia de proyección.

---

## Próximos pasos

La siguiente etapa del proyecto apunta a incorporar la **dimensión temporal** al análisis.

Entre las líneas de trabajo previstas se encuentran:

- comparación entre campañas agrícolas;
- comparación entre mapas de invierno y verano;
- detección de cambios de cobertura por partido;
- análisis de rotaciones y evolución territorial;
- incorporación de imágenes Sentinel-2;
- cálculo de índices espectrales como NDVI;
- análisis de series temporales;
- integración con Google Earth Engine;
- exploración de métodos propios de clasificación de coberturas.

La evolución buscada para el proyecto es avanzar desde el análisis de mapas de cobertura ya clasificados hacia el procesamiento e interpretación directa de información de teledetección óptica.

---

## Datos necesarios

Para ejecutar el análisis se requieren:

- Mapa Nacional de Cultivos del INTA;
- capa vectorial de departamentos/partidos del IGN.

Los archivos utilizados en el ejemplo deben ubicarse siguiendo aproximadamente esta estructura:

```text
mapas/
├── MNC_verano-2024.tif
└── vector/
    └── departamento.geojson
```

Las rutas pueden modificarse desde la sección de configuración del script.