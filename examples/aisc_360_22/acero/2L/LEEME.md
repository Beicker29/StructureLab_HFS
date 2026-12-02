# Ángulos dobles (hoja 2L)

Ejemplos de `examples/aisc_360_22/acero/2L/`. Campos de entrada y salida: [docs/formatos/acero.md](../../../../docs/formatos/acero.md). La copia congelada que leen las pruebas está en `pruebas/`.

| Ejemplo | Qué muestra |
| --- | --- |
| `double_angle.json` | Ángulo doble (E6, F9): compresión, tracción, flexión con las alas verticales en tracción y en compresión, construcción. |

## Comandos

Uno, con su resultado y sus memorias en `results/aisc_360_22/acero/2L/<ejemplo>/`:

```powershell
python -m structurelab_hfs.run examples/aisc_360_22/acero/2L/double_angle.json
```

Todos los de la carpeta (sin `pruebas/`):

```powershell
Get-ChildItem examples\aisc_360_22\acero\2L\*.json | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName | Out-Null
}
```

El resultado no se imprime: la consola solo muestra las rutas escritas. Con `--output`, `--report` o `--pdf` se escribe solo lo pedido (con una ruta, en esa ruta).
