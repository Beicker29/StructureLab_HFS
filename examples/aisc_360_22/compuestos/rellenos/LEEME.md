# Miembros rellenos

Ejemplos de `examples/aisc_360_22/compuestos/rellenos/`. Campos de entrada y salida: [docs/formatos/compuestos.md](../../../../docs/formatos/compuestos.md). Cada ejemplo es una plantilla de ETABS que lee sus solicitaciones de los Excel del proyecto en `examples/etabs/` ([lista](../../../etabs/LEEME.md); [formato](../../../../docs/formatos/etabs.md)). Los de esta carpeta leen la viga 351 del modelo real, para iterar; algunos quedan INCOMPLETE con esas fuerzas ([hoja de ruta](../../../../docs/ROADMAP.md)). «Qué muestra» describe la copia congelada de `pruebas/`, que lee su elemento sintético de `examples/etabs/pruebas/`.

| Ejemplo | Qué muestra |
| --- | --- |
| `composite_filled.json` | PTE relleno: compresión, flexión y cortante, vaciado e incendio. |
| `composite_filled_bars.json` | PTE redondo relleno con barras, con incendio de acero, concreto y barras. |
| `composite_box.json` | Cajón soldado relleno con flexión biaxial y factor de forma (Guía 6). |
| `composite_high_strength.json` | Relleno de alta resistencia (Apéndice 2). |
| `composite_method2.json` | Interacción por el método 2 (Commentary I5) y vaciado. |
| `composite_method2_simplificado.json` | Interacción por el método 2 simplificado (Commentary I5). |

## Comandos

Uno, con su resultado y sus memorias en `results/aisc_360_22/compuestos/rellenos/<ejemplo>/`:

```powershell
python -m structurelab_hfs.run examples/aisc_360_22/compuestos/rellenos/composite_filled.json
python -m structurelab_hfs.run examples/aisc_360_22/compuestos/rellenos/composite_filled_bars.json
python -m structurelab_hfs.run examples/aisc_360_22/compuestos/rellenos/composite_box.json
python -m structurelab_hfs.run examples/aisc_360_22/compuestos/rellenos/composite_high_strength.json
python -m structurelab_hfs.run examples/aisc_360_22/compuestos/rellenos/composite_method2.json
python -m structurelab_hfs.run examples/aisc_360_22/compuestos/rellenos/composite_method2_simplificado.json
```

Todos los de la carpeta (sin `pruebas/`):

```powershell
Get-ChildItem examples\aisc_360_22\compuestos\rellenos\*.json | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName | Out-Null
}
```

El resultado no se imprime: la consola solo muestra las rutas escritas. Con `--output`, `--report` o `--pdf` se escribe solo lo pedido (con una ruta, en esa ruta).
