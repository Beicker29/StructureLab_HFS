# I armadas soldadas

Ejemplos de `examples/aisc_360_22/acero/armados/`. Campos de entrada y salida: [docs/formatos/acero.md](../../../../docs/formatos/acero.md). Cada ejemplo es una plantilla de ETABS que lee sus solicitaciones de los Excel del proyecto en `examples/etabs/` ([lista](../../../etabs/LEEME.md)): el archivo de fuerzas de su tipo de miembro, su Unique Name y `Combinaciones.xlsx` ([formato](../../../../docs/formatos/etabs.md)). Salvo los `*_etabs.json` (viga 351, de un modelo real), las filas son sintéticas: las fuerzas del ejemplo con el formato de ETABS. La copia congelada que leen las pruebas está en `pruebas/`.

| Ejemplo | Qué muestra |
| --- | --- |
| `built_up_i_pl900_ala_ancha.json` | I de alas distintas (PL900) en F4, con el ala ancha comprimida y Cb = 1,14. |
| `built_up_i_pl900_ala_angosta.json` | La misma I de alas distintas, con el ala angosta comprimida. |
| `built_up_i_pl1200.json` | I de alma esbelta y ala no compacta (PL1200) en F5. |
| `built_up_i_pl1200_panel_interior.json` | La misma I con rigidizadores transversales a = 1500 mm, panel interior (G2.2). |
| `built_up_i_pl1200_panel_extremo.json` | La misma I con rigidizadores, panel extremo (G2.3). |

## Comandos

Uno, con su resultado y sus memorias en `results/aisc_360_22/acero/armados/<ejemplo>/`:

```powershell
python -m structurelab_hfs.run examples/aisc_360_22/acero/armados/built_up_i_pl900_ala_ancha.json
python -m structurelab_hfs.run examples/aisc_360_22/acero/armados/built_up_i_pl900_ala_angosta.json
python -m structurelab_hfs.run examples/aisc_360_22/acero/armados/built_up_i_pl1200.json
python -m structurelab_hfs.run examples/aisc_360_22/acero/armados/built_up_i_pl1200_panel_interior.json
python -m structurelab_hfs.run examples/aisc_360_22/acero/armados/built_up_i_pl1200_panel_extremo.json
```

Todos los de la carpeta (sin `pruebas/`):

```powershell
Get-ChildItem examples\aisc_360_22\acero\armados\*.json | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName | Out-Null
}
```

El resultado no se imprime: la consola solo muestra las rutas escritas. Con `--output`, `--report` o `--pdf` se escribe solo lo pedido (con una ruta, en esa ruta).
