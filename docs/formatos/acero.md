# Formato de entrada y salida: miembros de acero

Campos comunes a todos los miembros, de acero o compuestos. Los propios de los compuestos (capítulo I) están en
[compuestos.md](compuestos.md). Unidades de entrada: mm, MPa, kN y kN·m. Ejemplos: [examples/](../../examples/README.md).

## Ejes y signos

Ejes y signos de ETABS ([detalle](../axes.md)):

- Ejes: el 1 va a lo largo del miembro, el 2 es y (vertical de la sección) y el 3 es x (horizontal).
- Signos: `P > 0` es tracción, `Mx_3 > 0` comprime la cara +2 y `My_2 > 0` comprime la cara +3.
- La parte comprimida sale del signo, sin campo propio: el ala de una I, las alas o la punta de un ángulo, el lado del
  muro en C o el sentido de la viga compuesta.

## Estructura del archivo

**Un archivo por miembro: una plantilla de ETABS** ([etabs.md](etabs.md)).

- **Miembro:** los campos de nivel superior lo describen: perfil, material, `tension`, E5/E6 y las longitudes,
  `lengths: {ultimate: {Lx_3, Ly_2, Lz_1}, construction: {Lx_3, Ly_2, Lz_1}}`.
- **Solicitaciones:** salen solo de las tablas de ETABS del bloque `etabs`: fuerzas, condición de cada combinación y
  temperaturas de incendio (decisión del usuario, 2026-12-03). El JSON no lleva `cases` ni fuerzas.
- **Segundo orden:** Pr y Mr deben venir de un análisis de segundo orden (capítulo C, decisión DH-3).

```json
{
  "classification": {"member_role": "column", "seismic_level": "special", "system": "SMF"},
  "section_name": "W14X90",
  "material": "ASTM A572 Gr 50",
  "flexure": {"tension_flange_holes": false},
  "lengths": {"ultimate": {"Lx_3": 4000, "Ly_2": 4000, "Lz_1": 4000}},
  "etabs": {"forces": "Element Forces.xlsx", "combinations": "Combinaciones.xlsx", "unique_names": ["351"]}
}
```

## Campos

| Campo | Descripción |
| --- | --- |
| `classification` | Obligatoria en toda entrada JSON ([detalle](#clasificación-del-miembro)): `member_role`, `seismic_level` y `system`. |
| `section_name` | Nombre del catálogo `src/structurelab_hfs/data/sections.xlsx` (base AISC v16 métrica + PTE), o un nombre libre con `custom_section` o con un compuesto que construye su sección (`wall`, `c_wall`, `box`, `coupling_beam`). |
| `material` | Nombre de un acero de `src/structurelab_hfs/data/Materiales.xlsx`, por ejemplo `"ASTM A36"`; de él salen Fy y Fu. Un JSON no admite Fy ni Fu numéricos, ni un nombre que no esté en el catálogo. Las barras (`Fysr`) y los pernos (`Fu`) se indican en su propio bloque. |
| `etabs` | Obligatorio: `forces`, `combinations` y `unique_names` ([etabs.md](etabs.md)). De cada fila salen `P`, `Mx_3`, `My_2`, `Vy_2` y `Vx_3` (columnas P, M3, M2, V2 y V3), su condición y sus temperaturas. |
| `lengths.Lx_3/Ly_2/Lz_1` | Longitudes no arriostradas para pandeo respecto de x, de y y torsional, por condición (`ultimate`, `construction`). Obligatorias en compresión. |
| `factors.Kx_3/Ky_2/Kz_1` | Factores K (1 por defecto). `xa_3` y `ya_2` son el desplazamiento del arriostramiento respecto del centro de corte (E4(d)/(e)). |
| `tension` | Datos de tracción, que aporta el usuario: `An` (área neta, B4.3b, mm²) o `An_Ag` (relación An/Ag, 0 < An/Ag ≤ 1, con An = (An/Ag)·Ag de cada perfil; obligatoria en diseño), uno solo; y `U` (Tabla D3.1). La longitud de la nota de D1 es `quantities.fabricated_length`. |
| `heel` | Ángulos con flexión: `axis_2` y `axis_3` (`+`/`-`) dicen a qué lado de cada eje queda el talón. En ángulos dobles, `axis_2` es el lado del dorso. Junto con el signo de los momentos define la parte comprimida. |
| `single_angle_e5` | Ángulos simples comprimidos sin momentos: configuración E5(a)/(b), ala conectada, `L` entre puntos de trabajo y las condiciones E5(1)–(3). Fuera de E5 se omite: la excentricidad se da como `Mx_3` y `My_2`, que H2 combina en los ejes principales. |
| `double_angle_e6` | Obligatorio en ángulos dobles (E6.1): `connectors` (`snug_tight`, `welded`, `pretensioned`), separación `a` entre conectores (mm) y `end_connection_welded_or_pretensioned`. El contacto o los separadores se leen del nombre AISC (`2L4X4X1/4` frente a `2L4X4X1/4X3/4`). |
| `serviceability` | Deflexiones: `actual_span`, `effective_span` (la L de los límites), `deflections` y `limit_divisors` con `live_short`, `dead_short` y `total_long`. Opcional `reference_section` (obligatorio en diseño): el perfil del catálogo con el que se calcularon; cada perfil las escala por Ix_ref/Ix (flexión elástica respecto del eje 3). Exceder L/n se reporta pero no cambia el estado. |
| `flexure` | `Cb` (1.0 si se omite). Lb sale de `lengths`: en el eje x es min(Ly_2, Lz_1) y en el eje y, min(Lx_3, Lz_1). `tension_flange_holes` es obligatorio en I y canales en el eje x; `Afn` en mm². En ángulos simples, `lateral_torsional_restraint` (`none`, `at_max_moment`, `continuous`; ejes geométricos). `tension_cb_amplification` (H1.2) es opcional. |
| `shear` | `Lv` (mm, opcional; PTE redondos, G5-2a) y `panel` (`interior`/`end`, obligatorio con rigidizadores y a/h ≤ 3: G2.2 o G2.3). |
| `stiffeners` | Rigidizadores transversales del alma de I y canales: `a`, `b`, `t`, `arrangement` (`pair`/`single`), `material` (nombre del catálogo) y, para el panel extremo, `end` (`b`, `t`, `arrangement`, `e`). Activan kv de G2-5, el campo de tensión y los requisitos de G2.4 ([detalle](../chapter-g.md)). |
| `custom_section` | `SOLID_RECTANGULAR` (`H`, `B`), `SOLID_CIRCULAR` (`diameter`) o `I_BUILT_UP`, una I armada soldada con `d`, `tw`, `flange_plus2` y `flange_minus2` (`b` y `t` de las alas de las caras +2 y −2). Sus propiedades salen de las placas ([F4 y F5](../chapter-f.md)). |
| `tau_b` | Solo miembros compuestos ([compuestos.md](compuestos.md)). En los de acero, τb es siempre 1.0 (C2.3(c)) y otro valor se rechaza. |
| `composite` | Capítulo I ([compuestos.md](compuestos.md)). |
| `quantities` | Opcional en verificación, obligatorio en diseño: `fabricated_length`, la longitud del miembro tal como se fabrica (mm), para el peso, el área superficial y la nota de D1 (L/r ≤ 300). Un perfil del catálogo usa sus columnas `W` (kg/m) y `PB` (perímetro a pintar, mm); si faltan y se pide `cost`, es un error; sin `cost`, es una advertencia (JSON, memoria y consola) que dice qué dato falta. Una sección definida en la entrada (`custom_section`, muros, cajones) declara además `weight_per_m` (kg/m) y `perimeter` (mm), que un perfil del catálogo no admite. |
| `cost` | Opcional en verificación, obligatorio en diseño; requiere `quantities`. `currency` (texto, p. ej. `COP`), `steel_per_kg`, `surface_treatment_per_m2`, `anticorrosive_per_m2` y `finish_per_m2`. |

## Salida

`python -m structurelab_hfs.run <entrada.json>` escribe el resultado en JSON y la memoria en texto y PDF en `results/`,
con la estructura de carpetas de `examples/`: por ejemplo, `results/aisc_360_22/acero/W_IPE_HEA_HEB/w_shape/w_shape.json`,
`.txt` y `.pdf`. Una entrada fuera de `examples/` va a `results/<nombre>/`. El resultado no se imprime: la consola solo
muestra las rutas escritas. Con `--output`, `--report` o `--pdf` se escribe solo lo pedido, en `results/` o en la ruta
indicada.

### Resultado

- **Por combinación:** cada combinación da un resultado. El archivo da además el estado global y la combinación
  `governing`, la de mayor relación demanda/capacidad.
- **`status`, `ratio`, `errors`:** `status` vale `PASS`, `FAIL` o `INCOMPLETE`; `ratio` es la relación máxima.
- **`checks`:** una comprobación por demanda (`axial`, `flexure_x_3`, `flexure_y_2`, `flexure_w`, `flexure_z`,
  `shear_y_2`, `shear_x_3`). Se añade `interaction` (capítulo H o I5) cuando actúan juntas la fuerza axial y la flexión, o
  la flexión en dos ejes.
- **Campos de cada comprobación:** `chapter`, `demand`, `capacity` (φRn), `ratio`, `status`, `obligations` y `result`.
- **Contenido de `result`:**
  - `classification` y `provisions`;
  - `modes`, con Fe, Fn, el área, Pn y las ecuaciones de cada modo;
  - `governing_mode`, `Pn_kN` y `available_kN` (φPn, LRFD);
  - `notes` y `limitations`.
- **Dominio no soportado o datos faltantes:** la salida es `INCOMPLETE` con el motivo, nunca una resistencia supuesta.
- **`station`** (entrada de cada combinación, la escribe el importador): elemento, combinación con su paso y estación (m).
- **`bracing`** (en el primer case de cada elemento): Apéndice 6, la resistencia y la rigidez requeridas de los arriostres por
  dirección (`lateral_2`, `lateral_3`, `torsional`) y tipo (`panel`, `point`), cada una con su combinación, posición, Pr, Mr, Cd y
  Lbr; con D1.2, `seismic_Mr_kNm`, y con D1.2c, `hinge`. Informativo: no cambia el estado ([detalle](../appendix-6.md)).

### Memoria de cálculo

Una memoria por miembro, no por combinación: cada revisión muestra la combinación de mayor DCR y dice cuál es.

- **Capítulos:** 1 materiales, 2 geometría, 3 solicitaciones, 4 requerimientos técnicos, 5 revisión sísmica (AISC 341-22),
  6 servicio, 7 compresión, 8 tracción, 9 cortante, 10 flexión, 11 arriostramientos (Apéndice 6), 12 torsión, 13 peso,
  área superficial y costo, 14 índices DCR.
- **Revisiones de los capítulos 7 a 10** (compresión, tracción, cortante y flexión):
  - **Segundo nivel, la condición:** 7.1 últimas, 7.2 sobrerresistencia o incendio; en 9 y 10, construcción, últimas,
    sobrerresistencia e incendio.
  - **Tercer nivel, la dirección:** respecto de x (eje 3), de y (eje 2), torsional (eje 1), axial (eje 1) o pandeo local.
    En cortante y flexión, la dirección es el eje de la revisión.
  - **Cuarto nivel, cada estado límite revisado:** «7.1.1.1 ELR #1: Pandeo por flexión (FB)». La numeración ELR
    reinicia en cada dirección.
  - **Tabla de cada ELR**, con todos sus parámetros calculados, en cinco columnas: parámetro, símbolo, valor, unidad y
    referencia normativa (el literal o la ecuación del documento con que se calculó).
  - **Cierre de cada revisión:** estado límite gobernante, resistencia de diseño, verificación (demanda/capacidad) y
    resultado. Siguen las obligaciones del capítulo.
  - **Lo que no se repite:** no hay «Disposiciones aplicadas» ni tabla resumen de estados límite, porque cada ELR trae
    su detalle.
- **PDF:** el aspecto de StructureLab_RC.
  - Segoe UI (o la fuente TrueType disponible), con tamaños de 14 (título), 11, 9, 8 y 7,5 puntos (títulos) y 7 (cuerpo).
  - Un azul oscuro de acento para los títulos, las reglas y el encabezado de las tablas, con filas alternas sombreadas y
    bordes finos.
  - Barra de resultado a todo el ancho y resumen de la primera hoja en viñetas.

- **Capítulos (siempre doce):**
  1. propiedades de los materiales;
  2. propiedades geométricas (geometría y rigideces elásticas, efectivas y para método directo);
  3. solicitaciones (últimas, construcción, incendio y deflexiones);
  4. requerimientos técnicos;
  5. funcionalidad y servicio;
  6. compresión;
  7. tracción;
  8. cortante;
  9. flexión;
  10. torsión;
  11. índices DCR, con la interacción de I5 y el diagrama de interacción de los compuestos;
  12. peso, área superficial y costo del perfil (datos de oficina, no de la norma).

  Cortante y flexión se dan en construcción, últimas e incendio, respecto de los ejes X e Y.
- **Primera hoja:** el resultado, el DCR de cada revisión y, con `quantities` y `cost`, el costo del perfil con su peso y
  su área superficial.
- **Requerimientos:** un requerimiento obligatorio que no se cumple impide el PASS.
- **Lo que no se calcula:** lo que no corresponde al miembro dice «No aplica»; lo que el programa no calcula dice «Falta
  implementación».
- **Símbolos y valores:** cada símbolo lleva su nombre en palabras y cada valor calculado, la cita literal del documento
  de referencia.
- **PDF:** necesita el extra `pdf` (`pip install -e ".[pdf]"`, incluido en `dev`). Usa una fuente Unicode del sistema
  (DejaVu Sans, Segoe UI o Arial) para φ, λ y Σ; sin ella, usa Helvetica con los símbolos escritos en letras.

## Clasificación del miembro

Obligatoria en toda entrada JSON, de verificación o de diseño (decisión del usuario, 2026-12-01). De ella salen los
requisitos de AISC 341-22 de la primera etapa ([detalle](../aisc-341.md)): relaciones ancho-espesor de miembros de
ductilidad alta y moderada (D1.1, Tablas D1.1a y D1.1b) y esbeltez de riostras. Son obligatorios: uno incumplido impide el
PASS y, en diseño, descarta el perfil.

| Campo | Valores |
| --- | --- |
| `member_role` | `beam`, `column`, `brace`, `link` (enlace de EBF), `collector`, `truss_chord`, `truss_web`, `purlin`, `girt`, `wall`, `coupling_beam` |
| `seismic_level` | `special` (especial, DES), `intermediate` (intermedio o moderado, DMO), `ordinary` (ordinario, DMI), `none` (sistema no detallado sísmicamente, R = 3) y `nsrs` (miembro fuera del sistema de resistencia sísmica: no se le aplica AISC 341-22) |
| `system` | Acero: `OMF`, `IMF`, `SMF`, `STMF`, `OCCS`, `SCCS`, `OCBF`, `SCBF`, `EBF`, `BRBF`, `SPSW`. Compuestos: `C-OMF`, `C-IMF`, `C-SMF`, `C-PRMF`, `C-OBF`, `C-SCBF`, `C-EBF`, `C-OSW`, `C-SSW`, `C-PSW/CE`, `C-PSW/CF`, `CC-PSW/CF` (capítulos E a H de AISC 341-22). Además `NOT_DETAILED` (R = 3) y `GRAVITY` |
| `brace_configuration` | Obligatorio en las riostras (`brace`) de OCBF, SCBF, EBF, BRBF, C-OBF, C-SCBF y C-EBF: `V`, `inverted_V`, `X`, `single_diagonal` o `K`. También en las vigas (`beam`) de SCBF y BRBF: la configuración de las riostras que llegan a la viga; en `V` o `inverted_V` la viga se arriostra por D1.2a (F2.4b, F4.4a) |
| `special_segment` | Obligatorio en cordones y diagonales (`truss_chord`, `truss_web`) de STMF: si el miembro está en el segmento especial (E4.5d) |
| `link_length` | Obligatorio en enlaces (`link`) de EBF y C-EBF: longitud del enlace e (mm), para la excepción de F3.5b |

- **Coherencia del nivel con el sistema:**
  - Especial: SMF, STMF, SCCS, SCBF, EBF, BRBF, SPSW, C-SMF, C-SCBF, C-EBF, C-SSW, C-PSW/CE, C-PSW/CF y CC-PSW/CF.
  - Intermedio: IMF, C-IMF y C-PRMF.
  - Ordinario: OMF, OCCS, OCBF, C-OMF, C-OBF y C-OSW.
  - `none`: NOT_DETAILED.
  - `nsrs`: GRAVITY; ese nivel solo va con GRAVITY.
- **Campos condicionales:** los tres últimos solo se declaran donde se exigen; en otro miembro se rechazan.
- **Error:** una combinación incoherente, o la falta de la clasificación, se rechaza (`CLASSIFICATION_REQUIRED`).
- **API de Python:** construir `SteelCase` directamente no la exige; sin ella no se revisa AISC 341-22.
- **Ry y Rt:** salen de `Materiales.xlsx` (Tabla A3.2). Un material sin Ry deja los requisitos sin dato (INCOMPLETO).

## Peso, área superficial y costo

No son norma y nunca cambian el estado (decisiones del usuario, 2026-12-01).

- **Peso** = W·L, con `W` (kg/m) del catálogo y L = `quantities.fabricated_length`.
- **Área superficial** = PB·L, con `PB`, el perímetro de AISC para pintura; no incluye los extremos.
- **Costo** = peso × `steel_per_kg` + área × (`surface_treatment_per_m2` + `anticorrosive_per_m2` + `finish_per_m2`),
  cada concepto por separado en el capítulo 13.
- **Datos que faltan:** sin `PB` o `W` en el catálogo, pedir el costo (o diseñar) es un error (`QUANTITIES_DATA_MISSING`),
  nunca un valor supuesto. Con la longitud sola es una advertencia que dice qué dato falta, en el JSON, en el capítulo 13
  y en la consola, y el resto del cálculo no cambia. Hoy
  no traen `PB` las hojas `PTE_RECT` y `PTE_RED` (los llena el usuario).
- **`PB` de los ángulos dobles** (hoja `2L`, decisión del usuario, 2026-12-02): sale de la L componente. Con separador
  (nombre con `X3/8`, `X3/4`...) es 2·PB de la L; en contacto, 2·PB − 2·ancho del ala espalda con espalda (el ala larga
  en `LLBB` y en alas iguales, la corta en `SLBB`), porque las caras en contacto no se pintan. En un miembro compuesto solo cuenta el acero del
  perfil.

## Diseño

Un archivo de diseño es una plantilla de verificación sin `section_name` y con `design`. Propone las N opciones más baratas
de una hoja del catálogo que cumplen (PASS) todas las combinaciones de sus tablas de ETABS; no tiene fórmulas propias: cada opción se verifica igual que
un archivo de verificación.

```json
{
  "design": {"family": "W_IPE_HEA_HEB", "options": 3},
  "material": "ASTM A572 Gr 50",
  "flexure": {"tension_flange_holes": false, "Cb": 1.14},
  "lengths": {"ultimate": {"Lx_3": 8000, "Ly_2": 2000, "Lz_1": 2000}},
  "quantities": {"fabricated_length": 8000},
  "cost": {"currency": "COP", "steel_per_kg": 6500, "surface_treatment_per_m2": 9000,
           "anticorrosive_per_m2": 18000, "finish_per_m2": 14000},
  "etabs": {"forces": "Element Forces.xlsx", "combinations": "Combinaciones.xlsx", "unique_names": ["351"]}
}
```

- **`design.family`:** el nombre de una hoja de `sections.xlsx`: `W_IPE_HEA_HEB`, `C`, `L`, `2L`, `PTE_RECT` o `PTE_RED`.
  Se pueden diseñar las que traen `PB`: hoy W, C, L y 2L; `PTE_RECT` y `PTE_RED`, cuando el usuario lo llene.
- **`design.options`:** cuántas opciones (N); sale una memoria por opción.
- **`design.separation` y `design.back_to_back`** (solo hoja `2L`): la separación entre ángulos es obligatoria, en mm:
  0 (en contacto), 9.5, 19.1 o 38.1 (±0.5 mm), los separadores de 3/8", 3/4" y 1-1/2" del catálogo. La orientación
  (`long`, alas largas espalda con espalda, LLBB; `short`, SLBB) es opcional; si se omite, compiten las dos.
- **Orden de búsqueda:** primero los perfiles usualmente disponibles (columna `disponibilidad` del catálogo, `Disponible` o
  `No disponible`), del más barato al más caro. Solo si no hay N disponibles que cumplan, se completa con los usualmente no
  disponibles, también por costo. La búsqueda para en cuanto tiene N opciones.
- **Datos que dependen del perfil:** se declaran de forma que valgan para todos los candidatos.
  - La tracción usa `tension.An_Ag`; se rechaza `An` en mm².
  - Las deflexiones llevan `serviceability.reference_section`, el perfil con el que salieron del análisis; cada
    candidato las escala por Ix_ref/Ix.
  - Los demás datos (longitudes de construcción, combinaciones de construcción e incendio, `flexure`, E5/E6) se
    declaran igual que en una verificación.
- **Lo que no admite:** `section_name`, `custom_section` y los compuestos que construyen su sección (`box`, `wall`,
  `c_wall`, `coupling_beam`). `quantities` y `cost` son obligatorios.
- **Salida:** `results/<carpetas>/<nombre>/<nombre>.json` con el resumen (`requested`, `found`, `evaluated`, `candidates` y
  cada opción con su perfil, disponibilidad, costo y resultado completo), y una memoria por opción,
  `<nombre>_opcion<k>_<perfil>.txt` y `.pdf`. La primera hoja de cada memoria dice qué opción es y si el perfil es
  usualmente disponible. Si ningún perfil cumple, el resumen sale con `found = 0`, sin memorias, y la consola lo avisa.

## Desde Python

```python
from structurelab_hfs.execution import load_engine
from structurelab_hfs.models import SteelCase

result = load_engine().run(SteelCase(
    section_name="C15X50", material={"Fy": 345}, P=-300,
    lengths={"Lx_3": 4000, "Ly_2": 1000, "Lz_1": 4000}))
print(result.status, result.capacity_kN, result.compression["governing_mode"])  # PASS 2254.31 FTB
```

La memoria se obtiene del mismo resultado, sin recalcular. Las funciones están en `structurelab_hfs.reporting`
(`document`, `text` y `pdf`):

- `report_blocks([(nombre, case, result), ...])`: arma la memoria de un miembro con sus combinaciones.
- `render_text(blocks)`: devuelve el texto.
- `pdf_bytes([blocks, ...])`: devuelve el PDF en memoria, por ejemplo para una respuesta web.
