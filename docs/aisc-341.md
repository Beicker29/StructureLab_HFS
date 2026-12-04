# AISC 341-22

Requisitos de miembros de ANSI/AISC 341-22, *Seismic Provisions for Structural Steel Buildings* (`a341-22w.pdf`, local en
`references/`), que salen de la clasificación de cada miembro ([formato](formatos/acero.md#clasificación-del-miembro)). Solo
LRFD (αs = 1,0). Código: fórmulas en `codes/aisc_341_22/members.py`, selección en `domain/seismic.py`. Oráculo independiente:
`tests/oracles/aisc_341_d1.py`.

## Alcance

- **D1.1, Tablas D1.1a y D1.1b:** relaciones ancho-espesor de los miembros que cada sistema designa de ductilidad alta
  (λhd) o moderada (λmd). Usan Ry de la Tabla A3.2 y, en las almas (casos 11 y 13), Ca = Pr/(Ry·Fy·Ag).
- **Esbeltez de riostras:** OCBF en V o V invertida, Lc/r ≤ 4·√(E/Fy) (F1.5b, Ec. F1-1); SCBF y C-SCBF, Lc/r ≤ 200
  (F2.5b(a), H2.5b).
- **Riostras en K:** no se permiten en OCBF, SCBF ni BRBF (F1.4b, F2.4c, F4.4b).
- **Enlaces de EBF:** se compara e con 1,6·Mp/Vp (Ec. F3-2, F3-3, F3-8 y F3-9) para la excepción de F3.5b.
- **Arriostramiento de vigas (D1.2):** separación máxima de los arriostres, 0,17·ry·E/(Ry·Fy) en ductilidad moderada (D1-2) y
  0,086·ry·E/(Ry·Fy) en alta (D1.2b), en las vigas I y canales de acero de IMF y C-IMF (moderada), SMF y C-SMF (alta), SPSW y las
  de SCBF y BRBF en V o V invertida (moderada). La resistencia y la rigidez de los arriostres salen del Apéndice 6 de AISC 360-22
  con Mr = Ry·Fy·Z (D1-1), y las de los arriostres junto a las rótulas plásticas de D1.2c (D1-4, D1-5), en el capítulo 11 de la
  memoria ([appendix-6.md](appendix-6.md)).

Son requerimientos técnicos obligatorios (capítulo 5 de la memoria, «Revisión sísmica (AISC 341-22)»): uno incumplido impide el PASS y, en diseño, descarta
el perfil. Se revisan en las combinaciones últimas y de sobrerresistencia (DS341-9).

## Miembros designados

| Sistema | Ductilidad alta | Ductilidad moderada | Artículo |
| --- | --- | --- | --- |
| IMF | — | vigas y columnas | E2.5a |
| SMF | vigas y columnas | — | E3.5a |
| STMF | columnas; cordones y diagonales del segmento especial | — | E4.5a, E4.5d |
| SCCS | columnas | — | E6.5a |
| OCBF | — | riostras | F1.5a |
| SCBF | columnas, vigas y riostras | — | F2.5a |
| EBF, C-EBF | columnas y enlaces | viga fuera del enlace | F3.5a, F3.5b; H3.5 |
| BRBF | columnas | vigas | F4.5a |
| SPSW | elementos de borde (vigas y columnas) | — | F5.5a |
| C-IMF, C-PRMF | — | vigas y columnas | G2.5a, G4.5 |
| C-SMF | vigas y columnas | — | G3.5a |
| C-SCBF | columnas y riostras | vigas | H2.5a |

- **Sin requisitos de miembros:** OMF, OCCS, C-OMF, C-OBF, NOT_DETAILED y los miembros `nsrs` (GRAVITY).
- **Pendientes:** los muros compuestos (C-OSW, C-SSW, C-PSW/CE, C-PSW/CF, CC-PSW/CF) dicen «Falta implementación».

## Elementos de cada sección

| Sección | Riostra (Tabla D1.1a) | Otros miembros (Tabla D1.1b) |
| --- | --- | --- |
| W, IPE, HEA, HEB, I armada | alas caso 1; alma caso 4 | alas caso 7; alma caso 11 en pórticos a momento, caso 13 en los demás |
| Canal | ala (b/t) caso 1; alma caso 4 | ala caso 7; alma caso 11 o 13 |
| Ángulo simple | las dos alas, caso 1 | las dos alas, caso 7 |
| Ángulo doble | con separadores, las dos alas; en contacto, el ala saliente; caso 1 | ala horizontal caso 8; ala espalda con espalda, con separadores, caso 7 |
| PTE rectangular | las cuatro paredes, caso 2 | alas (paredes de ancho B) caso 12; almas (altura H) caso 13; enlaces cajón casos 14 y 15 |
| PTE redondo | caso 3 | caso 16 |
| PTE relleno | rectangular caso 5, redondo caso 6 | rectangular caso 17, redondo caso 18 |
| Barra maciza | no aplica (sin elementos de la tabla) | no aplica |

## Decisiones

- **DS341-1** Los requisitos de AISC 341-22 son obligatorios: uno incumplido es FAIL; un dato que falta, INCOMPLETO
  (decisión del usuario, 2026-12-03).
- **DS341-2** Ry y Rt salen de `Materiales.xlsx`, con los valores de la Tabla A3.2 (decisión del usuario, 2026-12-03). Los
  aceros que la tabla distingue por producto toman el valor de perfiles laminados ([K-4](decision.md)).
- **DS341-3** Ca usa solo la compresión de cada combinación. Con tracción o sin fuerza axial, Ca = 0 (decisión del usuario,
  2026-12-03). Se revisa en cada combinación última y la memoria muestra la más desfavorable. Con Ca ≥ 1, (1 − Ca) se toma
  como 0 y ninguna relación cumple el caso 11.
- **DS341-4** La configuración de la riostra es un dato obligatorio en los sistemas arriostrados (`brace_configuration`),
  porque F1-1 solo aplica en V o V invertida y la configuración en K está prohibida en OCBF, SCBF y BRBF (decisión del
  usuario, 2026-12-03).
- **DS341-5** Cordones y diagonales de STMF declaran si están en el segmento especial (`special_segment`); fuera de él no se
  les aplica D1.1 (decisión del usuario, 2026-12-03).
- **DS341-6** Los enlaces de EBF y C-EBF declaran su longitud e (`link_length`); con e ≤ 1,6·Mp/Vp, las alas de enlaces I y
  las almas de enlaces cajón cumplen con λmd, como permite F3.5b. Mp y Vp usan Pr/Py con |P| (decisión del usuario,
  2026-12-03).
- **DS341-7** En PTE rectangulares, fuera de las riostras, las paredes de ancho B son las alas (caso 12) y las de altura H
  las almas (caso 13), con la flexión respecto de x (eje 3). En ángulos dobles, el ala horizontal es la que no va espalda
  con espalda: la corta en LLBB y en alas iguales, la larga en SLBB.
- **DS341-8** La esbeltez de la riostra es la mayor de K·L/r respecto de x (eje 3) y de y (eje 2), con las longitudes
  últimas; en ángulos simples, también la mayor longitud con rz.
- **DS341-10** Lb de D1.2 es min(Ly_2, Lz_1) de las longitudes últimas, el mismo Lb del capítulo F (DF-13) (decisión del
  usuario, 2026-12-04).
- **DS341-11** El arriostramiento de las dos alas o torsional puntual (D1.2a(a)) está implícito en las longitudes: Ly_2 marca los
  arriostres laterales y Lz_1 los torsionales. La memoria deja constancia de que es responsabilidad del analista (decisión del
  usuario, 2026-12-04).
- **DS341-12** La resistencia y la rigidez de los arriostres (Apéndice 6 con Mr = Ry·Fy·Z, Cd = 1, y D1.2c) se reportan para
  diseñarlos y no cambian el estado de la viga; la separación Lb sí, porque es un requisito del miembro (decisión del usuario,
  2026-12-04).
- **DS341-13** D1.2 se programa para vigas I y canales de acero; las vigas embebidas (D1.2a.2) y las columnas de SCCS (E6-1)
  quedan como «Falta implementación». Las vigas de SCBF y BRBF declaran `brace_configuration`: en V o V invertida se arriostran
  por D1.2a (F2.4b, F4.4a) (decisión del usuario, 2026-12-04).
- **DS341-9** Las combinaciones de sobrerresistencia se declaran en el Excel de combinaciones, con `Condicion` =
  `Sobrerresistencia`, y también revisan D1.1 y la esbeltez, con su Pr para Ca, como hace el *Seismic Design Manual* en 4.3.2
  (decisión del usuario, 2026-12-04).

## Contraste con el Seismic Design Manual

*AISC Seismic Design Manual*, 4.ª ed. (2024), que sigue AISC 341-22; está local en `references/` y no es norma. La 3.ª ed.
(2018) sigue AISC 341-16 y no se usa para contrastar. Los ejemplos están en unidades US: las fórmulas son homogéneas y se
evalúan con E = 29 000 ksi. Tolerancia de 1 %, por el redondeo del manual. Prueba: `tests/test_seismic_design_manual.py`.

| Ejemplo | Comprobación | Manual | Programa |
| --- | --- | --- | --- |
| 4.3.2, columna de SMF W14X176 | λhd del ala (caso 7) | 6.89 | 6.89 |
| 4.3.2 | Ca y λhd del alma (caso 11), Pu = 249 kips | 0.0874; 46.5 | 0.0874; 46.5 |
| 4.3.2, con el motor y el catálogo métrico | bf/2tf, h/tw y sus límites | 5.97 ≤ 6.89; 13.7 ≤ 46.5 | igual, dentro de 1 % |
| 5.2.1, riostra de OCBF W10X39 | λmd del ala (caso 1) y del alma (caso 4) | 8.73; 34.2 | 8.73; 34.2 |
| 5.3.1, riostra de SCBF HSS8.625×0.500 | λhd (caso 3) y Lc/r ≤ 200 | 23.6; 78.1 | 23.6; 78.1 |
| 5.4.2, enlace de EBF W16X77, e = 48 in | Alw, Vp, Mp y 1,6·Mp/Vp | 6.82 in²; 205 kips; 7500 kip·in; 58.5 in | iguales, dentro de 1 % |
| 5.4.2, con el motor | alas con λmd por la excepción de F3.5b | sí | sí |

En 4.3.2 el manual usa Pu con la carga sísmica con sobrerresistencia (D1.4a); el programa usa la P de cada combinación de las
tablas de ETABS, también las marcadas como `Sobrerresistencia`. La resistencia requerida por capacidad (D1.4a) es una etapa siguiente.

Contraste de D1.2 y del Apéndice 6 (ejemplos 4.3.3 y 4.3.4): [appendix-6.md](appendix-6.md#contraste-con-el-seismic-design-manual).

## Pendiente (etapas siguientes)

- Zonas protegidas (D1.3), vigas embebidas (D1.2a.2) y columnas de SCCS (E6-1).
- Resistencias requeridas por capacidad (sobrerresistencia, Ry·Fy) de columnas, vigas y conexiones.
- Miembros compuestos embebidos (D1.4b) y muros compuestos (H4 a H8).
- Excepción de riostras en pórticos de solo tracción (F1.5a) y puntales de MT-SCBF.
