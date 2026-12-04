# Reglas de trabajo de StructureLab_HFS

## Alcance

- El repositorio implementa los capítulos D, E, F, G, H (H1, H2 en ángulos simples, H4) e I (etapas 1 y 2), con los Apéndices 2, 4 (método simple, 4.2.4d) y 6 (arriostramiento, informativo), de ANSI/AISC 360-22, solo LRFD (no añadir ASD), y contenidos de las Design Guides 6 y 38 que no son norma. Los demás
  se reincorporan en el orden de la [hoja de ruta](docs/ROADMAP.md), uno por vez.
- Toda solicitación viene de las tablas de ETABS (`etabs.py`): la única entrada JSON es una plantilla con el bloque `etabs`;
  fuerzas, condición (última, sobrerresistencia, construcción, incendio) y temperaturas salen de los Excel. No añadir
  entradas con fuerzas propias; `SteelCase` y `execute_payload` son internos (importador y pruebas).
- El diseño (`design.py`: búsqueda de perfiles por costo en una hoja del catálogo) y el peso, área superficial y costo
  (`domain/quantities.py`) no son norma: no tienen fórmulas de resistencia propias y nunca cambian el estado.
- La clasificación del miembro (`classification`: tipo, nivel sísmico y sistema de AISC 341-22) es obligatoria en toda
  entrada JSON. De AISC 341-22 (`a341-22w.pdf`) están las relaciones ancho-espesor de D1.1, la esbeltez de
  riostras y el arriostramiento de vigas de D1.2 ([aisc-341.md](docs/aisc-341.md)), con fórmulas en `codes/aisc_341_22/` y selección en `domain/seismic.py`; lo
  demás de AISC 341 se incorpora por la hoja de ruta.
- Fuente normativa: `a360-22w.pdf`, `a341-22w.pdf` y las erratas (PDF locales en `references/`, ignorada por Git; no versionar PDF). Las Design Guides, los Design Examples y el Seismic Design Manual (4.ª ed., para AISC 341-22) sirven para
  contrastar e interpretar, no son norma ([guías](docs/design-guides.md)). Alcance,
  decisiones y consultas abiertas: [D](docs/chapter-d.md), [E](docs/chapter-e.md), [F](docs/chapter-f.md),
  [G](docs/chapter-g.md), [H](docs/chapter-h.md), [I](docs/chapter-i.md), [Apéndice 4](docs/appendix-4.md) y [Apéndice 6](docs/appendix-6.md).
- Antes de trabajar, registrar rama/SHA y cambios locales. No borrar trabajo del
  usuario ni archivos no versionados desconocidos; no cambiar permisos.
- Sin commit ni push salvo autorización.

## Arquitectura

- Una fuente de verdad por concepto ([arquitectura](docs/architecture.md)):
  fórmulas en `codes/aisc_360_22/<capítulo>.py`; selección y cálculo en
  `domain/<capítulo>.py`; obligaciones independientes en `domain/coverage.py`.
- Las fórmulas que solo aparecen en otro documento (p. ej. una Design Guide) van en su propia carpeta dentro
  de `codes/` (`codes/aisc_dg06/`, `codes/aisc_dg38/`), nunca en `codes/aisc_360_22/`; la memoria indica que no son norma.
- Las interfaces (CLI, web) llaman a `engine`/`execution`; nunca calculan capacidades.
- No fusionar ecuaciones por parecido algebraico; exigir equivalencia de norma,
  dominio, unidades y estado límite.
- No añadir clases, servicios, registros o dependencias sin necesidad demostrada.
- Eliminar el código sustituido en la misma tarea; sin fachadas sin consumidores.

## Exactitud normativa

- Para cambiar una regla, identificar artículo/ecuación, condiciones y unidades;
  distinguir Specification, User Note y Commentary.
- No suponer valores (Cw, J, H, compacidad, conexiones) por ausencia de datos:
  bloquear con error estructurado (`INCOMPLETE`).
- Una decisión que AISC 360-22 no resuelve inequívocamente se consulta al usuario
  (problema, referencia, alternativas, consecuencias, recomendación) y se registra
  en el documento del capítulo correspondiente; las de herramientas y formato (organización, entrada, costo, catálogo,
  diseño), en [docs/decision.md](docs/decision.md), que también indexa las normativas.
- `PASS` solo para el alcance declarado, con todas las obligaciones cumplidas.
- `float` en el cálculo; redondeo solo para presentación.

## Ejemplos, formatos y salidas

- Ejemplos en `examples/<norma>/acero/<hoja de sections.xlsx>/` (`armados/` y `macizos/` para secciones sin hoja) y `examples/<norma>/compuestos/<tipología>/`, cada carpeta con su `LEEME.md` (ejemplos y comandos)
  y su copia congelada en `pruebas/`; cada ejemplo es una plantilla de ETABS que apunta a los 7 Excel del proyecto en `examples/etabs/` (vigas, columnas y diagonales, últimas y servicio, y combinaciones), nunca a un Excel junto a la plantilla. Los de trabajo leen solo el modelo real (viga 351); `examples/etabs/pruebas/` agrega los elementos y combinaciones sintéticos que usan las pruebas; índice en [examples/README.md](examples/README.md).
- Las pruebas y la CI leen solo `pruebas/` (`tests/frozen_examples.py`). Los ejemplos de trabajo son del
  usuario: no se corrigen para hacer pasar una prueba.
- Los campos de entrada y salida se documentan una vez, en `docs/formatos/`. El README no lleva comandos; los
  `LEEME.md` sí.
- `results/` es salida generada, ignorada por Git, con la estructura de `examples/`. El motor nunca la lee.

## Verificación

- Seguir [CONTRIBUTING.md](CONTRIBUTING.md). Cambios de cálculo requieren casos en
  el oráculo independiente del capítulo (`tests/oracles/chapter_<x>.py`, no importa el paquete).
- No modificar valores de referencia para hacer pasar un cambio.
- Cerrar cada tarea con: cambios, pruebas reales (comando y resultado), diferencias
  numéricas, riesgos y pendientes.
