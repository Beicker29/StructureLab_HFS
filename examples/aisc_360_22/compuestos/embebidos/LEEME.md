# Miembros embebidos

Ejemplos de `examples/aisc_360_22/compuestos/embebidos/`. Campos de entrada y salida: [docs/formatos/compuestos.md](../../../../docs/formatos/compuestos.md). La copia congelada que leen las pruebas está en `pruebas/`.

| Ejemplo | Qué muestra |
| --- | --- |
| `composite_encased.json` | W embebido: compresión con flexión, anclaje de perno (I8.3), segundo orden (Apéndice 8.1) y vaciado. |

## Comandos

Uno, con su resultado y sus memorias en `results/aisc_360_22/compuestos/embebidos/<ejemplo>/`:

```powershell
python -m structurelab_hfs.run examples/aisc_360_22/compuestos/embebidos/composite_encased.json
```

Todos los de la carpeta (sin `pruebas/`):

```powershell
Get-ChildItem examples\aisc_360_22\compuestos\embebidos\*.json | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName | Out-Null
}
```

El resultado no se imprime: la consola solo muestra las rutas escritas. Con `--output`, `--report` o `--pdf` se escribe solo lo pedido (con una ruta, en esa ruta).
