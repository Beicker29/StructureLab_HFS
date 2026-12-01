# Miembros rellenos

Ejemplos de `examples/aisc_360_22/compuestos/rellenos/`. Campos de entrada y salida: [docs/formatos/compuestos.md](../../../../docs/formatos/compuestos.md). La copia congelada que leen las pruebas está en `pruebas/`.

| Ejemplo | Qué muestra |
| --- | --- |
| `composite_filled.json` | PTE relleno: compresión, flexión y cortante, segundo orden (Apéndice 8.1), vaciado e incendio. |
| `composite_filled_bars.json` | PTE redondo relleno con barras, con incendio de acero, concreto y barras. |
| `composite_box.json` | Cajón soldado relleno con flexión biaxial y factor de forma (Guía 6). |
| `composite_high_strength.json` | Relleno de alta resistencia (Apéndice 2). |
| `composite_method2.json` | Interacción por el método 2 y el método 2 simplificado (Commentary I5). |

## Comandos

Uno, con su resultado y sus memorias en `results/aisc_360_22/compuestos/rellenos/<ejemplo>/`:

```powershell
python -m structurelab_hfs.run examples/aisc_360_22/compuestos/rellenos/composite_filled.json --output --report --pdf
python -m structurelab_hfs.run examples/aisc_360_22/compuestos/rellenos/composite_filled_bars.json --output --report --pdf
python -m structurelab_hfs.run examples/aisc_360_22/compuestos/rellenos/composite_box.json --output --report --pdf
python -m structurelab_hfs.run examples/aisc_360_22/compuestos/rellenos/composite_high_strength.json --output --report --pdf
python -m structurelab_hfs.run examples/aisc_360_22/compuestos/rellenos/composite_method2.json --output --report --pdf
```

Todos los de la carpeta (sin `pruebas/`):

```powershell
Get-ChildItem examples\aisc_360_22\compuestos\rellenos\*.json | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName --output --report --pdf | Out-Null
}
```

Sin `--output`, `--report` ni `--pdf` el resultado se imprime en pantalla y no se escribe nada.
