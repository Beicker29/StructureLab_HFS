# Ángulos

Ejemplos de `examples/aisc_360_22/acero/angulos/`. Campos de entrada y salida: [docs/formatos/acero.md](../../../../docs/formatos/acero.md). La copia congelada que leen las pruebas está en `pruebas/`.

| Ejemplo | Qué muestra |
| --- | --- |
| `single_angle.json` | Ángulo simple: compresión por E5, tracción, flexión en eje geométrico y en eje principal (Mx_3 y My_2 con el talón), construcción. |
| `double_angle.json` | Ángulo doble (E6, F9): compresión, tracción, flexión con las alas verticales en tracción y en compresión, construcción. |

## Comandos

Uno, con su resultado y sus memorias en `results/aisc_360_22/acero/angulos/<ejemplo>/`:

```powershell
python -m structurelab_hfs.run examples/aisc_360_22/acero/angulos/single_angle.json --output --report --pdf
python -m structurelab_hfs.run examples/aisc_360_22/acero/angulos/double_angle.json --output --report --pdf
```

Todos los de la carpeta (sin `pruebas/`):

```powershell
Get-ChildItem examples\aisc_360_22\acero\angulos\*.json | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName --output --report --pdf | Out-Null
}
```

Sin `--output`, `--report` ni `--pdf` el resultado se imprime en pantalla y no se escribe nada.
