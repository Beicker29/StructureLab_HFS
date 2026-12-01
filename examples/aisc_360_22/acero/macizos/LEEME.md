# Barras macizas

Ejemplos de `examples/aisc_360_22/acero/macizos/`. Campos de entrada y salida: [docs/formatos/acero.md](../../../../docs/formatos/acero.md). La copia congelada que leen las pruebas está en `pruebas/`.

| Ejemplo | Qué muestra |
| --- | --- |
| `solid_rectangular.json` | Barra rectangular definida en la entrada: compresión, tracción, flexión (F11), construcción e incendio. |

## Comandos

Uno, con su resultado y sus memorias en `results/aisc_360_22/acero/macizos/<ejemplo>/`:

```powershell
python -m structurelab_hfs.run examples/aisc_360_22/acero/macizos/solid_rectangular.json --output --report --pdf
```

Todos los de la carpeta (sin `pruebas/`):

```powershell
Get-ChildItem examples\aisc_360_22\acero\macizos\*.json | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName --output --report --pdf | Out-Null
}
```

Sin `--output`, `--report` ni `--pdf` el resultado se imprime en pantalla y no se escribe nada.
