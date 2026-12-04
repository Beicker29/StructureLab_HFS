# Arquitectura

```text
src/structurelab_hfs/
├── models.py                    entrada (SteelCase), resultado (DesignResult), tipos y política de entrada
├── errors.py                    errores estructurados
├── sections/                    catálogo: loader.py (hojas/cabeceras del Excel → Section, unidades),
│                                models.py, repository.py, geometry.py (macizos), identity.py (nombres, AISC_Manual_Label 2L)
├── codes/aisc_360_22/
│   ├── tension.py               fórmulas puras D2-1, D2-2, D3-1 y factores φt
│   ├── flexure.py               fórmulas puras F2–F13.1 (con F4 y F5), Se de F7 y límites λp/λr de B4.1b
│   ├── shear.py                 fórmulas puras G2-1…G6-1, Cv1/Cv2 y factores φv
│   ├── interaction.py           fórmulas puras H1-1a/b, H1-2, H2-1 y H4-1
│   ├── composite.py             fórmulas puras I1.6, I2, I3, I4, I5, I8.2, I8.3; Fig. C-I3.8 y Método 2 del Commentary
│   ├── appendix_2.py            fórmulas puras del Apéndice 2
│   ├── appendix_4.py            retenciones de las Tablas A-4.2.1 y A-4.2.2
│   ├── appendix_6.py            fórmulas puras del Apéndice 6 (A-6-1 a A-6-12)
│   └── compression.py           fórmulas puras E1, E3–E7 y límites λr de B4.1a
├── codes/aisc_341_22/           AISC 341-22: members.py (Tablas D1.1a y D1.1b, F1-1, F2.5b, Mp y Vp de enlaces, D1-1, D1-2, D1-4, D1-5)
├── codes/aisc_dg06/             Design Guide 6, no es norma: filled.py, members.py
├── codes/aisc_dg38/             Design Guide 38, no es norma: walls.py, fire.py
├── domain/
│   ├── tension.py               capítulo D: fluencia y rotura, gobierno por resistencia de diseño φt·Pn
│   ├── flexure.py               capítulo F: clasificación B4.1b, sección F por familia y eje, estados límite
│   ├── shear.py                 capítulo G: sección G por familia y dirección del cortante
│   ├── interaction.py           capítulo H: H1/H4 y H2 (ángulos simples) con las resistencias de los demás chequeos, Cb de H1.2
│   ├── composite/               capítulo I, un módulo por miembro: common, filled, encased, beam, wall, anchor; members (por solicitación) e interaction; remite a E, F y G
│   ├── fire.py                  Apéndice 4, 4.2.4d: propiedades a temperatura y qué cubre el método simple
│   ├── speedcore.py             muros en C, vigas de acoplamiento y revisiones opcionales de incendio, por Design Guide 38
│   ├── compression.py           capítulo E: clasificación, selección, ejecución y resistencia gobernante
│   ├── stiffness.py             rigideces elásticas (E·I, Guía 6, 2.8), efectivas (I1.5; sin concreto, iguales a las elásticas) y para método directo (C2.3, I1.5), sea cual sea la demanda
│   ├── interaction_diagram.py   diagramas P-M de I5 con las Tablas 6-2a a 6-4 del Manual; informativos
│   ├── requirements.py          requerimientos técnicos de materiales y geometría; uno obligatorio incumplido impide el PASS
│   ├── coverage.py              obligaciones de D, E, F, G y H derivadas del texto, independientes
│   ├── quantities.py            peso (W·L), área superficial (PB·L) y costo del miembro; no es norma
│   ├── seismic.py               AISC 341-22: miembros designados, relaciones ancho-espesor, esbeltez de riostras y separación de D1.2
│   ├── bracing.py               Apéndice 6: arriostres de cada elemento por tramo (estaciones de ETABS), con D1.2 y D1.2c; informativo
│   └── validation.py            validación de caso y sección
├── engine.py                    una comprobación por demanda (D/E por P, F por Mx_3/My_2 o w/z, G por Vy_2/Vx_3),
│                                interacción H si actúan juntas fuerza axial y flexión → estado
├── materials.py                 catálogo de aceros src/structurelab_hfs/data/Materiales.xlsx (nombre, Fy, Fu)
├── execution.py                 ejecución en memoria de un caso o un lote (para CLI y web), con sus cantidades
├── design.py                    diseño: las N opciones más baratas de una hoja que cumplen, verificadas con execution
├── etabs.py                     plantillas de ETABS, la única entrada: cases (fuerzas, condición, temperaturas) desde los Excel
├── data/                        catálogos del paquete: sections.xlsx y Materiales.xlsx
├── reporting/                   memoria de cálculo, sin recalcular: document (modelo), text, pdf y glossary (nombres, unidades y literales)
└── run.py                       CLI y calculate() (rechaza lo que no es plantilla; escribe JSON, memoria y PDF en results/; consola: solo rutas)
```

## Repositorio

```text
examples/<norma>/acero/<hoja>/, compuestos/<tipo>/  plantillas del usuario, LEEME.md y pruebas/ (copia congelada)
examples/etabs/                                     los 7 Excel de ETABS del proyecto (fuerzas de vigas, columnas y diagonales, últimas
                                                    y servicio; Combinaciones), con LEEME.md y pruebas/
results/                                            salida generada, ignorada: misma estructura de examples/, una carpeta por entrada
docs/formatos/                                      campos de entrada y salida (acero.md, compuestos.md)
docs/chapter-*.md, appendix-4.md, design-guides.md  alcance, verificación y decisiones de cada capítulo
tests/frozen_examples.py                            única fuente de las rutas de los ejemplos congelados
tests/oracles/, tests/fixtures/                     oráculos independientes y sus referencias congeladas
references/                                         PDF de la norma y las guías, locales e ignorados
```

## Flujo

1. `engine.run(case)` valida el caso (`E = 200000 MPa`) y obtiene la sección del
   catálogo o la construye (macizos).
2. `domain/coverage.required_obligations` enumera los estados límite que el capítulo
   E exige para esa familia y esas longitudes. No importa `domain/compression`.
3. `domain/compression.compression_strength` clasifica (B4.1a), selecciona los modos
   aplicables, calcula cada uno con `codes/aisc_360_22/compression.py` y conserva
   todos; gobierna el menor Pn (E1).
4. `coverage.discharge` cruza obligaciones y modos. Si falta alguno, el estado es
   `INCOMPLETE`; si no, `PASS` o `FAIL` según `|P| / disponible`.

Los ángulos dobles leen su ángulo simple componente a través de la función
`catalog` que el motor pasa a `compression_strength` y `flexure_strength` (J del componente en F9).

Un dominio sin datos o sin decisión ingenieril lanza `RuleNotImplementedError` o
`IncompleteSectionDataError`; el motor lo convierte en `INCOMPLETE` con el motivo.

## Responsabilidades (una fuente de verdad por concepto)

| Concepto | Propietario |
| --- | --- |
| Ecuaciones D2-1, D2-2, D3-1, φt | `codes/aisc_360_22/tension.py` |
| Ecuaciones E3-2…E7-7, φc, λr | `codes/aisc_360_22/compression.py` |
| Estados límite de tracción y modo gobernante | `domain/tension.py` |
| Ecuaciones F2–F13.1, φb, λp/λr (B4.1b), Se de F7 | `codes/aisc_360_22/flexure.py` |
| Propiedades de una I armada por placas (A, I, S, Z, J, Cw, centro de corte; hc, hp, Sxc, Sxt del ala comprimida) | `sections/geometry.py` |
| Sección de F por familia y eje, estados límite de flexión | `domain/flexure.py` |
| Ecuaciones G2-1…G6-1, Cv1, Cv2, φv | `codes/aisc_360_22/shear.py` |
| Sección de G por familia y dirección del cortante | `domain/shear.py` |
| Ecuaciones H1-1a/b, H1-2, H2-1, H4-1 | `codes/aisc_360_22/interaction.py` |
| Qué chequeos interactúan y con qué resistencias | `domain/interaction.py` |
| Fórmulas que solo aparecen en una Design Guide | `codes/aisc_dg06/`, `codes/aisc_dg38/` |
| Ecuaciones I2 a I5, I8.2, φ del Capítulo I, bloques de tensiones | `codes/aisc_360_22/composite.py` |
| Ecuaciones de los Apéndices 2, 4 y 6 | `codes/aisc_360_22/appendix_<n>.py` |
| Arriostres de cada elemento (Apéndice 6, D1.2c) | `domain/bracing.py` |
| Selección por tipo de miembro compuesto, geometría y requisitos del Capítulo I | `domain/composite/` |
| Muros en C, vigas de acoplamiento y revisiones de incendio de la guía | `domain/speedcore.py` |
| Propiedades a temperatura y alcance del método simple (Apéndice 4) | `domain/fire.py` |
| Coherencia de datos del catálogo (r = √(I/A), S = I/c) | `domain/validation.py` |
| Elementos B4.1a por familia, selección de modos, E7 por modo | `domain/compression.py` |
| Estados límite obligatorios (comprobación independiente) | `domain/coverage.py` |
| Hojas, cabeceras y unidades del catálogo; b/tdes, h/tdes, D/t de PTE | `sections/loader.py` |
| Decisión PASS/FAIL/INCOMPLETE | `engine.py` |
| Rigideces elásticas, efectivas y para método directo | `domain/stiffness.py` |
| Requerimientos técnicos de materiales y geometría | `domain/requirements.py` |
| Presentación de la memoria de cálculo | `reporting/document.py`, `reporting/text.py`, `reporting/pdf.py` |
| Nombres en palabras y literales de la memoria | `reporting/glossary.py` |

Ninguna interfaz (CLI, futura web) calcula capacidades ni acepta fuerzas propias: todas llaman a `run.calculate`, que lee
la plantilla de ETABS y ejecuta `engine`.

## Cómo añadir o modificar una disposición

1. Leer el artículo en `a360-22w.pdf` y las erratas; anotar edición, ecuación,
   condiciones y unidades. Distinguir Specification, User Note y Commentary.
2. Añadir la fórmula como función pura en `codes/aisc_360_22/compression.py`,
   devolviendo el identificador de ecuación. Una función por formulación.
3. Seleccionarla en `domain/compression.py` (familia, condiciones, datos requeridos).
   Si faltan datos o una decisión, bloquear con error estructurado.
4. Si cambia qué es obligatorio, actualizar `domain/coverage.py` desde el texto
   normativo, no desde la selección.
5. Añadir el caso al oráculo `tests/oracles/chapter_e.py` (cálculo independiente),
   regenerar `tests/fixtures/chapter_e/reference.json` y ejecutar las pruebas.
6. Actualizar [chapter-e.md](chapter-e.md).
