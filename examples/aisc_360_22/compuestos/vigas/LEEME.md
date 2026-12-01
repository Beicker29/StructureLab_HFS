# Vigas compuestas

Ejemplos de `examples/aisc_360_22/compuestos/vigas/`. Campos de entrada y salida: [docs/formatos/compuestos.md](../../../../docs/formatos/compuestos.md). La copia congelada que leen las pruebas está en `pruebas/`.

| Ejemplo | Qué muestra |
| --- | --- |
| `composite_beam.json` | Viga compuesta con conectores (losa en la cara +2): flexión y cortante, vaciado sin apuntalar, deflexiones e incendio. |

## Comandos

Uno, con su resultado y sus memorias en `results/aisc_360_22/compuestos/vigas/<ejemplo>/`:

```powershell
python -m structurelab_hfs.run examples/aisc_360_22/compuestos/vigas/composite_beam.json --output --report --pdf
```

Todos los de la carpeta (sin `pruebas/`):

```powershell
Get-ChildItem examples\aisc_360_22\compuestos\vigas\*.json | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName --output --report --pdf | Out-Null
}
```

Sin `--output`, `--report` ni `--pdf` el resultado se imprime en pantalla y no se escribe nada.
