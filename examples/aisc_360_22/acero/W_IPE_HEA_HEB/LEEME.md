# Perfiles W, IPE, HEA y HEB (hoja W_IPE_HEA_HEB)

Ejemplos de `examples/aisc_360_22/acero/W_IPE_HEA_HEB/`. Campos de entrada y salida: [docs/formatos/acero.md](../../../../docs/formatos/acero.md). Cada ejemplo es una plantilla de ETABS que lee sus solicitaciones de los Excel del proyecto en `examples/etabs/` ([lista](../../../etabs/LEEME.md)): el archivo de fuerzas de su tipo de miembro, su Unique Name y `Combinaciones.xlsx` ([formato](../../../../docs/formatos/etabs.md)). Salvo los `*_etabs.json` (viga 351, de un modelo real), las filas son sintéticas: las fuerzas del ejemplo con el formato de ETABS. La copia congelada que leen las pruebas está en `pruebas/`.

| Ejemplo | Qué muestra |
| --- | --- |
| `w_shape.json` | W con compresión, tracción, flexión en x y en y, flexocompresión biaxial con cortante, tracción con flexión, construcción e incendio (550 °C y 180 °C). |
| `diseno_viga_w.json` | Diseño: 3 opciones de una viga de IMF, L = 8 m, con flexión y cortante, tracción con flexión (An/Ag), construcción, incendio a 450 °C y deflexiones escaladas desde W18X40. |
| `columna_smf.json` | Columna de SMF (W14X257): relaciones ancho-espesor de ductilidad alta de AISC 341-22 (Tabla D1.1b, casos 7 y 11, con Ca por combinación). |
| `diseno_columna_smf.json` | Diseño: 3 opciones de una columna de SMF; solo entran perfiles de ductilidad alta (AISC 341-22, D1.1). |
| `viga_etabs.json` | Plantilla de ETABS: viga W6X8_5 verificada con todas las estaciones de las 15 combinaciones últimas del Unique Name 351, con Cb de F1-1 por combinación ([tablas](../../../etabs/LEEME.md)). |
| `diseno_viga_etabs.json` | Plantilla de ETABS de diseño: 3 opciones que cumplen las 460 estaciones del Unique Name 351. |
| `diseno_columna_w.json` | Diseño: 3 opciones de una columna de IMF, L = 4 m, con flexocompresión biaxial, compresión, tracción con flexión (An/Ag), construcción e incendio a 500 °C. |

## Comandos

Uno, con su resultado y sus memorias en `results/aisc_360_22/acero/W_IPE_HEA_HEB/<ejemplo>/`:

```powershell
python -m structurelab_hfs.run examples/aisc_360_22/acero/W_IPE_HEA_HEB/w_shape.json
python -m structurelab_hfs.run examples/aisc_360_22/acero/W_IPE_HEA_HEB/diseno_viga_w.json
python -m structurelab_hfs.run examples/aisc_360_22/acero/W_IPE_HEA_HEB/columna_smf.json
python -m structurelab_hfs.run examples/aisc_360_22/acero/W_IPE_HEA_HEB/diseno_columna_smf.json
python -m structurelab_hfs.run examples/aisc_360_22/acero/W_IPE_HEA_HEB/viga_etabs.json
python -m structurelab_hfs.run examples/aisc_360_22/acero/W_IPE_HEA_HEB/diseno_viga_etabs.json
python -m structurelab_hfs.run examples/aisc_360_22/acero/W_IPE_HEA_HEB/diseno_columna_w.json
```

Todos los de la carpeta (sin `pruebas/`):

```powershell
Get-ChildItem examples\aisc_360_22\acero\W_IPE_HEA_HEB\*.json | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName | Out-Null
}
```

El resultado no se imprime: la consola solo muestra las rutas escritas. Con `--output`, `--report` o `--pdf` se escribe solo lo pedido (con una ruta, en esa ruta).

Los `diseno_*.json` son diseños: proponen las N opciones más baratas de la hoja que cumplen, primero las usualmente disponibles. Dejan un resumen `<nombre>.json` y una memoria por opción, `<nombre>_opcion<k>_<perfil>.txt` y `.pdf` ([formato](../../../../docs/formatos/acero.md#diseño)). Los costos unitarios de los ejemplos son ilustrativos.
