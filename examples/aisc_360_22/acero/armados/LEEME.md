# I armadas soldadas

Ejemplos de `examples/aisc_360_22/acero/armados/`. Campos de entrada y salida: [docs/formatos/acero.md](../../../../docs/formatos/acero.md). La copia congelada que leen las pruebas está en `pruebas/`.

| Ejemplo | Qué muestra |
| --- | --- |
| `built_up_i.json` | I de alas distintas en F4 (cada ala comprimida), I de alma esbelta en F5 y la misma I con rigidizadores transversales en panel interior (G2.2) y extremo (G2.3). |

## Comandos

Uno, con su resultado y sus memorias en `results/aisc_360_22/acero/armados/<ejemplo>/`:

```powershell
python -m structurelab_hfs.run examples/aisc_360_22/acero/armados/built_up_i.json
```

Todos los de la carpeta (sin `pruebas/`):

```powershell
Get-ChildItem examples\aisc_360_22\acero\armados\*.json | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName | Out-Null
}
```

El resultado no se imprime: la consola solo muestra las rutas escritas. Con `--output`, `--report` o `--pdf` se escribe solo lo pedido (con una ruta, en esa ruta).
