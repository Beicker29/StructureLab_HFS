# Hoja de ruta

El repositorio contiene los capítulos D, E, F, G, H (H1, H2 en ángulos simples, H4) e I (etapas 1 y 2), con los Apéndices 2, 4 (método simple) y 8.1, de
ANSI/AISC 360-22, solo por LRFD, y contenidos de AISC Design Guide 6 y 38 que no son norma. El Capítulo I anterior sigue en el historial de Git (commit `c834819`).

## Hecho

- Capítulo E para W, canal, PTE rectangular y redondo, ángulo simple (E5 + E4),
  ángulo doble (E6) y barras macizas, verificado con cálculos independientes
  ([detalle](chapter-e.md)).
- Comprobación de obligaciones independiente de la selección.
- Ejecución en memoria; CLI sin escritura por defecto.
- Memoria de cálculo en texto y PDF generada desde el resultado estructurado.
- Capítulo D (tracción): D2 y D3 con An y U del usuario, verificado con cálculos
  independientes en las seis familias ([detalle](chapter-d.md)).
- Capítulo F, etapa 1: W/I, canal compacto, PTE rectangular y redondo, barras
  (F2, F3, F6, F7, F8, F11, F13.1), verificado con cálculos independientes
  ([detalle](chapter-f.md)). Resultado por comprobación (axial, flexión x, flexión y).
- Capítulo F, F4 y F5: perfiles I con alma no compacta o esbelta y de simetría simple, con la entrada de I
  armadas soldadas (`custom_section` `I_BUILT_UP`) y los límites de F13.2.
- Capítulo F, etapa 2: F9 ángulos dobles (eje x) y F10 ángulos simples en ejes
  geométricos y principales, verificado con cálculos independientes.
- Capítulo G con rigidizadores transversales: kv de G2-5, campo de tensión en paneles interiores (G2.2) y extremos (G2.3), requisitos
  de G2.4 y F13-3, verificado con cálculos independientes ([detalle](chapter-g.md)).
- Ejes y signos de ETABS en entrada, salida y memoria ([axes.md](axes.md)): la parte comprimida sale del signo; los
  ángulos simples llevan sus momentos geométricos a los ejes principales.
- Capítulo G (cortante): G2.1 sin rigidizadores, G3, G4, G5 y G6, verificado con
  cálculos independientes ([detalle](chapter-g.md)). Barras y platinas macizas por G4 (DG-4).
- Capítulo H, etapa 1: H1.1, H1.2 (con amplificación de Cb opcional) y H4, verificado
  con cálculos independientes ([detalle](chapter-h.md)).
- Capítulo H, etapa 2: H2 para ángulos simples en los puntos A, B y C, con compresión fuera de E5,
  verificado con cálculos independientes y los ejemplos E.14B y F.11C.
- Capítulo I, etapa 1: PTE rellenos, W embebidos y vigas compuestas (I2, I3, I4, I5 con H1.1 e I5-1, I8.2), verificado
  con cálculos independientes ([detalle](chapter-i.md)).
- Capítulo I, etapa 2: Método 2 de I5 (Commentary), anclajes de componentes (I8.3) y muros de placas planos (I1.6, I2.3,
  I3.5, I4.4, I5(c)), verificado con cálculos independientes.
- Contenidos de AISC Design Guide 6 y 38: barras en rellenos, Apéndice 2, Apéndice 8.1, cajones, factor de forma, sección controlada por
  tracción, rigideces de servicio y de muros, muros en C, vigas de acoplamiento, placas esbeltas e incendio.
- Apéndice 4, método simple (4.2.4d): tracción, compresión, flexión, cortante e interacción en acero; compresión de rellenos y muros; flexión de vigas compuestas por A-4-20. Con las
  ecuaciones de ambiente a temperatura, el resto de rellenos, muros, muros en C y vigas de acople. Verificado con cálculos independientes ([detalle](appendix-4.md)).
- Pendiente: construcción de muros, muros en C y vigas de acoplamiento (módulo de placas vacío, DG38).
- Pendiente en incendio: viga compuesta por gradiente de temperatura (4.2.4d(f)); restricción de columnas frías (A-4-10M); miembros embebidos, que 4.2.4d no cubre.
- Pendiente: cálculo de las rigideces de vigas compuestas.
- Una memoria por miembro con once capítulos fijos y el case de mayor DCR en cada revisión, símbolos en palabras y literal del documento de referencia en cada valor calculado.
- Contraste con los ejemplos de AISC Design Guide 6 y 38 ([detalle](design-guides.md)).
- Contraste con 66 casos de los AISC Design Examples v16.0 (D, E, F, G, H, I): coincidencia
  dentro de ±1 % salvo dos diferencias explicadas ([detalle](design-examples.md)).
- Organización del repositorio como StructureLab_RC:
  - paquete `structurelab_hfs`;
  - ejemplos por norma, acero o compuestos y tipología, con `LEEME.md` y copia congelada en `pruebas/`;
  - campos en `docs/formatos/`;
  - `results/` con la estructura de `examples/`.

## Siguiente

1. Revisión ingenieril de las decisiones de [D](chapter-d.md), [E](chapter-e.md), [F](chapter-f.md), [G](chapter-g.md), [H](chapter-h.md) e [I](chapter-i.md);
   corregir en el catálogo la fila IPE 80 y completar los datos de IPE/HEA/HEB.
2. Aplicación web sobre `structurelab_hfs.execution.execute_payload`.
