# Perfiles laminados W y canal

Ejemplos de `examples/aisc_360_22/acero/laminados/`. Campos de entrada y salida: [docs/formatos/acero.md](../../../../docs/formatos/acero.md). La copia congelada que leen las pruebas está en `pruebas/`.

| Ejemplo | Qué muestra |
| --- | --- |
| `w_shape.json` | W con compresión, tracción, flexión en x y en y, flexocompresión biaxial con cortante, tracción con flexión, construcción e incendio (550 °C y 180 °C). |
| `channel.json` | Canal C15X50 con compresión (pandeo flexotorsional), tracción, flexión, construcción e incendio. |
| `multi_member.json` | Dos perfiles en un archivo: W8X10 con alma esbelta y W14X90 con arriostramiento desplazado (E4(d)). |

## Comandos

Uno, con su resultado y sus memorias en `results/aisc_360_22/acero/laminados/<ejemplo>/`:

```powershell
python -m structurelab_hfs.run examples/aisc_360_22/acero/laminados/w_shape.json --output --report --pdf
python -m structurelab_hfs.run examples/aisc_360_22/acero/laminados/channel.json --output --report --pdf
python -m structurelab_hfs.run examples/aisc_360_22/acero/laminados/multi_member.json --output --report --pdf
```

Todos los de la carpeta (sin `pruebas/`):

```powershell
Get-ChildItem examples\aisc_360_22\acero\laminados\*.json | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName --output --report --pdf | Out-Null
}
```

Sin `--output`, `--report` ni `--pdf` el resultado se imprime en pantalla y no se escribe nada.
