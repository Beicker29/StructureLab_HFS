# Vigas compuestas

Ejemplos de `examples/aisc_360_22/compuestos/vigas/`. Campos de entrada y salida: [docs/formatos/compuestos.md](../../../../docs/formatos/compuestos.md). Cada ejemplo es una plantilla de ETABS que lee sus solicitaciones de los Excel del proyecto en `examples/etabs/` ([lista](../../../etabs/LEEME.md)): el archivo de fuerzas de su tipo de miembro, su Unique Name y `Combinaciones.xlsx` ([formato](../../../../docs/formatos/etabs.md)). Salvo los `*_etabs.json` (viga 351, de un modelo real), las filas son sintéticas: las fuerzas del ejemplo con el formato de ETABS. La copia congelada que leen las pruebas está en `pruebas/`.

| Ejemplo | Qué muestra |
| --- | --- |
| `composite_beam.json` | Viga compuesta con conectores (losa en la cara +2): flexión y cortante, vaciado sin apuntalar, deflexiones e incendio. |

## Comandos

Uno, con su resultado y sus memorias en `results/aisc_360_22/compuestos/vigas/<ejemplo>/`:

```powershell
python -m structurelab_hfs.run examples/aisc_360_22/compuestos/vigas/composite_beam.json
```

Todos los de la carpeta (sin `pruebas/`):

```powershell
Get-ChildItem examples\aisc_360_22\compuestos\vigas\*.json | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName | Out-Null
}
```

El resultado no se imprime: la consola solo muestra las rutas escritas. Con `--output`, `--report` o `--pdf` se escribe solo lo pedido (con una ruta, en esa ruta).
