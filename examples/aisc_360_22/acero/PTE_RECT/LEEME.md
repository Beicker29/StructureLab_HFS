# PTE rectangulares (hoja PTE_RECT)

Ejemplos de `examples/aisc_360_22/acero/PTE_RECT/`. Campos de entrada y salida: [docs/formatos/acero.md](../../../../docs/formatos/acero.md). Cada ejemplo es una plantilla de ETABS que lee sus solicitaciones de los Excel del proyecto en `examples/etabs/` ([lista](../../../etabs/LEEME.md)): el archivo de fuerzas de su tipo de miembro, su Unique Name y `Combinaciones.xlsx` ([formato](../../../../docs/formatos/etabs.md)). Salvo los `*_etabs.json` (viga 351, de un modelo real), las filas son sintéticas: las fuerzas del ejemplo con el formato de ETABS. La copia congelada que leen las pruebas está en `pruebas/`.

| Ejemplo | Qué muestra |
| --- | --- |
| `rectangular_hss.json` | PTE rectangular compacto: compresión, tracción, flexión en x y en y, construcción e incendio. |
| `rectangular_hss_slender.json` | PTE rectangular con paredes esbeltas (E7, F7-3). |
| `riostra_scbf.json` | Riostra de SCBF en X (PTE75X75X6): paredes de ductilidad alta (Tabla D1.1a, caso 2) y Lc/r ≤ 200 (F2.5b). |
| `diseno_columna_pte_rect.json` | Diseño: 3 opciones de una columna de IMF, L = 3,5 m. Da error hasta que la hoja PTE_RECT tenga PB. |

## Comandos

Uno, con su resultado y sus memorias en `results/aisc_360_22/acero/PTE_RECT/<ejemplo>/`:

```powershell
python -m structurelab_hfs.run examples/aisc_360_22/acero/PTE_RECT/rectangular_hss.json
python -m structurelab_hfs.run examples/aisc_360_22/acero/PTE_RECT/rectangular_hss_slender.json
python -m structurelab_hfs.run examples/aisc_360_22/acero/PTE_RECT/riostra_scbf.json
python -m structurelab_hfs.run examples/aisc_360_22/acero/PTE_RECT/diseno_columna_pte_rect.json
```

Todos los de la carpeta (sin `pruebas/`):

```powershell
Get-ChildItem examples\aisc_360_22\acero\PTE_RECT\*.json | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName | Out-Null
}
```

El resultado no se imprime: la consola solo muestra las rutas escritas. Con `--output`, `--report` o `--pdf` se escribe solo lo pedido (con una ruta, en esa ruta).

Los `diseno_*.json` son diseños: proponen las N opciones más baratas de la hoja que cumplen, primero las usualmente disponibles. Dejan un resumen `<nombre>.json` y una memoria por opción, `<nombre>_opcion<k>_<perfil>.txt` y `.pdf` ([formato](../../../../docs/formatos/acero.md#diseño)). Los costos unitarios de los ejemplos son ilustrativos.
