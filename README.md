# Tablero de vigilancia en salud Project HOPE

Tablero estático con las tasas 2018–2025 de 36 problemas de salud en 1.122 municipios y áreas no municipalizadas de Colombia, el PiN y la severidad humanitaria, y una comparación de 9 municipios foco de Arauca, Cauca y Nariño (puntaje A del método Hanlon, 2024). No es un producto oficial del INS, el DANE ni el Ministerio de Salud.

## Publicarlo en GitHub Pages

1. Crear un repositorio en GitHub y subir el contenido de esta carpeta.
2. En el repositorio: **Settings → Pages → Deploy from a branch**, rama `main`, carpeta `/docs`.
3. GitHub muestra ahí mismo la dirección del tablero.

El sitio de Pages es público en internet, y el repositorio también si se crea como público. Revise los datos antes de subirlos: el historial de Git conserva lo que se borre después.

## Actualizar los datos nacionales

Con la carpeta local del proyecto: `python preparar_nacional.py "C:/ruta/vigilacia salud"` (requiere pandas, pyarrow y pyyaml). Genera `docs/nacional.js`, `docs/d/` (un archivo por departamento) y `docs/p/` (uno por problema). En ellos, -1 es un conteo suprimido de 1 a 4 y `null` es sin dato.

Para probarlo en el computador: `python -m http.server -d docs` y abrir http://localhost:8000.

El mapa (`docs/mapa.json`) solo se regenera si cambian los límites: ver las instrucciones en `preparar_mapa.py`.

## Actualizar los municipios foco

1. Editar los CSV de `datos/`.
2. Ejecutar `python construir.py`. Valida y regenera `docs/datos.js`; se detiene si algo no cumple.
3. Subir los cambios.

| Archivo | Contenido |
|---|---|
| `datos/municipios.csv` | DIVIPOLA, municipio y departamento |
| `datos/puntaje_a_2024.csv` | Puntaje A (0–10), una columna por DIVIPOLA; `pocos_casos` = 1 si refleja sobre todo la tasa departamental |
| `datos/humanitario.csv` | PiN y severidad (OCHA, JIAF) y tasa de desplazamiento (RUV) |
| `datos/series_nacionales.csv` | Tasas nacionales; `preliminar` = 1 si el año no está cerrado |

## Qué no se publica aquí

- Microdatos, conteos municipales de casos o muertes (los conteos de 1 a 4 se suprimen por la Ley 1581 de 2012).
- La tasa suavizada municipal, porque permitiría deducir conteos suprimidos, y las tasas departamentales que permitan deducirlos por resta.
- Un mapa o ranking de municipios por intento de suicidio, VIH/SIDA o violencia de género, porque puede estigmatizar.
- Entrevistas, guías y matrices internas de proyectos.
- Ataques a la misión médica, acceso humanitario, víctimas de minas y presencia de organizaciones por municipio.

## Método y límites

- Mapa: límites del DANE, Marco Geoestadístico Nacional 2018, simplificados. Nuevo Belén de Bajirá no tiene polígono propio y Mapiripana va unida a Barrancominas. Cada color compara la tasa del municipio con la nacional.
- Puntaje A: tasa 2024 suavizada (bayesiano empírico de Marshall hacia el departamento), convertida en deciles entre municipios con tasa mayor que 0. Cero significa tasa 0.
- **Sesgo declarado:** esa combinación se eligió entre nueve por dar el puntaje promedio más alto en los municipios foco. Se aplica igual a todos los problemas y municipios.
- El puntaje A no es la prioridad: faltan gravedad (B), efectividad (C) y PEARL, que asigna el equipo técnico.
- La serie de dengue suma dengue (210) y dengue grave (220).
- PiN, severidad y desplazamiento son contexto y no entran en el puntaje A. Villa Rica tiene PiN 0 en el plan 2026; no significa ausencia de necesidades.
- El PiN nacional de 2026 incluye 1,2 millones de personas por el terremoto de agosto de 2026.

## Fuentes

INS (SIVIGILA, microdatos 2018–2025; cortes del 14 y 15 de diciembre de 2026) y DANE (proyecciones de población, actualización de julio de 2025; estadísticas vitales). OCHA y Equipo Humanitario de País (JIAF 2025 y 2026 revisado, vía HDX). Unidad para las Víctimas (RUV). Límites: DANE, MGN 2018, vía [@john-guerra/geo-colombia](https://www.npmjs.com/package/@john-guerra/geo-colombia) (MIT, © 2026 John Alexis Guerra Gómez); costa de San Andrés y Providencia de geoBoundaries (CC BY 4.0).
