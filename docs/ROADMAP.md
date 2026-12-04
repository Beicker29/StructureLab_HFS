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
[F](chapter-f.md), [G](chapter-g.md), [H](chapter-h.md), [I](chapter-i.md), el [Apéndice 4](appendix-4.md), el
[Apéndice 6](appendix-6.md) y [AISC 341-22](aisc-341.md) (índice en [decision.md](decision.md#normativas-índice)).

### Decisiones por confirmar (Apéndice 6 y D1.2, 2026-12-04)

1. **Cb = 1 en el alivio de Lbr (DA6-4):** la mayor longitud que desarrolla Mr se calcula con Cb = 1, lo conservador; con el
   Cb de cada tramo sería mayor y la rigidez requerida, menor.
2. **Condiciones (DA6-3):** los arriostres se calculan con las combinaciones últimas y de sobrerresistencia; construcción e
   incendio no entran.
3. **βsec (DA6-7):** usa solo los rigidizadores del miembro; sin ellos, el arriostramiento torsional de muchas vigas resulta
   no efectivo. Falta decidir si se declaran los rigidizadores de la conexión del arriostre.
4. **Combinación gobernante con Mr = Ry·Fy·Z:** en las vigas de D1.2, Mr es constante y la memoria muestra como gobernante la
   primera combinación; podría decir que no depende de las combinaciones.

### Ejemplos de trabajo con la viga 351 (pendientes de revisión del usuario)

Desde 2026-12-04 los ejemplos de trabajo (fuera de `pruebas/`) leen las fuerzas de la viga 351 del modelo real, con sus 15
combinaciones últimas: tracción pequeña, momentos y cortantes en los dos ejes y torsión. Estos no quedan en PASS o no
encuentran opciones, por lo que cubren la norma o la guía con esas fuerzas. Sus copias congeladas, con las combinaciones
sintéticas, siguen pasando.

| Ejemplos | Resultado | Motivo |
| --- | --- | --- |
| `double_angle` | INCOMPLETE | F9 no cubre la flexión de un ángulo doble respecto del eje 2 (My_2) |
| `composite_wall`, `composite_c_wall`, `composite_c_wall_incendio_capas` | INCOMPLETE | La Guía 38 no cubre el cortante ni la flexión fuera del plano del muro |
| `composite_coupling_beam` | INCOMPLETE | Una viga de acoplamiento no admite fuerza axial (Guía 38) |
| `composite_beam` | INCOMPLETE | Una viga compuesta no admite fuerza axial (I3.2) y le falta la combinación de construcción (I3.1b) |
| `composite_box`, `composite_method2`, `composite_method2_simplificado` | INCOMPLETE | El Método 2 del Commentary no cubre tracción |
| `diseno_cercha_2l`, `diseno_canal`, `diseno_angulo` | Sin opciones | Ningún perfil de su hoja cumple con esas fuerzas |
| `diseno_columna_pte_rect`, `diseno_columna_pte_red` | Error | Falta PB en el catálogo (punto 1.1) |

Además, el modelo real no tiene combinaciones de construcción, incendio ni sobrerresistencia: los ejemplos de trabajo no las
muestran hasta que el usuario las agregue a `examples/etabs/`.

## 3. Criterios prescriptivos de AISC 341-22, etapas siguientes

Hechos y contrastados con el *Seismic Design Manual*, 4.ª ed.: relaciones ancho-espesor de D1.1, esbeltez de riostras y
arriostramiento de vigas de D1.2 con los arriostres del Apéndice 6 ([aisc-341.md](aisc-341.md),
[appendix-6.md](appendix-6.md)). Siguen, en el orden de AISC 341-22 y de a una, cada una con sus decisiones consultadas, su
oráculo y su contraste con el manual (en `references/`):

1. **Columnas con sobrerresistencia (D1.4a):** Pr con las combinaciones de `Condicion` = `Sobrerresistencia`. Columnas de
   OCCS y SCCS con Pr ≤ 0,15·Py (E5.4a, E6.4a). Ejemplos 4.3.2, 5.2.2 y 5.3.3.
2. **Columna fuerte–viga débil de SMF (E3.4a):** ΣM*pc/ΣM*pb > 1, con sus excepciones. Ejemplo 4.3.7.
3. **Riostras de OCBF y SCBF:** riostras de pórticos de solo tracción (F1.5a) y resistencias esperadas a tracción y a
   compresión (F2.3), reportadas. Ejemplos 5.2.1 a 5.2.6, 5.3.2, 5.3.4 y 5.3.5.
4. **Riostras armadas de SCBF:** separación de los conectores, a/ri ≤ 0,4·Lc/r (F2.5b(b)), y Ae ≥ Ag (F2.5b(c)).
5. **Enlaces de EBF:** resistencia esperada (F3.3), rotación declarada por el analista (F3.4a), resistencia a cortante
   (F3.5b.2), límite de longitud con fuerza axial (F3-10, F3-11) y rigidizadores (F3.5b.4). Ejemplos 5.4.2 a 5.4.5.
6. **SPSW:** placa del alma (F5-1) y rigidez de los elementos de borde (F5.4a).
7. **STMF y BRBF:** segmento especial de STMF (E4) y riostras, vigas y columnas de BRBF (F4). Ejemplos 4.4.2, 4.4.4 y 5.5.1
   a 5.5.3.
8. **Compuestos:** columnas embebidas (D1.4b), vigas embebidas (D1.2a.2), columnas de SCCS (E6-1), vigas de acoplamiento de
   C-OSW y muros compuestos (H4 a H8). Ejemplo 7.5.2.
9. **Ejemplos por sistema** en `examples/aisc_341_22/<sistema>/` (hecho: SMF). Faltan: IMF (viga con arriostramiento
   moderado), OCCS y SCCS (columna), OCBF (riostra en V y de solo tracción), SCBF (riostra PTE con F2.3, riostra 2L con
   conectores y Ae, columna con Ω0), EBF (enlace), SPSW (elemento de borde), C-SMF (columna embebida) y diseños de una viga
   de SMF y una riostra de SCBF.
10. **Fuera de este repositorio por ahora:** conexiones precalificadas (AISC 358, RBS y BFP de los ejemplos 4.3.5 y 4.3.6),
    zonas protegidas (D1.3), empalmes y bases de columnas (4.5.x), conexiones de riostras (5.x) y diafragmas (8.4.1), porque
    el repositorio no cubre conexiones.

## 4. Diseño ampliado

1. **Compuestos con perfil del catálogo:** rellenos, embebidos y vigas compuestas.
2. **Límites opcionales de dimensiones:** por ejemplo, altura o ancho máximos.
3. **Deflexiones escaladas en el eje 2:** hoy se escalan solo respecto del eje 3.
4. **Secciones definidas en la entrada:** I armadas, cajones y muros, diseñando sus dimensiones.

## 5. Solicitaciones desde ETABS

1. **Tabla de servicio:** usarla cuando haya revisiones de servicio que la necesiten.
2. **Columnas y riostras:** las tablas «Element Forces - Columns» y «Braces» ya se leen; sus filas de los ejemplos son
   sintéticas y faltan tablas reales.
3. **Proyecto real en los ejemplos:** los Excel de trabajo de `examples/etabs/` tienen solo la viga 351; las pruebas usan
   elementos sintéticos en `examples/etabs/pruebas/`. Cuando el usuario cargue su modelo (vigas, columnas, diagonales y
   combinaciones de construcción, incendio y sobrerresistencia), cada ejemplo de trabajo apunta a su elemento.
4. **Filas sin fuerzas:** una fila de ETABS con P, V2, V3, M2 y M3 exactamente nulos da un case sin demanda, que hoy se
   rechaza; hay que decidir si se omite con advertencia.

## 6. Cálculo pendiente de AISC 360-22

1. **Construcción de muros:** muros de placas, muros en C y vigas de acoplamiento; el módulo de placas vacío, DG38.
2. **Incendio:**
   - viga compuesta por gradiente de temperatura (4.2.4d(f));
   - restricción de columnas frías (A-4-10M);
   - miembros embebidos, que 4.2.4d no cubre.
3. **Rigideces de vigas compuestas.**
4. **Apéndice 6, lo que falta:** arriostramiento torsional continuo (6.3.2b), arriostres en construcción e incendio y
   arriostramiento de cerchas (Commentary).
5. **Torsión (H3).**
6. **Fuera del alcance actual:**
   - longitudes efectivas y análisis de segundo orden (Capítulo C);
   - conexiones (Capítulo J);
   - los demás capítulos.

## 7. Aplicación web

Sobre `structurelab_hfs.run.calculate` (plantilla de ETABS con sus Excel: verificación o diseño).
