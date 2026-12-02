# Hoja de ruta

El repositorio contiene los capítulos D, E, F, G, H (H1, H2 en ángulos simples, H4) e I (etapas 1 y 2), con los Apéndices
2, 4 (método simple) y 8.1, de ANSI/AISC 360-22, solo por LRFD, y contenidos de AISC Design Guide 6 y 38 que no son norma.
Encima de esa verificación hay herramientas de oficina que no son norma: diseño por costo, peso, área y costo del perfil, y
clasificación sísmica del miembro. El Capítulo I anterior sigue en el historial de Git (commit `c834819`).

## Hecho

### Norma (AISC 360-22, LRFD)

- **Capítulo D (tracción):** D2 y D3 con U del usuario y An o la relación An/Ag, verificado con cálculos independientes
  en las seis familias ([detalle](chapter-d.md)).
- **Capítulo E (compresión):** W, canal, PTE rectangular y redondo, ángulo simple (E5 + E4), ángulo doble (E6) y barras
  macizas, verificado con cálculos independientes ([detalle](chapter-e.md)).
- **Capítulo F (flexión):**
  - etapa 1: W/I, canal compacto, PTE rectangular y redondo, barras (F2, F3, F6, F7, F8, F11, F13.1);
  - F4 y F5: I con alma no compacta o esbelta y de simetría simple, con I armadas soldadas (`I_BUILT_UP`) y F13.2;
  - etapa 2: F9 ángulos dobles (eje x) y F10 ángulos simples en ejes geométricos y principales.

  Todo verificado con cálculos independientes ([detalle](chapter-f.md)).
- **Capítulo G (cortante):**
  - G2.1 sin rigidizadores, G3, G4, G5 y G6; barras y platinas macizas por G4 (DG-4);
  - rigidizadores transversales: kv de G2-5, campo de tensión en paneles interiores (G2.2) y extremos (G2.3), y los
    requisitos de G2.4 y F13-3.

  Verificado con cálculos independientes ([detalle](chapter-g.md)).
- **Capítulo H:** H1.1, H1.2 (con amplificación de Cb opcional) y H4; H2 para ángulos simples en los puntos A, B y C,
  con compresión fuera de E5. Verificado con cálculos independientes y los ejemplos E.14B y F.11C
  ([detalle](chapter-h.md)).
- **Capítulo I:**
  - etapa 1: PTE rellenos, W embebidos y vigas compuestas (I2, I3, I4, I5 con H1.1 e I5-1, I8.2);
  - etapa 2: Método 2 de I5 (Commentary), anclajes de componentes (I8.3) y muros de placas planos (I1.6, I2.3, I3.5,
    I4.4, I5(c)).

  Verificado con cálculos independientes ([detalle](chapter-i.md)).
- **Apéndice 4, método simple (4.2.4d):**
  - en acero: tracción, compresión, flexión, cortante e interacción;
  - en compuestos: compresión de rellenos y muros, y flexión de vigas compuestas por A-4-20;
  - con las ecuaciones de ambiente a temperatura: el resto de rellenos, muros, muros en C y vigas de acople.

  Verificado con cálculos independientes ([detalle](appendix-4.md)).
- **Apéndices 2 y 8.1:** rellenos de alta resistencia y segundo orden B1, B2.

### Design Guides 6 y 38 (no son norma)

- **Contenidos:**
  - barras en rellenos, cajones, factor de forma y sección controlada por tracción;
  - rigideces de servicio y de muros;
  - muros en C, vigas de acoplamiento, placas esbeltas e incendio.
- **Contraste:** con los ejemplos de las dos guías ([detalle](design-guides.md)).

### Herramientas (no son norma; nunca cambian el estado)

- **Memoria de cálculo** en texto y PDF, una por miembro y generada desde el resultado estructurado.
  - Tiene doce capítulos fijos, y cada revisión muestra la combinación de mayor DCR.
  - Cada símbolo lleva su nombre en palabras y cada valor calculado, la cita literal de su documento.
  - La primera hoja resume los DCR y el costo.
- **Ejes y signos de ETABS** en entrada, salida y memoria ([axes.md](axes.md)).
- **Ejecución en memoria y CLI:** la CLI escribe el resultado y las memorias en `results/` sin imprimir el resultado.
- **Peso, área superficial y costo:**
  - se calculan con W y PB del catálogo y `quantities.fabricated_length`, y el costo con cuatro precios unitarios;
  - salen en el capítulo 12 y en la primera hoja ([formato](formatos/acero.md#peso-área-superficial-y-costo));
  - `quantities.fabricated_length` es también la longitud de la nota de D1.
- **Diseño:** las N opciones más baratas de una hoja del catálogo que cumplen todas las combinaciones, con una memoria
  cada una ([formato](formatos/acero.md#diseño)).
  - Va primero por los perfiles usualmente disponibles (columna `disponibilidad`).
  - El área neta se da como An/Ag.
  - Las deflexiones se escalan por Ix_ref/Ix desde un perfil de referencia.
  - Hojas W, C, L y 2L (con `PB` de 2L desde su L componente); PTE cuando tengan `PB`.
- **Clasificación del miembro:** obligatoria en toda entrada JSON. Declara el tipo de miembro, el nivel sísmico y el
  sistema de AISC 341-22, y se valida la coherencia entre nivel y sistema. Por ahora solo se reporta.

### Verificación y organización

- **Obligaciones:** se comprueban de forma independiente de la selección (`domain/coverage.py`).
- **Oráculos independientes** por capítulo (`tests/oracles/`).
- **AISC Design Examples v16.0:** contraste con 66 casos de D, E, F, G, H e I. Coinciden dentro de ±1 %, salvo dos
  diferencias explicadas ([detalle](design-examples.md)).
- **Organización como StructureLab_RC:**
  - paquete `structurelab_hfs`;
  - ejemplos por hoja de `sections.xlsx` (compuestos por tipología), con `LEEME.md` y copia congelada en `pruebas/`;
  - campos en `docs/formatos/`;
  - `results/` con la estructura de `examples/`.

## Pendiente

- **Catálogo:**
  - la fila IPE 80 y los datos incompletos de IPE/HEA/HEB (por ejemplo, el HEA 160 sin Ix);
  - `PB` en las hojas `PTE_RECT` y `PTE_RED` (lo llena el usuario; hasta entonces su costo y su diseño dan error);
  - la columna `disponibilidad`, que hoy está toda en `No disponible`;
  - 2 perfiles de `W_IPE_HEA_HEB` con nombre repetido, que el diseño excluye.
- **Cálculo:**
  - construcción de muros, muros en C y vigas de acoplamiento (módulo de placas vacío, DG38);
  - incendio: viga compuesta por gradiente de temperatura (4.2.4d(f)), restricción de columnas frías (A-4-10M) y
    miembros embebidos, que 4.2.4d no cubre;
  - rigideces de vigas compuestas;
  - torsión (H3).
- **Diseño:**
  - solo hojas con `PB` (hoy W, C, L y 2L; PTE cuando tengan `PB`);
  - en 2L, las variantes de separación del mismo ángulo salen como opciones distintas;
  - no diseña secciones definidas en la entrada (I armadas, cajones, muros);
  - las deflexiones escaladas suponen flexión respecto del eje 3.
- **Decisiones abiertas del usuario:**
  - en el diseño de 2L, si cada opción debe ser un ángulo distinto (agrupar las variantes de separación);
  - si `serviceability` conserva `actual_span` y `effective_span` o pasa a una sola luz con un indicador de voladizo;
  - si sin `cost` un perfil sin `W` o `PB` debe seguir siendo error (hoy se reporta como no disponible);
  - la lista de sistemas de AISC 341-22 y su nivel (EBF, BRBF y C-PSW/CF quedaron como especiales).

## Siguiente

1. **Revisión ingenieril** de las decisiones de [D](chapter-d.md), [E](chapter-e.md), [F](chapter-f.md),
   [G](chapter-g.md), [H](chapter-h.md) e [I](chapter-i.md).
2. **Catálogo:** completar IPE/HEA/HEB, `PB` de los PTE y la disponibilidad real de cada perfil.
3. **Criterios prescriptivos de AISC 341-22** a partir de la clasificación (relaciones ancho-espesor de alta y moderada
   ductilidad, esbeltez de riostras, entre otros). Antes hace falta su PDF en `references/` y una consulta de alcance, y
   se incorporan uno por vez.
4. **Diseño ampliado:** compuestos con perfil del catálogo y límites opcionales de dimensiones.
5. **Aplicación web** sobre `structurelab_hfs.execution.execute_payload` y `structurelab_hfs.design.run_design`.
