# Pórticos especiales resistentes a momento (SMF), AISC 341-22

Ejemplos de `examples/aisc_341_22/SMF/`. Campos de entrada y salida: [docs/formatos/acero.md](../../../docs/formatos/acero.md). Cada ejemplo es una plantilla de ETABS que lee sus solicitaciones de los Excel del proyecto en `examples/etabs/` ([lista](../../etabs/LEEME.md); [formato](../../../docs/formatos/etabs.md)). Los de esta carpeta leen la viga 351 del modelo real, para iterar; algunos quedan INCOMPLETE con esas fuerzas ([hoja de ruta](../../../docs/ROADMAP.md)). «Qué muestra» describe la copia congelada de `pruebas/`, que lee su elemento sintético de `examples/etabs/pruebas/`.

| Ejemplo | Qué muestra |
| --- | --- |
| `viga_smf.json` | Viga de SMF W24X76, L = 9,144 m, arriostrada cada 2,032 m: ductilidad alta (D1.1), separación de D1.2b, arriostres del Apéndice 6 con Mr = Ry·Fy·Z y arriostres junto a las rótulas (D1.2c), como en los ejemplos 4.3.3 y 4.3.4 del Seismic Design Manual. |

## Comandos

Uno, con su resultado y sus memorias en `results/aisc_341_22/SMF/<ejemplo>/`:

```powershell
python -m structurelab_hfs.run examples/aisc_341_22/SMF/viga_smf.json
```

Todos los de la carpeta (sin `pruebas/`):

```powershell
Get-ChildItem examples\aisc_341_22\SMF\*.json | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName | Out-Null
}
```

El resultado no se imprime: la consola solo muestra las rutas escritas. Con `--output`, `--report` o `--pdf` se escribe solo lo pedido (con una ruta, en esa ruta).
