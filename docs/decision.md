# Decisiones

Las decisiones que tomó el usuario y que AISC 360-22 no resuelve, ordenadas por tema. Hay dos clases:

- **Herramientas y formato** (organización, entrada, costo, catálogo, diseño): no son norma y se registran completas aquí.
- **Normativas**: se registran en el documento de su capítulo, junto al cálculo que afectan, como pide
  [CLAUDE.md](../CLAUDE.md). Aquí está su índice.

Una decisión nueva se agrega en su sección con su fecha. Si sustituye a otra, la anterior se marca como sustituida.

## Herramientas y formato

### Organización (O)

| Id | Decisión | Fecha |
| --- | --- | --- |
| O-1 | El repositorio se organiza como StructureLab_RC: paquete `structurelab_hfs`, reglas en `CLAUDE.md`, campos de entrada y salida en `docs/formatos/`, y cada carpeta de ejemplos con su `LEEME.md` (ejemplos y comandos) y una copia congelada en `pruebas/`, la única que leen las pruebas y la CI. | 2026-12-01 |
| O-2 | Las carpetas de ejemplos de acero llevan el nombre de la hoja de `sections.xlsx` (`W_IPE_HEA_HEB`, `C`, `L`, `2L`, `PTE_RECT`, `PTE_RED`). Las secciones sin hoja van en `armados/` y `macizos/`; los compuestos, por tipología (`rellenos`, `embebidos`, `vigas`, `muros`). | 2026-12-01 |
| O-3 | `results/` reproduce la estructura de `examples/`, con una carpeta por entrada; se ignora en Git y el motor nunca la lee. | 2026-12-01 |
| O-4 | La CLI no imprime el resultado; para eso están el JSON y la memoria en PDF. Sin opciones, escribe el JSON, la memoria en texto y el PDF en `results/`; con `--output`, `--report` o `--pdf`, solo lo pedido. La consola muestra únicamente las rutas escritas, las advertencias y los errores, en UTF-8. | 2026-12-01 |
| O-5 | En VS Code, el entorno `.venv` se activa solo en cada terminal (`.vscode/settings.json`). | 2026-12-01 |
| O-7 | En los capítulos de revisión de capacidad (hoy 7 a 10) de la memoria: la condición en el segundo nivel, la dirección en el tercero y cada estado límite revisado («ELR #n», numerado de nuevo en cada dirección) en el cuarto, con una tabla de cinco columnas (parámetro, símbolo, valor, unidad, referencia normativa). Se eliminan «Disposiciones aplicadas» y la tabla resumen de estados límite. | 2026-12-02 |
| O-8 | El PDF de la memoria tiene el aspecto de StructureLab_RC: fuente, tamaños, colores, espaciado y tablas. | 2026-12-02 |
| O-9 | Capítulos de la memoria desde 2026-12-04: 5 revisión sísmica (AISC 341-22), antes la sección 4.3; 11 arriostramientos (Apéndice 6); 13 peso, área superficial y costo, antes de 14 índices DCR. | 2026-12-04 |
| O-6 | Ejes y signos de ETABS en entrada, salida y memoria; nombres dobles como `Lx_3` o `My_2` ([axes.md](axes.md)). | 2026-11-06 |

### Entrada (E)

| Id | Decisión | Fecha |
| --- | --- | --- |
| E-1 | Toda entrada JSON declara `classification`: `member_role`, `seismic_level` y `system` de AISC 341-22, con nivel y sistema coherentes. De ella salen los requisitos de AISC 341-22 ([aisc-341.md](aisc-341.md)). | 2026-12-01 |
| E-2 | Sistemas y niveles de AISC 341-22 (capítulos E a H), corregidos el 2026-12-03: se retiran C-OCBF, C-BRBF y C-SPW, que no existen, y se agregan OCCS, SCCS, C-PRMF, C-OBF, C-OSW, C-SSW, C-PSW/CE y CC-PSW/CF. C-PRMF es intermedio. Sustituye a la lista del 2026-12-02. | 2026-12-03 |
| E-7 | Nivel `nsrs`: miembro fuera del sistema de resistencia sísmica, al que no se le aplica AISC 341-22. Va solo con `GRAVITY`, que ya no admite otro nivel. `none` queda para NOT_DETAILED (R = 3). | 2026-12-03 |
| E-8 | Campos condicionales de la clasificación, obligatorios donde la norma los necesita y rechazados en los demás: `brace_configuration` (riostras de sistemas arriostrados y, desde 2026-12-04, vigas de SCBF y BRBF, para D1.2), `special_segment` (cordones y diagonales de STMF) y `link_length` (enlaces de EBF y C-EBF). | 2026-12-03 |
| E-3 | `quantities.fabricated_length` es la única longitud del miembro tal como se fabrica. La usan el peso, el área, el costo y la nota de D1 (L/r ≤ 300). Sustituye a `tension.fabricated_length`. | 2026-12-02 |
| E-4 | La tracción admite `tension.An` (mm²) o `tension.An_Ag` (relación An/Ag, con An = (An/Ag)·Ag de cada perfil), una de las dos. | 2026-12-01 |
| E-5 | `serviceability` conserva las dos luces. `actual_span` es la luz real y solo se reporta; `effective_span` es la L de los límites L/n (por ejemplo, 2·L en un voladizo). | 2026-12-02 |
| E-6 | Las deflexiones pueden venir de otro perfil (`serviceability.reference_section`): se escalan por Ix_ref/Ix, en flexión elástica respecto del eje 3. Un perfil revisado sin Ix deja la deflexión «no evaluada». | 2026-12-01 |

### Peso, área superficial y costo (C)

| Id | Decisión | Fecha |
| --- | --- | --- |
| C-1 | Peso = W·L, con `W` (kg/m) del catálogo. Área superficial = PB·L, con `PB` (perímetro AISC para pintura), sin los extremos. Una sección definida en la entrada declara `weight_per_m` y `perimeter`; un perfil del catálogo no los admite. | 2026-12-01 |
| C-2 | Costo = peso × costo por kg + área × (tratamiento superficial + anticorrosivo + acabado), los tres por m². La moneda es un texto. El costo es opcional en verificación y obligatorio en diseño. | 2026-12-01 |
| C-3 | Si faltan `W` o `PB`: con `cost`, o en diseño, es un error (`QUANTITIES_DATA_MISSING`). Sin `cost` es una advertencia que explica qué dato falta, en el JSON, en el capítulo 13 de la memoria y en la consola; el resto del cálculo no cambia. Sustituye al error sin `cost`. | 2026-12-02 |
| C-4 | El `PB` de los ángulos dobles sale de la L componente. Con separador es 2·PB. En contacto es 2·PB − 2·ancho del ala espalda con espalda (la larga en LLBB y en alas iguales, la corta en SLBB). | 2026-12-02 |
| C-5 | El `PB` de los PTE (hojas `PTE_RECT` y `PTE_RED`) lo llena el usuario. | 2026-12-02 |
| C-6 | La memoria trae peso, área y costo en un capítulo final (el 12) y el costo en la primera hoja, junto a los DCR. | 2026-12-01 |

### Catálogo (K)

| Id | Decisión | Fecha |
| --- | --- | --- |
| K-1 | Cada hoja de `sections.xlsx` tiene la columna `disponibilidad` (`Disponible` o `No disponible`); otro valor, o una celda vacía, es un error del catálogo. Empezó toda en `No disponible`, y el usuario marca los perfiles disponibles. | 2026-12-01 |
| K-2 | Se borran las filas plantilla `PTEXXmm` de la hoja `PTE_RECT`. | 2026-12-02 |
| K-4 | `Materiales.xlsx` trae Ry y Rt de la Tabla A3.2 de AISC 341-22. Los aceros que la tabla distingue por producto (A36, A572, A709, A588) toman el valor de perfiles laminados, también para las placas de una I armada: en A36 eso da Ry = 1,5 en lugar de 1,3, del lado conservador en los límites ancho-espesor. | 2026-12-03 |
| K-3 | El catálogo se edita con Excel, que conserva las fórmulas y sus valores calculados; openpyxl los perdería. | 2026-12-01 |

### Diseño (DS)

| Id | Decisión | Fecha |
| --- | --- | --- |
| DS-1 | Un diseño es una verificación sin `section_name` y con `design = {family, options}`. `family` es una hoja de `sections.xlsx`. Las cargas se declaran y se revisan con todos los capítulos: el perfil que gana sale de ahí, sin criterios por tipo de miembro. | 2026-12-01 |
| DS-2 | La búsqueda va del perfil más barato al más caro, primero los usualmente disponibles. Los no disponibles solo completan la lista si no hay N disponibles que cumplan. Para en cuanto tiene N opciones. | 2026-12-01 |
| DS-3 | Salen N memorias, una por opción (`<nombre>_opcion<k>_<perfil>`), y un resumen JSON. | 2026-12-01 |
| DS-4 | La búsqueda se limita por la familia; los límites de dimensiones quedan pendientes. | 2026-12-01 |
| DS-5 | En diseño, los datos que dependen del perfil se dan de forma que valgan para todos los candidatos: `tension.An_Ag` y `serviceability.reference_section`. | 2026-12-01 |
| DS-6 | Un diseño de 2L declara `design.separation` en mm: 0 (contacto), 9.5, 19.1 o 38.1, con ±0.5 mm. `design.back_to_back` (`long` o `short`) es opcional; si se omite, compiten las dos orientaciones. | 2026-12-02 |

### Solicitaciones desde ETABS (ET)

| Id | Decisión | Fecha |
| --- | --- | --- |
| ET-1 | Una plantilla es una entrada normal sin `cases`, con `etabs = {forces, combinations, unique_names}`; las rutas son relativas a la plantilla. Los Excel de ejemplo están en `examples/etabs/` (ET-13). | 2026-12-02 |
| ET-2 | Cada fila es un case: todas las estaciones de todas las combinaciones elegidas de todos los Unique Name declarados; Max y Min son dos casos. | 2026-12-02 |
| ET-3 | Las combinaciones se eligen con un Excel aparte (hoja `Combinaciones`: `Combinacion`, `Tipo`, `Usar`), como en StructureLab_RC. Las de la tabla que no entran se nombran. Desde 2026-12-03 (ET-13), una Última con `Usar = Sí` sin filas de los elementos declarados se omite con advertencia; es error si solo algunos de ellos la tienen. | 2026-12-02 |
| ET-4 | La tabla de servicio todavía no se usa; la verificación es LRFD. | 2026-12-02 |
| ET-5 | El analista garantiza que los Unique Name declarados se unifican en un único perfil con características exactamente iguales. Solo se comparan sus longitudes, y si difieren más de 1 % se advierte. | 2026-12-02 |
| ET-6 | La memoria es la unión de las memorias de cada Unique Name, una tras otra, cada una idéntica a la de un solo elemento. En diseño, cada opción cumple todas las estaciones de todos los elementos y su memoria es la unión de las de todos. | 2026-12-02 |
| ET-8 | Sin `flexure.Cb` declarado, cada case lleva el Cb de F1-1 de su combinación en su tramo no arriostrado (tramos de Lb = min(Ly_2, Lz_1) desde la estación 0). Un Cb declarado manda (decisión normativa DF-21 en el [Capítulo F](chapter-f.md#decisiones)). | 2026-12-02 |
| ET-7 | Los ejes y signos son los de ETABS, sin conversión; las unidades se leen de la tabla y deben ser m, kN y kN-m. `T` produce una advertencia, porque H3 no está programada. | 2026-12-02 |
| ET-9 | Toda solicitación viene de las tablas de ETABS: la plantilla es la única entrada JSON (CLI y futura web). Se rechaza una entrada sin `etabs` y una plantilla con `cases`, `name`, fuerzas, `condition` o `fire`. El motor interno (`SteelCase`, `execute_payload`) se conserva para el importador y las pruebas. Las deflexiones y las fuerzas de los anclajes siguen siendo datos del analista. | 2026-12-03 |
| ET-10 | La condición de cada combinación sale de la columna obligatoria `Condicion` del Excel de combinaciones: `Última`, `Sobrerresistencia`, `Construcción` o `Incendio`. Las temperaturas de incendio van en las columnas `T acero (°C)`, `T concreto (°C)` y `T barras (°C)`, y los perfiles por capas, en la hoja `Temperaturas por capas`. | 2026-12-03 |
| ET-11 | Una combinación de sobrerresistencia se revisa como una última (capítulos D a I y AISC 341-22) y la memoria la presenta en su propia sección; las revisiones de AISC 341-22 que la exigen se incorporan por la hoja de ruta. En construcción, la P de la tabla no se usa (I3.1b) y se advierte. | 2026-12-03 |
| ET-13 | Las solicitaciones de todos los miembros de un proyecto van en 7 Excel, en `examples/etabs/` en los ejemplos: fuerzas de vigas, columnas y diagonales, de últimas y de servicio, y un `Combinaciones.xlsx`. Cada plantilla indica el archivo de fuerzas, el de combinaciones y sus Unique Name. En los ejemplos, la tabla de servicio de columnas y diagonales (y las filas sintéticas de vigas) repite la de últimas. | 2026-12-03 |
| ET-12 | Los ejemplos de `examples/aisc_360_22/` son plantillas que leen los Excel del proyecto de `examples/etabs/` (ET-13). Las de trabajo leen la viga 351 del modelo real; los Excel de trabajo solo tienen ese modelo (decisión del usuario, 2026-12-04; las 5 I armadas llevan `tension` An/Ag = 1, U = 1). Las copias de `pruebas/` leen elementos sintéticos (`Story` = `Sintético`, Unique Name 1001 en adelante) con sus combinaciones, en `examples/etabs/pruebas/`. Los ejemplos cuyos cases cambiaban la sección, las longitudes o datos del compuesto se separaron en una plantilla por miembro; los cases del Apéndice 8.1 se retiraron con él. | 2026-12-03 |

### AISC 341-22 (S)

Las decisiones de AISC 341-22 están en [aisc-341.md](aisc-341.md#decisiones) (DS341-1 a DS341-13).

## Normativas (índice)

Cada decisión está en la sección «Decisiones» de su documento, con su texto completo.

| Documento | Decisiones |
| --- | --- |
| [Capítulo D](chapter-d.md#decisiones) | DD-1 An y U del usuario · DD-2 P con el signo de ETABS · DD-3 radio de giro mínimo para la nota de D1 · DD-4 solo LRFD |
| [Capítulo E](chapter-e.md#decisiones-ingenieriles-vigentes) | D-1 c2 de E7-4 sin redondear · D-2 E7-7 con Ae ≤ Ag · D-3 TB de los W siempre calculado · D-4 ancho de paredes de PTE · D-5 ra de ángulos en E5 · D-6 E = 200 000 MPa · D-7 PTE con Lz_1 mayor, sin Cw · D-8 y D-9 ángulo simple en E4 · D-10 y D-11 ángulo doble (J y separación) · D-12 esbeltez modificada de E6 · D-13 solo LRFD · D-14 ángulo simple fuera de E5 |
| [Capítulo F](chapter-f.md#decisiones) | DF-1 etapa 1 sin ángulos · DF-2 Cb del usuario · DF-3 agujeros en el ala traccionada · DF-4 demandas por separado · DF-5 Se de F7-3 · DF-6 PTE solo en el eje mayor · DF-7 Sx, Sy de PTE_RED en mm³ · DF-8 ángulo simple en ambos ejes · DF-9 parte comprimida por el signo · DF-10 alas verticales de 2L por LLBB/SLBB · DF-11 factor 0,80 de F10 · DF-12 βw del catálogo · DF-13 Lb sale de lengths · DF-14 F7.4 en el eje mayor · DF-15 a DF-19 F4, F5, F6 e I armadas · DF-20 ángulo simple en ejes principales · DF-21 Cb de F1-1 con ETABS |
| [Capítulo G](chapter-g.md#decisiones) | DG-1 sin rigidizadores por defecto · DG-2 Lv opcional en G5 · DG-3 G3 por ángulo en 2L · DG-4 macizos por G4 · DG-5 convención de ETABS · DG-6 rigidizadores · DG-7 Ist ≥ Ist1 siempre · DG-8 Ist de las placas del rigidizador |
| [Capítulo H](chapter-h.md#decisiones) | DH-1 etapas · DH-2 amplificación de Cb · DH-3 Pr y Mr de segundo orden del usuario · DH-4 H4 solo con tracción · DH-5 el cortante no entra en H1 ni H2 · DH-6 H2-1 con el Mc gobernante · DH-7 sustituida por DF-20 · DH-8 ángulo simple con compresión y momentos |
| [Capítulo I](chapter-i.md#decisiones) | DI-1 alcance · DI-2 rellenos rectangulares · DI-3 bloqueos · DI-4 Kc = 1 · DI-5 I4-1 · DI-6 embebidos a cortante · DI-7 vigas · DI-8 ductilidad de la conexión · DI-9 compresión · DI-10 límites métricos · DI-11 muros en I5 · DI-12 Método 2 · DI-13 I8 · DI-14 sección controlada por tracción · DI-15 C-I1-1 · DI-16 rigideces de servicio · DI-17 cajones · DI-18 muros en C · DI-19 incendio de muros · DI-20 rigideces en la memoria · DI-21 requerimientos técnicos · DI-22 interacción y diagramas · DI-23 transferencia de carga · DI-24 conectores de vigas · DI-25 colado del concreto · DI-26 casos por condición · DI-27 ejemplos · Apéndice 8.1 retirado (2026-12-03) |
| [Apéndice 4](appendix-4.md#decisiones) | DA4-1 embebidos · DA4-2 compresión con modos torsionales · DA4-3 flexión fuera de A-4-13 · DA4-4 viga compuesta · DA4-5 barras de un relleno · DA4-6 sin amplificar Cb · DA4-7 A-4-10M · DA4-8 compuestos fuera de 4.2.4d · DA4-9 una temperatura por material, siempre declarada · DA4-10 compresión de muros en C · DA4-11 cortante con campo de tensión |
| [Apéndice 6](appendix-6.md#decisiones) | DA6-1 hay arriostres si L última < L fabricada · DA6-2 6.2, 6.3 o 6.4 por solicitación · DA6-3 Pr y Mr por tramo · DA6-4 Lbr no menor que la longitud que desarrolla Pr o Mr · DA6-5 todos los tipos · DA6-6 Cd y Mr/Cb · DA6-7 βsec · DA6-8 alcance por familia |
