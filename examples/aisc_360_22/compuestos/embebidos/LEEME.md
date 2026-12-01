# Miembros embebidos

Ejemplos de `examples/aisc_360_22/compuestos/embebidos/`. Campos de entrada y salida: [docs/formatos/compuestos.md](../../../../docs/formatos/compuestos.md). La copia congelada que leen las pruebas está en `pruebas/`.

| Ejemplo | Qué muestra |
| --- | --- |
| `composite_encased.json` | W embebido: compresión con flexión, anclaje de perno (I8.3), segundo orden (Apéndice 8.1) y vaciado. |

## Comandos

Uno, con su resultado y sus memorias en `results/aisc_360_22/compuestos/embebidos/<ejemplo>/`:

```powershell
python -m structurelab_hfs.run examples/aisc_360_22/compuestos/embebidos/composite_encased.json --output --report --pdf
```

Todos los de la carpeta (sin `pruebas/`):

```powershell
Get-ChildItem examples\aisc_360_22\compuestos\embebidos\*.json | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName --output --report --pdf | Out-Null
}
```

Sin `--output`, `--report` ni `--pdf` el resultado se imprime en pantalla y no se escribe nada.
