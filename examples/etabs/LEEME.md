# Tablas de ETABS del proyecto

Los 7 Excel de un proyecto: las solicitaciones de todos sus miembros. Cada plantilla JSON dice de qué archivo saca las suyas
(`etabs.forces`), con qué combinaciones (`etabs.combinations`) y de qué elementos (`etabs.unique_names`). Formato:
[docs/formatos/etabs.md](../../docs/formatos/etabs.md).

| Archivo | Contenido |
| --- | --- |
| `Element Forces - Vigas - Ultimas.xlsx` | Tabla «Element Forces - Beams» de las combinaciones últimas |
| `Element Forces - Vigas - Servicio.xlsx` | La misma tabla, combinaciones de servicio (todavía no se usa) |
| `Element Forces - Columnas - Ultimas.xlsx` | Tabla «Element Forces - Columns», últimas |
| `Element Forces - Columnas - Servicio.xlsx` | La misma tabla, servicio |
| `Element Forces - Diagonales - Ultimas.xlsx` | Tabla «Element Forces - Braces», últimas |
| `Element Forces - Diagonales - Servicio.xlsx` | La misma tabla, servicio |
| `Combinaciones.xlsx` | Hoja `Combinaciones` (`Combinacion`, `Tipo`, `Usar`, `Condicion` y temperaturas de incendio); en `pruebas/`, también la hoja `Temperaturas por capas` |

**Para iterar (esta carpeta).** Solo el modelo real: la viga 351 (B264, W6X8_5, 2,58 m, 12 estaciones, 15 combinaciones
últimas y 10 de servicio). Las tablas de columnas y diagonales están vacías, con sus encabezados. Todos los ejemplos de trabajo
leen la viga 351; para un proyecto propio se reemplazan estos 7 archivos y se ajustan `etabs.forces` y `etabs.unique_names`.

**Para las pruebas (`pruebas/`).** La viga 351 y un elemento **sintético** por ejemplo, con `Story` = `Sintético`: las
fuerzas de cada ejemplo escritas con el formato de ETABS, una estación por combinación, no exportadas de un modelo, y sus
combinaciones (construcción, incendio con sus temperaturas y capas). En columnas y diagonales, y en las filas sintéticas de
vigas, la tabla de servicio repite la de últimas. Cada plantilla toma solo las combinaciones que tienen sus elementos; las de
otros miembros se omiten con una advertencia. Las pruebas y la CI leen solo esta copia.

| Plantilla congelada | Archivo de fuerzas | Unique Name |
| --- | --- | --- |
| `aisc_360_22/acero/W_IPE_HEA_HEB/pruebas/w_shape.json` | `Element Forces - Columnas - Ultimas.xlsx` | 1036 |
| `aisc_360_22/acero/W_IPE_HEA_HEB/pruebas/diseno_viga_w.json` | `Element Forces - Vigas - Ultimas.xlsx` | 1029 |
| `aisc_360_22/acero/W_IPE_HEA_HEB/pruebas/columna_smf.json` | `Element Forces - Columnas - Ultimas.xlsx` | 1008 |
| `aisc_360_22/acero/W_IPE_HEA_HEB/pruebas/diseno_columna_smf.json` | `Element Forces - Columnas - Ultimas.xlsx` | 1027 |
| `aisc_360_22/acero/W_IPE_HEA_HEB/pruebas/viga_etabs.json` | `Element Forces - Vigas - Ultimas.xlsx` | 351 |
| `aisc_360_22/acero/W_IPE_HEA_HEB/pruebas/diseno_viga_etabs.json` | `Element Forces - Vigas - Ultimas.xlsx` | 351 |
| `aisc_360_22/acero/W_IPE_HEA_HEB/pruebas/diseno_columna_w.json` | `Element Forces - Columnas - Ultimas.xlsx` | 1028 |
| `aisc_360_22/acero/C/pruebas/channel.json` | `Element Forces - Diagonales - Ultimas.xlsx` | 1006 |
| `aisc_360_22/acero/C/pruebas/diseno_canal_etabs.json` | `Element Forces - Vigas - Ultimas.xlsx` | 351 |
| `aisc_360_22/acero/C/pruebas/diseno_canal.json` | `Element Forces - Vigas - Ultimas.xlsx` | 1023 |
| `aisc_360_22/acero/L/pruebas/single_angle.json` | `Element Forces - Diagonales - Ultimas.xlsx` | 1034 |
| `aisc_360_22/acero/L/pruebas/diseno_angulo.json` | `Element Forces - Diagonales - Ultimas.xlsx` | 1022 |
| `aisc_360_22/acero/2L/pruebas/double_angle.json` | `Element Forces - Diagonales - Ultimas.xlsx` | 1030 |
| `aisc_360_22/acero/2L/pruebas/diseno_cercha_2l.json` | `Element Forces - Diagonales - Ultimas.xlsx` | 1024 |
| `aisc_360_22/acero/PTE_RECT/pruebas/rectangular_hss.json` | `Element Forces - Columnas - Ultimas.xlsx` | 1031 |
| `aisc_360_22/acero/PTE_RECT/pruebas/rectangular_hss_slender.json` | `Element Forces - Diagonales - Ultimas.xlsx` | 1032 |
| `aisc_360_22/acero/PTE_RECT/pruebas/riostra_scbf.json` | `Element Forces - Diagonales - Ultimas.xlsx` | 1033 |
| `aisc_360_22/acero/PTE_RECT/pruebas/diseno_columna_pte_rect.json` | `Element Forces - Columnas - Ultimas.xlsx` | 1025 |
| `aisc_360_22/acero/PTE_RED/pruebas/circular_hss.json` | `Element Forces - Columnas - Ultimas.xlsx` | 1007 |
| `aisc_360_22/acero/PTE_RED/pruebas/diseno_columna_pte_red.json` | `Element Forces - Columnas - Ultimas.xlsx` | 1026 |
| `aisc_360_22/acero/armados/pruebas/built_up_i_pl900_ala_ancha.json` | `Element Forces - Vigas - Ultimas.xlsx` | 1004 |
| `aisc_360_22/acero/armados/pruebas/built_up_i_pl900_ala_angosta.json` | `Element Forces - Vigas - Ultimas.xlsx` | 1005 |
| `aisc_360_22/acero/armados/pruebas/built_up_i_pl1200.json` | `Element Forces - Vigas - Ultimas.xlsx` | 1001 |
| `aisc_360_22/acero/armados/pruebas/built_up_i_pl1200_panel_interior.json` | `Element Forces - Vigas - Ultimas.xlsx` | 1003 |
| `aisc_360_22/acero/armados/pruebas/built_up_i_pl1200_panel_extremo.json` | `Element Forces - Vigas - Ultimas.xlsx` | 1002 |
| `aisc_360_22/acero/macizos/pruebas/solid_rectangular.json` | `Element Forces - Diagonales - Ultimas.xlsx` | 1035 |
| `aisc_360_22/compuestos/rellenos/pruebas/composite_filled.json` | `Element Forces - Columnas - Ultimas.xlsx` | 1016 |
| `aisc_360_22/compuestos/rellenos/pruebas/composite_filled_bars.json` | `Element Forces - Columnas - Ultimas.xlsx` | 1017 |
| `aisc_360_22/compuestos/rellenos/pruebas/composite_box.json` | `Element Forces - Columnas - Ultimas.xlsx` | 1010 |
| `aisc_360_22/compuestos/rellenos/pruebas/composite_high_strength.json` | `Element Forces - Columnas - Ultimas.xlsx` | 1018 |
| `aisc_360_22/compuestos/rellenos/pruebas/composite_method2.json` | `Element Forces - Columnas - Ultimas.xlsx` | 1019 |
| `aisc_360_22/compuestos/rellenos/pruebas/composite_method2_simplificado.json` | `Element Forces - Columnas - Ultimas.xlsx` | 1020 |
| `aisc_360_22/compuestos/embebidos/pruebas/composite_encased.json` | `Element Forces - Columnas - Ultimas.xlsx` | 1014 |
| `aisc_360_22/compuestos/embebidos/pruebas/composite_encased_anclaje.json` | `Element Forces - Columnas - Ultimas.xlsx` | 1015 |
| `aisc_360_22/compuestos/vigas/pruebas/composite_beam.json` | `Element Forces - Vigas - Ultimas.xlsx` | 1009 |
| `aisc_360_22/compuestos/muros/pruebas/composite_wall.json` | `Element Forces - Columnas - Ultimas.xlsx` | 1021 |
| `aisc_360_22/compuestos/muros/pruebas/composite_c_wall.json` | `Element Forces - Columnas - Ultimas.xlsx` | 1011 |
| `aisc_360_22/compuestos/muros/pruebas/composite_c_wall_incendio_capas.json` | `Element Forces - Columnas - Ultimas.xlsx` | 1012 |
| `aisc_360_22/compuestos/muros/pruebas/composite_coupling_beam.json` | `Element Forces - Vigas - Ultimas.xlsx` | 1013 |
| `aisc_341_22/SMF/pruebas/viga_smf.json` | `Element Forces - Vigas - Ultimas.xlsx` | 1050 |
