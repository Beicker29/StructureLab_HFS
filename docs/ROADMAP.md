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

## 3. Criterios prescriptivos de AISC 341-22

A partir de `classification` (tipo de miembro, nivel sísmico y sistema), que ya declaran todas las entradas.

1. **Requisitos previos:** el PDF de AISC 341-22 en `references/` y una consulta de alcance de la primera etapa.
2. **Primera etapa propuesta:** relaciones ancho-espesor de miembros de ductilidad alta y moderada (Tabla D1.1) y esbeltez
   de riostras.
3. **Etapas siguientes:** los demás requisitos de cada sistema, de a uno.

## 4. Diseño ampliado

1. **Compuestos con perfil del catálogo:** rellenos, embebidos y vigas compuestas.
2. **Límites opcionales de dimensiones:** por ejemplo, altura o ancho máximos.
3. **Deflexiones escaladas en el eje 2:** hoy se escalan solo respecto del eje 3.
4. **Secciones definidas en la entrada:** I armadas, cajones y muros, diseñando sus dimensiones.

## 5. Solicitaciones desde ETABS

1. **Tabla de servicio:** usarla cuando haya revisiones de servicio que la necesiten.
2. **Columnas y riostras:** las tablas «Element Forces - Columns» y «Braces» ya se leen, pero faltan ejemplos y pruebas
   con tablas reales.
3. **Casos de construcción e incendio en una plantilla:** hoy todos los casos salen de ETABS, como últimos.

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

Sobre `structurelab_hfs.execution.execute_payload` (verificación) y `structurelab_hfs.design.run_design` (diseño).
