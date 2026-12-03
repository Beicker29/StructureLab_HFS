# PTE redondos (hoja PTE_RED)

Ejemplos de `examples/aisc_360_22/acero/PTE_RED/`. Campos de entrada y salida: [docs/formatos/acero.md](../../../../docs/formatos/acero.md). Cada ejemplo es una plantilla de ETABS que lee sus solicitaciones de los Excel del proyecto en `examples/etabs/` ([lista](../../../etabs/LEEME.md)): el archivo de fuerzas de su tipo de miembro, su Unique Name y `Combinaciones.xlsx` ([formato](../../../../docs/formatos/etabs.md)). Salvo los `*_etabs.json` (viga 351, de un modelo real), las filas son sintéticas: las fuerzas del ejemplo con el formato de ETABS. La copia congelada que leen las pruebas está en `pruebas/`.

| Ejemplo | Qué muestra |
| --- | --- |
| `circular_hss.json` | PTE redondo: compresión, tracción, flexión, construcción e incendio. |
| `diseno_columna_pte_red.json` | Diseño: 3 opciones de una columna de gravedad, L = 3 m. Da error hasta que la hoja PTE_RED tenga PB. |

## Comandos

Uno, con su resultado y sus memorias en `results/aisc_360_22/acero/PTE_RED/<ejemplo>/`:

```powershell
python -m structurelab_hfs.run examples/aisc_360_22/acero/PTE_RED/circular_hss.json
python -m structurelab_hfs.run examples/aisc_360_22/acero/PTE_RED/diseno_columna_pte_red.json
```

Todos los de la carpeta (sin `pruebas/`):

```powershell
Get-ChildItem examples\aisc_360_22\acero\PTE_RED\*.json | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName | Out-Null
}
```

El resultado no se imprime: la consola solo muestra las rutas escritas. Con `--output`, `--report` o `--pdf` se escribe solo lo pedido (con una ruta, en esa ruta).

Los `diseno_*.json` son diseños: proponen las N opciones más baratas de la hoja que cumplen, primero las usualmente disponibles. Dejan un resumen `<nombre>.json` y una memoria por opción, `<nombre>_opcion<k>_<perfil>.txt` y `.pdf` ([formato](../../../../docs/formatos/acero.md#diseño)). Los costos unitarios de los ejemplos son ilustrativos.
