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

**Un archivo por miembro.**

- **Miembro:** los campos de nivel superior lo describen: perfil, material, `tension`, E5/E6 y las longitudes,
  `lengths: {ultimate: {Lx_3, Ly_2, Lz_1}, construction: {Lx_3, Ly_2, Lz_1}}`.
- **Combinaciones:** `cases` las lista. Cada una aporta su demanda (`name`, `P`, `Mx_3`, `My_2`, `Vy_2`, `Vx_3`) y
  puede sobrescribir cualquier dato del miembro.
- **Varios perfiles:** cada combinación puede llevar su propio `section_name` (`multi_member.json`).
- **Segundo orden:** Pr y Mr deben venir de un análisis de segundo orden (capítulo C, decisión DH-3), salvo con
  `composite.second_order`.

```json
{
  "section_name": "W14X90",
  "material": "ASTM A572 Gr 50",
  "flexure": {"tension_flange_holes": false},
  "lengths": {"ultimate": {"Lx_3": 4000, "Ly_2": 4000, "Lz_1": 4000}},
  "cases": [
    {"name": "Combinación 1", "P": -1500, "Mx_3": 200, "My_2": -50, "Vy_2": 120}
  ]
}
```

## Campos

| Campo | Descripción |
| --- | --- |
| `section_name` | Nombre del catálogo `src/structurelab_hfs/data/sections.xlsx` (base AISC v16 métrica + PTE), o un nombre libre con `custom_section` o con un compuesto que construye su sección (`wall`, `c_wall`, `box`, `coupling_beam`). |
| `material` | Nombre de un acero de `src/structurelab_hfs/data/Materiales.xlsx`, por ejemplo `"ASTM A36"`; de él salen Fy y Fu. Un JSON no admite Fy ni Fu numéricos, ni un nombre que no esté en el catálogo. Las barras (`Fysr`) y los pernos (`Fu`) se indican en su propio bloque. |
| `P` | Fuerza axial requerida de la combinación LRFD (kN). `> 0` es tracción (capítulo D) y `< 0` compresión (capítulo E). |
| `Mx_3`, `My_2` | Momentos requeridos (kN·m) respecto de x (eje 3) y de y (eje 2), con signo (capítulo F). En ángulos simples se llevan a los ejes principales w, z cuando F10 lo exige. |
| `Vy_2`, `Vx_3` | Cortantes requeridos (kN), capítulo G. `Vy_2` va a lo largo de y (eje 2), acompaña a `Mx_3` y lo toma el alma. `Vx_3` va a lo largo de x (eje 3) y acompaña a `My_2` ([detalle](../chapter-g.md)). |
| `lengths.Lx_3/Ly_2/Lz_1` | Longitudes no arriostradas para pandeo respecto de x, de y y torsional, por condición (`ultimate`, `construction`). Obligatorias en compresión. |
| `factors.Kx_3/Ky_2/Kz_1` | Factores K (1 por defecto). `xa_3` y `ya_2` son el desplazamiento del arriostramiento respecto del centro de corte (E4(d)/(e)). |
| `tension` | Datos de tracción, que aporta el usuario: `An` (área neta, B4.3b, mm²), `U` (Tabla D3.1) y, opcional, `fabricated_length` (nota de D1). |
| `heel` | Ángulos con flexión: `axis_2` y `axis_3` (`+`/`-`) dicen a qué lado de cada eje queda el talón. En ángulos dobles, `axis_2` es el lado del dorso. Junto con el signo de los momentos define la parte comprimida. |
| `single_angle_e5` | Ángulos simples comprimidos sin momentos: configuración E5(a)/(b), ala conectada, `L` entre puntos de trabajo y las condiciones E5(1)–(3). Fuera de E5 se omite: la excentricidad se da como `Mx_3` y `My_2`, que H2 combina en los ejes principales. |
| `double_angle_e6` | Obligatorio en ángulos dobles (E6.1): `connectors` (`snug_tight`, `welded`, `pretensioned`), separación `a` entre conectores (mm) y `end_connection_welded_or_pretensioned`. El contacto o los separadores se leen del nombre AISC (`2L4X4X1/4` frente a `2L4X4X1/4X3/4`). |
| `condition` | Condición de la combinación: `ultimate` (por defecto), `construction` (acero solo; solo Mu y Vu) o `fire` (con `fire`). |
| `fire` | Temperaturas de una combinación de incendio (°C, Apéndice 4, 4.2.4d): siempre `steel_temperature` y, según el miembro, `concrete_temperature` o su perfil y `bar_temperature`. Cada material presente es obligatorio ([detalle](../appendix-4.md)). |
| `serviceability` | Deflexiones: `actual_span`, `effective_span` (la L de los límites), `deflections` y `limit_divisors` con `live_short`, `dead_short` y `total_long`. Exceder L/n se reporta pero no cambia el estado. |
| `flexure` | `Cb` (1.0 si se omite). Lb sale de `lengths`: en el eje x es min(Ly_2, Lz_1) y en el eje y, min(Lx_3, Lz_1). `tension_flange_holes` es obligatorio en I y canales en el eje x; `Afn` en mm². En ángulos simples, `lateral_torsional_restraint` (`none`, `at_max_moment`, `continuous`; ejes geométricos). `tension_cb_amplification` (H1.2) es opcional. |
| `shear` | `Lv` (mm, opcional; PTE redondos, G5-2a) y `panel` (`interior`/`end`, obligatorio con rigidizadores y a/h ≤ 3: G2.2 o G2.3). |
| `stiffeners` | Rigidizadores transversales del alma de I y canales: `a`, `b`, `t`, `arrangement` (`pair`/`single`), `material` (nombre del catálogo) y, para el panel extremo, `end` (`b`, `t`, `arrangement`, `e`). Activan kv de G2-5, el campo de tensión y los requisitos de G2.4 ([detalle](../chapter-g.md)). |
| `custom_section` | `SOLID_RECTANGULAR` (`H`, `B`), `SOLID_CIRCULAR` (`diameter`) o `I_BUILT_UP`, una I armada soldada con `d`, `tw`, `flange_plus2` y `flange_minus2` (`b` y `t` de las alas de las caras +2 y −2). Sus propiedades salen de las placas ([F4 y F5](../chapter-f.md)). |
| `tau_b` | Solo miembros compuestos ([compuestos.md](compuestos.md)). En los de acero, τb es siempre 1.0 (C2.3(c)) y otro valor se rechaza. |
| `composite` | Capítulo I ([compuestos.md](compuestos.md)). |

## Salida

`python -m structurelab_hfs.run <entrada.json>` imprime el resultado en JSON. Las opciones `--output`, `--report` y
`--pdf` lo escriben en un archivo: con ruta, en esa ruta; sin ella, en `results/` con la estructura de carpetas de
`examples/`. Por ejemplo, `results/aisc_360_22/acero/laminados/w_shape/w_shape.json`, `.txt` y `.pdf`; una entrada fuera
de `examples/` va a `results/<nombre>/`.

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

### Memoria de cálculo

Una memoria por miembro, no por combinación: cada revisión muestra la combinación de mayor DCR y dice cuál es.

- **Capítulos (siempre once):**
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
  11. índices DCR, con la interacción de I5 y el diagrama de interacción de los compuestos.

  Cortante y flexión se dan en construcción, últimas e incendio, respecto de los ejes X e Y.
- **Requerimientos:** un requerimiento obligatorio que no se cumple impide el PASS.
- **Lo que no se calcula:** lo que no corresponde al miembro dice «No aplica»; lo que el programa no calcula dice «Falta
  implementación».
- **Símbolos y valores:** cada símbolo lleva su nombre en palabras y cada valor calculado, la cita literal del documento
  de referencia.
- **PDF:** necesita el extra `pdf` (`pip install -e ".[pdf]"`, incluido en `dev`). Usa una fuente Unicode del sistema
  (DejaVu Sans, Segoe UI o Arial) para φ, λ y Σ; sin ella, usa Helvetica con los símbolos escritos en letras.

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
