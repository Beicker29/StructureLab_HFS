# Hoja de ruta

Solo lo que falta por implementar, en el orden en que se hará. Lo hecho está en otros documentos:

- **Alcance actual:** la tabla de estado del [README](../README.md).
- **Criterios:** [decision.md](decision.md) y los documentos de cada capítulo.
- **Historia:** Git; el Capítulo I anterior está en el commit `c834819`.

Cada punto se incorpora de a uno, con sus pruebas, y se borra de aquí cuando queda hecho.

## 1. Datos del catálogo (los llena el usuario en `sections.xlsx`)

1. **`PB` de las hojas `PTE_RECT` y `PTE_RED`:** perímetro exterior a pintar, en mm. Hasta entonces, su costo y su diseño
   dan error; sin costo solo hay advertencia.
2. **Columna `disponibilidad`:** hoy toda en `No disponible`. Con ella, el diseño da prioridad a los perfiles que se
   consiguen.
3. **IPE, HEA y HEB:** corregir la fila IPE 80 y completar los datos que faltan (por ejemplo, el HEA 160 no tiene Ix).
4. **Nombres repetidos:** hay 2 perfiles de `W_IPE_HEA_HEB` con nombre repetido, que el diseño excluye.

## 2. Revisión ingenieril

Revisión por el usuario de las decisiones normativas registradas en [D](chapter-d.md), [E](chapter-e.md),
[F](chapter-f.md), [G](chapter-g.md), [H](chapter-h.md), [I](chapter-i.md) y el [Apéndice 4](appendix-4.md) (índice en
[decision.md](decision.md#normativas-índice)).

## 3. Criterios prescriptivos de AISC 341-22, etapas siguientes

La primera etapa (relaciones ancho-espesor de D1.1 y esbeltez de riostras) está hecha y contrastada con el *Seismic Design
Manual*, 4.ª ed. ([aisc-341.md](aisc-341.md)). Los ejemplos del manual (en `references/`) sirven para contrastar cada etapa.
Siguen, de a una:

1. **Resistencia requerida de columnas con sobrerresistencia (D1.4a):** Pr con Ω0·QE. Ejemplos 4.3.2, 5.2.2 y 5.3.3.
2. **Columna fuerte–viga débil de SMF (E3.4a):** ΣM*pc/ΣM*pb > 1, con sus excepciones. Ejemplo 4.3.7.
3. **Arriostramiento de vigas de ductilidad alta y moderada (D1.2):** separación máxima Lb y resistencia de los arriostres.
   Ejemplo 4.3.4.
4. **Riostras de SCBF y OCBF por capacidad:** resistencias esperadas a tracción (Ry·Fy·Ag) y a compresión, con las que se
   diseñan vigas y columnas (F1.3, F2.3), y riostras de pórticos de solo tracción (F1.5a). Ejemplos 5.2.1 a 5.2.6, 5.3.2,
   5.3.4 y 5.3.5.
5. **Enlaces de EBF:** resistencia a cortante del enlace (F3.5b.2), límite de longitud con fuerza axial (F3-10, F3-11) y
   rigidizadores (F3.5b.4); viga fuera del enlace y riostras por capacidad. Ejemplos 5.4.2 a 5.4.5.
6. **STMF y BRBF:** segmento especial de STMF (E4) y riostras, vigas y columnas de BRBF (F4). Ejemplos 4.4.2, 4.4.4 y 5.5.1
   a 5.5.3.
7. **Compuestos:** columnas embebidas (D1.4b), vigas de acoplamiento de C-OSW y muros compuestos (H4 a H8). Ejemplo 7.5.2.
8. **Fuera de este repositorio por ahora:** conexiones precalificadas (AISC 358, RBS y BFP de los ejemplos 4.3.5 y 4.3.6),
   empalmes y bases de columnas (4.5.x), conexiones de riostras (5.x) y diafragmas (8.4.1), porque el repositorio no cubre
   conexiones.

## 4. Diseño ampliado

1. **Compuestos con perfil del catálogo:** rellenos, embebidos y vigas compuestas.
2. **Límites opcionales de dimensiones:** por ejemplo, altura o ancho máximos.
3. **Deflexiones escaladas en el eje 2:** hoy se escalan solo respecto del eje 3.
4. **Secciones definidas en la entrada:** I armadas, cajones y muros, diseñando sus dimensiones.

## 5. Solicitaciones desde ETABS

1. **Tabla de servicio:** usarla cuando haya revisiones de servicio que la necesiten.
2. **Columnas y riostras:** las tablas «Element Forces - Columns» y «Braces» ya se leen; sus filas de los ejemplos son
   sintéticas y faltan tablas reales.
3. **Tablas reales en los ejemplos:** los de `examples/aisc_360_22/` usan tablas sintéticas con las fuerzas de antes; se
   reemplazan por exportaciones de modelos cuando el usuario las tenga.

## 6. Cálculo pendiente de AISC 360-22

1. **Construcción de muros:** muros de placas, muros en C y vigas de acoplamiento; el módulo de placas vacío, DG38.
2. **Incendio:**
   - viga compuesta por gradiente de temperatura (4.2.4d(f));
   - restricción de columnas frías (A-4-10M);
   - miembros embebidos, que 4.2.4d no cubre.
3. **Rigideces de vigas compuestas.**
4. **Torsión (H3).**
5. **Fuera del alcance actual:**
   - longitudes efectivas y análisis de segundo orden (Capítulo C);
   - conexiones (Capítulo J);
   - los demás capítulos.

## 7. Aplicación web

Sobre `structurelab_hfs.run.calculate` (plantilla de ETABS con sus Excel: verificación o diseño).
