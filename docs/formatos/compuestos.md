# Formato de entrada: miembros compuestos (capítulo I)

Un miembro compuesto usa los campos comunes de [acero.md](acero.md): `classification` (obligatoria), perfil, material,
longitudes, combinaciones, `condition`, `fire`, `serviceability`, `quantities` y `cost`. Además lleva `tau_b` y el bloque `composite`. La salida es la de
[acero.md](acero.md#salida). Unidades: mm, MPa, kN y kN·m.

Las reglas de cálculo, los requisitos y las decisiones de cada campo están en [chapter-i.md](../chapter-i.md). Las de los
contenidos de las Design Guides, que no son norma, están en [design-guides.md](../design-guides.md); las de incendio, en
[appendix-4.md](../appendix-4.md).

## τb

`tau_b` es obligatorio: τb de las rigideces del método directo, 0 < τb ≤ 1. El programa no lo calcula; sin él, el estado
es INCOMPLETO.

El capítulo 4 de la memoria lo compara con I1.5(d) y (f): 0.8 en rellenos y embebidos y 1.0 en muros. Si difiere, se
informa, pero el estado no cambia.

## Bloque `composite`

| Campo | Descripción |
| --- | --- |
| `kind` | `filled` (PTE o cajón relleno), `encased` (W embebido), `beam` (viga con conectores), `wall` (muro de placas), `c_wall` (muro en C) o `coupling_beam` (viga de acoplamiento). Los dos últimos son de la Guía 38. |
| `concrete` | `fc` (MPa), `wc` (kg/m³) y `lightweight`. `lightweight` es obligatorio porque define el límite de I1.3(a). |
| `pour_height` | Altura de colado del concreto fresco (mm). Obligatoria en rellenos rectangulares y en muros (DI-25). |
| `interaction` | Opcional (DI-22): `H1`, `I5`, `M2` (método 2) o `M2S` (método 2 simplificado). Si se omite, rige I5 ([detalle](../chapter-i.md#entrada)). Los muros no lo usan. |
| `filled` | Barras internas de un relleno: `Fysr`, `bars`, `transverse`. |
| `box` | Cajón soldado relleno (Guía 6, 2.5): `B`, `H`, `t`. |
| `encased` | W embebido: `H`, `B`, `Fysr`, `bars` (`area`, `db`, `x`, `y` desde el centroide), `transverse` (`db`, `spacing`), `flexure_method` (`steel` por defecto, o `composite`) y `anchors_provided`. |
| `beam` | Viga compuesta: `span`; un límite por lado (`left_beam_spacing` o `left_edge_distance`, y lo mismo a la derecha); `tc`, `deck`, `studs` o `channels` (con su `detailing`, I8.2d) y `shored`. La losa está en la cara +2: `Mx_3 > 0` es flexión positiva. Sin apuntalar exige una combinación con `condition = construction`. |
| `wall` | Muro de placas: `length`, `tsc`, `t`, `tf` (placas de cierre), `b`, `st`, `dtie` y, opcional, `allow_slender_plates`. |
| `c_wall` | Muro en C (Guía 38): `L`, `W`, `tsc_w`, `tsc_f`, `tp`, `b`, `st`, `dtie` y `web_side` (`+3` o `−3`, el lado del eje 3 donde está el alma). |
| `coupling_beam` | Viga de acoplamiento (Guía 38, A.3): `b`, `h`, `tf`, `tw`. |
| `anchor` | Anclaje de componentes (I8.3) en rellenos, embebidos o muros: `type` (`stud`, `channel`), `Qrv`, `Qrt`, `spacing` y los datos del perno o del canal ([detalle](../chapter-i.md#anclajes-de-componentes-i83)). |
| `second_order` | Apéndice 8.1: `axis` (`x_3` o `y_2`), `Mnt`, `Mlt`, `Pnt`, `Plt` (tracción positiva), `M1_M2`, `Lc1`, `Pstory`, `Pmf`, `H`, `L` y `drift`. Sustituye a `P` y a `Mx_3` o `My_2` ([detalle](../chapter-i.md#segundo-orden-apéndice-81)). |
| `fire` | Revisiones opcionales de muros de la Guía 38: `required_rating_hours` (Ec. 6-5) y `vent` (6.3.5). Las temperaturas van en el campo `fire` de cada combinación ([acero.md](acero.md)). |
| `biaxial_shape_factor` | Factor de forma α biaxial (Guía 6, 2.3.2). Solo con `M2S` y flexión en dos ejes. |
| `flexural_member` | Declara el miembro como viga para exigir la sección controlada por tracción (I3.3a(e), I3.4a(d); Guía 6, 2.4). |
