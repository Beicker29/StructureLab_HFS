# Barras macizas

Ejemplos de `examples/aisc_360_22/acero/macizos/`. Campos de entrada y salida: [docs/formatos/acero.md](../../../../docs/formatos/acero.md). Cada ejemplo es una plantilla de ETABS que lee sus solicitaciones de los Excel del proyecto en `examples/etabs/` ([lista](../../../etabs/LEEME.md); [formato](../../../../docs/formatos/etabs.md)). Los de esta carpeta leen la viga 351 del modelo real, para iterar; algunos quedan INCOMPLETE con esas fuerzas ([hoja de ruta](../../../../docs/ROADMAP.md)). «Qué muestra» describe la copia congelada de `pruebas/`, que lee su elemento sintético de `examples/etabs/pruebas/`.

| Ejemplo | Qué muestra |
| --- | --- |
| `solid_rectangular.json` | Barra rectangular definida en la entrada: compresión, tracción, flexión (F11), construcción e incendio. |

## Comandos

Uno, con su resultado y sus memorias en `results/aisc_360_22/acero/macizos/<ejemplo>/`:

```powershell
python -m structurelab_hfs.run examples/aisc_360_22/acero/macizos/solid_rectangular.json
```

Todos los de la carpeta (sin `pruebas/`):

```powershell
Get-ChildItem examples\aisc_360_22\acero\macizos\*.json | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName | Out-Null
}
```

El resultado no se imprime: la consola solo muestra las rutas escritas. Con `--output`, `--report` o `--pdf` se escribe solo lo pedido (con una ruta, en esa ruta).
