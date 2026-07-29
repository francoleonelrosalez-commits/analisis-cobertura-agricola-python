# Análisis de cultivos con Python, GIS y teledetección

## Descripción

Este proyecto desarrolla y documenta un flujo de análisis geoespacial aplicado
a la cobertura agrícola de Argentina utilizando Python, GIS y datos de
teledetección.

El trabajo comenzó con el análisis del **Mapa Nacional de Cultivos (MNC) del
INTA** y posteriormente evolucionó hacia la integración de imágenes
**Sentinel-2** y el análisis del índice **NDVI**.

El proyecto está organizado en dos etapas:

- **V1 — Análisis territorial de cobertura agrícola:** desarrollo de una
  herramienta reutilizable para seleccionar partidos, procesar el MNC,
  calcular superficies y comparar coberturas agrícolas.

- **V2 — Incorporación de teledetección óptica:** integración del MNC con
  Sentinel-2 para estudiar el comportamiento del NDVI de diferentes cultivos
  y su variación espacial.

El proyecto forma parte de un proceso de aprendizaje aplicado de **Python,
GIS y teledetección**, utilizando datos reales del territorio argentino.

---

# V1 — Análisis territorial de cobertura agrícola

## Objetivo

La primera versión desarrolla un flujo reutilizable que permite seleccionar
diferentes partidos de Argentina y analizar la composición de su cobertura
agrícola utilizando el Mapa Nacional de Cultivos.

El programa permite:

- seleccionar dinámicamente los partidos de interés;
- identificar sus geometrías administrativas;
- construir automáticamente la zona de estudio;
- recortar el raster del MNC;
- seleccionar automáticamente una proyección UTM adecuada;
- reproyectar los datos a coordenadas métricas;
- calcular superficies en hectáreas;
- identificar las coberturas presentes;
- distinguir superficie agrícola, no agrícola y áreas sin datos;
- comparar partidos;
- generar tablas, gráficos y cartografía.

---

## Selección dinámica de la zona de estudio

Los partidos se configuran al comienzo del script:

```python
partidos_objetivo = [
    "Partido de General Villegas",
    "Partido de Pehuajó",
    "Partido de Trenque Lauquen"
]
```

Estos partidos constituyen solamente un ejemplo de aplicación.

La lista puede modificarse para analizar otras unidades administrativas sin
cambiar la lógica principal del programa.

---

## Fuentes de datos V1

### Mapa Nacional de Cultivos — INTA

Se utiliza el **Mapa Nacional de Cultivos correspondiente al verano 2024**
como fuente raster de clasificación de coberturas.

El raster original se encuentra en **EPSG:4326**, sistema de coordenadas
geográficas basado en longitud y latitud.

Las clases temáticas utilizadas por el programa se interpretan a partir del
archivo de estilo QML asociado al producto.

### Límites administrativos — IGN

Se utiliza una capa vectorial de departamentos y partidos publicada por el
**Instituto Geográfico Nacional (IGN)**.

Esta información permite seleccionar las unidades administrativas de interés
y utilizar sus geometrías completas como límites espaciales del análisis.

---

## Metodología V1

### 1. Selección de los partidos

La capa administrativa del IGN se carga mediante GeoPandas.

Los partidos definidos en `partidos_objetivo` son seleccionados utilizando su
denominación administrativa.

A partir de sus geometrías se construye la zona completa de estudio.

### 2. Selección automática de la proyección UTM

Los datos originales se encuentran en EPSG:4326, donde las coordenadas están
expresadas en grados.

Para calcular superficies es necesario trabajar con coordenadas métricas.

El programa obtiene los límites geográficos de la zona seleccionada, calcula
su centro aproximado y determina automáticamente la zona UTM correspondiente
según su longitud y hemisferio.

De esta manera, la proyección utilizada se adapta automáticamente a la
ubicación de la zona analizada.

### 3. Recorte del raster

El Mapa Nacional de Cultivos cubre una extensión mucho mayor que la región
necesaria para cada análisis.

Mediante Rasterio se utilizan las geometrías de los partidos seleccionados
como máscara para recortar el raster y conservar la información
correspondiente a la zona de estudio.

### 4. Reproyección

El raster recortado se reproyecta desde EPSG:4326 hacia la zona UTM
seleccionada automáticamente.

Esto permite trabajar con una resolución expresada en metros y calcular
superficies.

### 5. Cálculo de superficie por píxel

A partir de la resolución espacial del raster reproyectado se calcula la
superficie correspondiente a cada píxel:

```text
superficie del píxel = resolución X × resolución Y
```

La superficie obtenida en metros cuadrados se convierte posteriormente a
hectáreas.

De esta manera, la cantidad de píxeles pertenecientes a cada clase puede
transformarse en una estimación de superficie.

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

1. la superficie total calculada directamente a partir de las geometrías de
   los partidos;
2. la suma de las superficies individuales utilizadas posteriormente en el
   análisis.

Esto permite comprobar la consistencia geométrica del procesamiento.

---

## Interpretación de las clases

Las clases del raster se interpretan utilizando la información del archivo
QML asociado al Mapa Nacional de Cultivos.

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
| 255 | Sin datos |

El valor `255` es representado con transparencia total en el archivo QML.
Dentro del análisis se utiliza la denominación `Sin datos` para diferenciarlo
de las coberturas temáticas.

Los códigos presentes en el raster que no poseen una interpretación definida
se conservan mediante una etiqueta genérica que mantiene su valor original.

Por ejemplo:

```text
Clase 20
```

Esto permite conservar la información encontrada sin asignar una
interpretación temática que no esté respaldada por los metadatos disponibles.

---

## Definición de superficie agrícola

El programa utiliza una lista explícita de clases consideradas agrícolas.

Esto evita asumir que cualquier clase diferente de `No agrícola` o
`Sin datos` debe considerarse automáticamente superficie agrícola.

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

La inclusión de barbecho implica que el indicador debe interpretarse como una
aproximación a **superficie de uso o cobertura agrícola**, y no estrictamente
como superficie con un cultivo creciendo en el momento de observación.

---

## Selección dinámica de clases

Las coberturas presentes pueden variar considerablemente entre regiones.

Por esta razón, los gráficos y mapas no utilizan una lista fija de cultivos.

El programa identifica automáticamente las clases presentes y utiliza un
umbral mínimo de superficie para decidir cuáles incluir en las
visualizaciones.

Esto permite que una región donde, por ejemplo, el maní tenga una presencia
relevante lo incorpore automáticamente a los gráficos sin modificar el código.

---

## Caso de aplicación V1 — Oeste de Buenos Aires

Como prueba de reutilización de la herramienta se analizaron:

- General Villegas;
- Pehuajó;
- Trenque Lauquen.

Estos partidos constituyen un caso de aplicación y no una zona fija del
programa.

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

El análisis permite observar diferencias importantes en la composición
territorial.

General Villegas presenta una mayor participación relativa de soja y también
una presencia detectable de maní.

En Trenque Lauquen, el maíz supera porcentualmente a la soja y el girasol
adquiere una participación considerablemente mayor que en las otras regiones
analizadas.

Estos resultados muestran la utilidad de la herramienta para explorar cómo
cambia la composición de las coberturas agrícolas entre distintas zonas
productivas.

Los porcentajes deben interpretarse dentro del contexto del producto utilizado
y no representan por sí mismos aptitud agrícola permanente del territorio.

---

## Productos generados en V1

La primera versión genera automáticamente:

- `cultivos_por_partido.csv`;
- `resumen_por_partido.csv`;
- `resumen_zona_estudio.csv`;
- `comparacion_cobertura_partidos.png`;
- `comparacion_superficie_partidos.png`;
- `mapa_cobertura_partidos.png`.

Los resultados se almacenan en:

```text
resultados_partidos/
```

### Mapa de cobertura

El mapa representa espacialmente las principales clases detectadas y superpone
los límites administrativos y nombres de los partidos.

![Mapa de cobertura agrícola](resultados_partidos/mapa_cobertura_partidos.png)

---

# V2 — Sentinel-2 y análisis NDVI

## Objetivo

La segunda versión incorpora información de **teledetección óptica** al
análisis.

El objetivo es estudiar qué comportamiento NDVI presentan áreas identificadas
como cultivos por el MNC y analizar cómo varía ese comportamiento
espacialmente.

Para esta etapa se trabajó sobre sectores de:

- Rojas;
- Pergamino;
- Colón.

Se utilizó una observación Sentinel-2 correspondiente al **11 de enero de
2024**.

### Pregunta de análisis

¿Qué comportamiento NDVI presentan los principales cultivos identificados
por el MNC dentro de la zona de estudio en una observación Sentinel-2 del
11 de enero de 2024, y cómo varía ese comportamiento espacialmente entre
Rojas, Pergamino y Colón?

---

## Fuentes de datos V2

### Mapa Nacional de Cultivos — INTA

El MNC proporciona la clasificación temática utilizada para identificar las
áreas correspondientes a diferentes coberturas y cultivos.

Entre las clases utilizadas en V2 se encuentran:

| Código | Clase |
|---:|---|
| 10 | Maíz |
| 11 | Soja |
| 12 | Girasol |
| 18 | Sorgo |
| 22 | No agrícola |
| 255 | Sin datos |

### Sentinel-2

Se utilizó información Sentinel-2 correspondiente al **11/01/2024**.

A partir de la información espectral se obtuvo un raster NDVI utilizado
posteriormente para caracterizar las áreas clasificadas por el MNC.

### Límites administrativos — IGN

Se utilizaron las geometrías correspondientes a:

- Partido de Rojas;
- Partido de Pergamino;
- Partido de Colón.

Estas geometrías permiten realizar posteriormente el análisis territorial del
NDVI.

---

## Preparación espacial de los datos

Antes del análisis estadístico fue necesario asegurar que el MNC y el raster
NDVI fueran espacialmente comparables.

El procesamiento incluyó:

1. selección de la zona de estudio;
2. reproyección a **EPSG:32720 — WGS 84 / UTM zona 20S**;
3. utilización de una resolución espacial de **10 metros**;
4. alineación de extensión, resolución y grilla;
5. comprobación de dimensiones, CRS y transformación espacial.

Los raster utilizados finalmente presentan la misma geometría espacial, lo
que permite comparar sus píxeles posición por posición.

---

## Metodología V2

### 1. Lectura de los raster

Los raster NDVI y MNC se cargan mediante Rasterio.

Para cada uno se obtiene:

- matriz de valores;
- sistema de referencia;
- resolución;
- transformación espacial.

### 2. Validación espacial

Antes de cruzar ambos productos se comprueba que tengan:

- las mismas dimensiones;
- el mismo CRS;
- la misma transformación espacial.

Esta validación es necesaria porque el análisis posterior compara directamente
la posición de los píxeles de ambos raster.

### 3. Identificación de cultivos

Se identifican los códigos presentes en el MNC y se utiliza la leyenda del
producto para interpretar las clases.

El análisis estadístico se concentra principalmente en:

- Maíz;
- Soja;
- Girasol;
- Sorgo.

### 4. Extracción de NDVI por cultivo

Para cada cultivo se construye una máscara booleana sobre el MNC.

La misma posición espacial se utiliza posteriormente para extraer los valores
correspondientes del raster NDVI.

Los valores fuera del intervalo válido `[-1, 1]` son descartados.

### 5. Estadísticas descriptivas

Para cada cultivo se calculan:

- cantidad de píxeles del MNC;
- cantidad de píxeles NDVI válidos;
- media;
- mediana;
- desvío estándar;
- percentil 25;
- percentil 75.

### 6. Comparación de distribuciones

Las distribuciones de Maíz, Soja y Sorgo se representan mediante histogramas
normalizados.

La normalización permite comparar la forma de las distribuciones sin que la
diferente cantidad de píxeles de cada cultivo domine la visualización.

### 7. Clasificación espacial de soja

Los píxeles identificados como soja se clasifican en cuatro rangos de NDVI:

| Clase | Rango NDVI |
|---:|---|
| 1 | NDVI < 0,30 |
| 2 | 0,30 ≤ NDVI < 0,50 |
| 3 | 0,50 ≤ NDVI < 0,65 |
| 4 | NDVI ≥ 0,65 |

La clasificación mantiene la estructura espacial del raster y se exporta como
un nuevo GeoTIFF.

Esto permite visualizar posteriormente en QGIS dónde se encuentran los
diferentes rangos de NDVI dentro de las áreas clasificadas como soja.

### 8. Análisis por partido

Las geometrías de Rojas, Pergamino y Colón se reproyectan a EPSG:32720.

Para cada combinación de partido y cultivo se intersectan tres condiciones:

- pertenecer al partido;
- pertenecer al cultivo;
- disponer de un NDVI válido.

Sobre los píxeles resultantes se calculan estadísticas descriptivas y
superficies aproximadas.

---

## Resultados V2

### NDVI por cultivo

| Cultivo | Píxeles válidos | Media | Mediana | Desvío | P25 | P75 |
|---|---:|---:|---:|---:|---:|---:|
| Maíz | 9.286.987 | 0,5514 | 0,5847 | 0,0966 | 0,5457 | 0,6066 |
| Soja | 34.767.250 | 0,5702 | 0,6327 | 0,1408 | 0,4442 | 0,6876 |
| Girasol | 527 | 0,5521 | 0,6096 | 0,1429 | 0,3305 | 0,6711 |
| Sorgo | 354.019 | 0,6482 | 0,6622 | 0,0529 | 0,6362 | 0,6763 |

El sorgo presentó la mayor media de NDVI y la menor dispersión entre los
cultivos principales analizados.

La soja mostró una distribución más dispersa, con una diferencia importante
entre los percentiles 25 y 75.

La cantidad extremadamente pequeña de píxeles clasificados como girasol
obliga a interpretar sus estadísticas con especial cautela.

---

## Distribución de soja por rangos NDVI

| Rango | Píxeles |
|---|---:|
| NDVI < 0,30 | 1.140.748 |
| 0,30 – 0,50 | 9.525.805 |
| 0,50 – 0,65 | 8.686.299 |
| NDVI ≥ 0,65 | 15.414.398 |

Total de píxeles válidos de soja:

**34.767.250**

La suma de las cuatro categorías coincide con el total de píxeles válidos,
funcionando como control interno de la clasificación.

---

## Comparación territorial V2

El análisis por partido permitió observar diferencias en las distribuciones
de NDVI.

### Soja

| Partido | NDVI mediano |
|---|---:|
| Rojas | 0,6440 |
| Pergamino | 0,6233 |
| Colón | 0,6513 |

Para la fecha analizada, Colón presentó la mayor mediana de NDVI para las
áreas clasificadas como soja, seguido por Rojas y Pergamino.

Estas diferencias describen el comportamiento espectral observado en la fecha
analizada.

No deben interpretarse directamente como diferencias de rendimiento,
productividad o estado sanitario sin incorporar información adicional y una
evaluación temporal más amplia.

---

## Productos generados en V2

El script genera automáticamente:

```text
resultados/V2/
├── tablas/
│   ├── resumen_ndvi_por_cultivo_20240111.csv
│   └── ndvi_por_partido_cultivo_20240111.csv
│
├── graficos/
│   ├── distribucion_ndvi_cultivos_20240111.png
│   └── ndvi_mediano_por_partido_20240111.png
│
└── rasters/
    └── soja_clases_ndvi_20240111.tif
```

Además, QGIS se utiliza para producir el mapa cartográfico final de las clases
NDVI de soja.

---

## Visualizaciones V2

### Distribución de NDVI por cultivo

El histograma normalizado permite comparar la distribución de NDVI de Maíz,
Soja y Sorgo independientemente de la cantidad de píxeles disponible para
cada cultivo.

![Distribución normalizada de NDVI](resultados/V2/graficos/distribucion_ndvi_cultivos_20240111.png)

### NDVI por partido y cultivo

La comparación territorial muestra la mediana de NDVI para los principales
cultivos en Rojas, Pergamino y Colón.

![NDVI por partido](resultados/V2/graficos/ndvi_mediano_por_partido_20240111.png)

### Clasificación espacial de soja

La clasificación espacial permite localizar los diferentes rangos de NDVI
dentro de las áreas identificadas como soja.

El GeoTIFF generado puede abrirse en QGIS para producir cartografía temática.

### Mapa de clases NDVI de soja

El mapa final integra la clasificación espacial del NDVI de las áreas
identificadas como soja con los límites administrativos de Rojas,
Pergamino y Colón.

![Mapa de clases NDVI de soja](resultados/V2/mapas/mapa_clases_ndvi_soja_20240111.png)

---

# Tecnologías utilizadas

El proyecto fue desarrollado utilizando principalmente:

- **Python**
- **Rasterio** — lectura, escritura, recorte, transformación y reproyección
  de raster;
- **NumPy** — procesamiento matricial, máscaras booleanas y estadísticas;
- **Pandas** — organización, análisis y exportación de resultados;
- **GeoPandas** — procesamiento de información vectorial;
- **Matplotlib** — generación de gráficos;
- **QGIS** — preparación, inspección y representación cartográfica;
- **Sentinel-2** — información de teledetección óptica;
- **Mapa Nacional de Cultivos / INTA** — clasificación de coberturas;
- **IGN** — límites administrativos.

## Formatos utilizados

- **GeoTIFF:** información raster;
- **GeoJSON:** información vectorial;
- **QML:** simbología e interpretación de clases;
- **CSV:** resultados tabulares;
- **PNG:** gráficos y cartografía.

---

# Limitaciones

## Dependencia del MNC

El análisis utiliza una clasificación de coberturas previamente generada.

Por lo tanto, cualquier error de clasificación presente en el Mapa Nacional
de Cultivos puede propagarse al análisis posterior.

## Correspondencia temporal

La clasificación del MNC representa una campaña o período agrícola, mientras
que el NDVI utilizado en V2 corresponde específicamente al **11/01/2024**.

Por esta razón, la combinación de ambos productos permite realizar una
exploración espacial, pero no debe interpretarse como una validación temporal
exacta de cada píxel del MNC para esa fecha.

## Interpretación del NDVI

El NDVI aporta información sobre la respuesta espectral de la vegetación,
pero no permite determinar por sí solo:

- rendimiento;
- productividad;
- estrés hídrico;
- enfermedades;
- estado agronómico general.

Para realizar esas inferencias sería necesario incorporar información
adicional y, especialmente, observaciones temporales.

## Resolución espacial

Las superficies derivadas del raster dependen de la resolución utilizada,
la rasterización de los límites y los procesos de reproyección y alineación.

## Representatividad

Algunas clases poseen una cantidad muy pequeña de píxeles dentro de la zona
analizada.

El caso más evidente en V2 es girasol, por lo que sus estadísticas no tienen
la misma representatividad que las obtenidas para soja o maíz.

## Proyección UTM en V1

La selección automática de una única zona UTM funciona como aproximación para
regiones contenidas espacialmente dentro de una zona adecuada.

Análisis sobre extensiones territoriales muy grandes pueden requerir otra
estrategia de proyección.

---

# Evolución del proyecto

El proyecto permitió avanzar progresivamente desde un análisis territorial
basado en coberturas previamente clasificadas hacia la integración de
información satelital.

```text
V1
Mapa Nacional de Cultivos
        ↓
selección dinámica de partidos
        ↓
recorte y reproyección
        ↓
cálculo de superficies
        ↓
comparación de coberturas
        ↓
productos cartográficos

V2
MNC + Sentinel-2
        ↓
preparación y alineación espacial
        ↓
NDVI
        ↓
estadísticas por cultivo
        ↓
comparación de distribuciones
        ↓
análisis por partido
        ↓
clasificación espacial de soja
        ↓
GeoTIFF + gráficos + cartografía
```

---

# Aprendizajes

Durante el desarrollo del proyecto se trabajaron conceptos y herramientas
como:

- diferencias entre sistemas de coordenadas geográficos y proyectados;
- selección y utilización de proyecciones UTM;
- resolución espacial;
- cálculo de superficie por píxel;
- diferencias entre información raster y vectorial;
- recorte de raster mediante geometrías;
- máscaras espaciales;
- máscaras booleanas;
- alineación de raster;
- manejo de valores NoData;
- interpretación de leyendas QML;
- procesamiento matricial con NumPy;
- integración entre Rasterio y GeoPandas;
- estadísticas descriptivas aplicadas a información satelital;
- interpretación de histogramas;
- cálculo e interpretación del NDVI;
- exportación de GeoTIFF;
- construcción de productos cartográficos en QGIS;
- organización de resultados;
- estructuración de un flujo reproducible de análisis geoespacial.

---

# Próximas líneas de trabajo

Las versiones V1 y V2 se consideran etapas cerradas de este proyecto.

Posibles extensiones o proyectos futuros incluyen:

- análisis multitemporal con Sentinel-2;
- seguimiento del NDVI durante el ciclo de cultivo;
- comparación entre campañas agrícolas;
- comparación entre mapas de invierno y verano;
- incorporación de otros índices espectrales;
- automatización de descarga y procesamiento de imágenes;
- integración con APIs;
- integración con Google Earth Engine;
- incorporación de variables meteorológicas;
- incorporación de información de suelo;
- validación con información de campo;
- exploración de métodos propios de clasificación de coberturas.

Estas líneas se plantean como posibles proyectos futuros y no como requisitos
para completar V1 o V2.

---

# Datos necesarios

Para ejecutar los análisis se utilizan principalmente:

- Mapa Nacional de Cultivos del INTA;
- imágenes Sentinel-2;
- límites administrativos del IGN.

Los archivos geoespaciales originales pueden no incluirse en el repositorio
debido a su tamaño.

Una estructura aproximada para los datos de entrada es:

```text
mapas/
├── MNC_verano-2024.tif
└── vector/
    └── departamento.geojson
```

Los productos Sentinel-2 y los raster derivados pueden almacenarse en
directorios específicos del proyecto.

Las rutas pueden modificarse desde las secciones de configuración de los
scripts.

---

# Estructura general del proyecto

```text
Análisis_de_cultivos/
│
├── README.md
├── analisis_cultivos.py
├── analisis_cultivos_v2.py
│
├── mapas/
│   ├── MNC_verano-2024.tif
│   └── vector/
│       └── departamento.geojson
│
├── Sentinel/
│   └── ...
│
├── resultados_partidos/
│   └── productos V1
│
└── resultados/
    └── V2/
        ├── tablas/
        ├── graficos/
        └── rasters/
```

Los nombres y la estructura pueden variar ligeramente según la organización
local del proyecto.

---

# Estado del proyecto

**V1 — Finalizada**

Herramienta reutilizable para análisis territorial de coberturas agrícolas
mediante selección dinámica de partidos.

**V2 — Finalizada**

Integración del MNC con Sentinel-2 para análisis estadístico y espacial de
NDVI por cultivo y partido.

El proyecto queda cerrado en esta etapa como base para avanzar hacia nuevos
casos de aplicación de Python, GIS y teledetección sobre problemas reales.
