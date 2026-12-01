# Perfiles tubulares

Ejemplos de `examples/aisc_360_22/acero/tubulares/`. Campos de entrada y salida: [docs/formatos/acero.md](../../../../docs/formatos/acero.md). La copia congelada que leen las pruebas está en `pruebas/`.

| Ejemplo | Qué muestra |
| --- | --- |
| `rectangular_hss.json` | PTE rectangular compacto: compresión, tracción, flexión en x y en y, construcción e incendio. |
| `rectangular_hss_slender.json` | PTE rectangular con paredes esbeltas (E7, F7-3). |
| `circular_hss.json` | PTE redondo: compresión, tracción, flexión, construcción e incendio. |

## Comandos

Uno, con su resultado y sus memorias en `results/aisc_360_22/acero/tubulares/<ejemplo>/`:

```powershell
python -m structurelab_hfs.run examples/aisc_360_22/acero/tubulares/rectangular_hss.json --output --report --pdf
python -m structurelab_hfs.run examples/aisc_360_22/acero/tubulares/rectangular_hss_slender.json --output --report --pdf
python -m structurelab_hfs.run examples/aisc_360_22/acero/tubulares/circular_hss.json --output --report --pdf
```

Todos los de la carpeta (sin `pruebas/`):

```powershell
Get-ChildItem examples\aisc_360_22\acero\tubulares\*.json | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName --output --report --pdf | Out-Null
}
```

Sin `--output`, `--report` ni `--pdf` el resultado se imprime en pantalla y no se escribe nada.
