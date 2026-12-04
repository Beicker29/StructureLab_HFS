# Apéndice 6 — Arriostramiento de miembros

Resistencia y rigidez requeridas de los arriostres de cada miembro según ANSI/AISC 360-22, Apéndice 6 (`a360-22w.pdf`, pp.
16.1-271 a 278), LRFD. Los arriostres son otros miembros: estos valores sirven para diseñarlos y **no cambian el estado** del
miembro arriostrado. Memoria: capítulo 11. Código: fórmulas en `codes/aisc_360_22/appendix_6.py`, cálculo por tramos en
`domain/bracing.py`. Oráculo independiente: `tests/oracles/appendix_6.py`.

## Alcance

| Sección | Qué se calcula | Ecuaciones |
| --- | --- | --- |
| 6.2 Columnas | Arriostramiento lateral de panel y puntual para la compresión | A-6-1 a A-6-4a |
| 6.3.1 Vigas | Arriostramiento lateral de panel y puntual para la flexión respecto de x (eje 3) de perfiles I | A-6-5 a A-6-8a |
| 6.3.2a Vigas | Arriostramiento torsional puntual de perfiles I | A-6-9 a A-6-12 |
| 6.4 Viga-columna | Suma de 6.2 y 6.3 con la Lbr real | 6.4(a), (b) |

Con AISC 341-22, las vigas arriostradas por D1.2 usan Mr = Ry·Fy·Z (D1-1) con Cd = 1, y las de pórticos a momento y los enlaces
de EBF reportan los arriostres junto a las rótulas plásticas (D1.2c, D1-4 y D1-5) ([aisc-341.md](aisc-341.md)).

## Decisiones

- **DA6-1** Hay arriostres en una dirección cuando su longitud no arriostrada última es menor que la longitud fabricada
  (`quantities.fabricated_length`), uno cada Lbr desde la estación 0. Laterales en la dirección 2 con Lbr = Lx_3, laterales en la
  dirección 3 con Lbr = Ly_2, torsionales con Lbr = Lz_1 y n = L/Lz_1 − 1 puntos arriostrados. Sin la longitud fabricada no se
  calcula (decisión del usuario, 2026-12-04).
- **DA6-2** La sección del apéndice sale de las solicitaciones de cada combinación: solo compresión, 6.2; solo flexión Mx_3, 6.3;
  ambas, 6.4. Se reporta la combinación más crítica (decisión del usuario, 2026-12-04).
- **DA6-3** Pr y Mr son los mayores de las estaciones de ETABS de los tramos adyacentes al arriostre (puntual) o de su panel
  (panel), con los valores interpolados en los extremos del tramo y constantes más allá de la primera y la última estación, en las
  combinaciones últimas y de sobrerresistencia (decisión del usuario, 2026-12-04, «por tramo»). Construcción e incendio no se
  incluyen.
- **DA6-4** En el arriostramiento puntual de columnas y vigas, y en A-6-9, Lbr no se toma menor que la mayor longitud que
  desarrolla Pr o Mr (6.2.2, 6.3.1b, 6.3.2a), calculada con los capítulos E y F; en F con Cb = 1, lo conservador. En 6.4 se usa la
  Lbr real, como exige 6.4(b) (decisión del usuario, 2026-12-04).
- **DA6-5** Se calculan todos los tipos que aplican, cada uno con su combinación gobernante, para que el analista elija qué
  arriostre diseña: panel y puntual laterales, y torsional puntual en perfiles I (decisión del usuario, 2026-12-04).
- **DA6-6** Cd = 2 para el arriostre más cercano a un punto de inflexión de la combinación (6.3.1a); 1 en los demás. Mr/Cb de
  A-6-9 y A-6-11a es el mayor de los dos tramos adyacentes, con Cb de F1-1 de cada uno.
- **DA6-7** βsec (A-6-12) usa los rigidizadores transversales del miembro (`stiffeners`) si los tiene; los de la conexión del
  arriostre no se conocen. Con βsec ≤ βT la memoria dice que el arriostramiento torsional no es efectivo (User Note de A-6-10).
- **DA6-8** 6.3 se aplica a perfiles I (W e I armadas). En canales, PTE, ángulos y macizos solo se calcula 6.2 (compresión); el
  apéndice no da arriostramiento para su flexión ni arriostramiento torsional de columnas. Los compuestos quedan como «Falta
  implementación».

## Contraste con el Seismic Design Manual

*AISC Seismic Design Manual*, 4.ª ed. (2024), viga W24X76 de SMF, A992 (Ry = 1,1). Prueba: `tests/test_bracing.py`.

| Ejemplo | Magnitud | Manual | Programa |
| --- | --- | --- | --- |
| 4.3.3 | Lb máx de D1.2b | 7.26 ft (87.1 in) | 87.1 in; con el catálogo métrico, 2212 mm |
| 4.3.3 | Mr = Ry·Fy·Z (D1-1) | 11 000 kip·in | 11 000 kip·in |
| 4.3.3 | Pbr (A-6-7), Lb = 6.67 ft | 9.48 kips | 9.48 kips; motor, 42.3 kN |
| 4.3.3 | βbr (A-6-8a) | 79.0 kip/in | 79.0 kip/in; motor, 13.87 kN/mm |
| 4.3.4 | βT (A-6-11a), L = 30 ft, n = 4 | 21 800 kip·in/rad | 21 800 kip·in/rad |
| 4.3.4 | βsec (A-6-12), rigidizador 1¼ × 4.28 in | 34 700 kip·in/rad | 34 700 kip·in/rad |
| 4.3.4 | βbr (A-6-10) | 58 600 kip·in/rad | 58 600 kip·in/rad |
| 4.3.4 | Arriostre torsional en la rótula (D1-5) | 660 kip·in | 660 kip·in |

## Pendiente

- Arriostramiento torsional continuo (6.3.2b) y arriostramiento de cerchas (Commentary).
- Vigas embebidas (D1.2a.2, D1-3) y columnas de SCCS (E6-1).
- Arriostres en las condiciones de construcción e incendio.
