# Muros y vigas de acoplamiento (Guía 38)

Ejemplos de `examples/aisc_360_22/compuestos/muros/`. Campos de entrada y salida: [docs/formatos/compuestos.md](../../../../docs/formatos/compuestos.md). La copia congelada que leen las pruebas está en `pruebas/`.

| Ejemplo | Qué muestra |
| --- | --- |
| `composite_wall.json` | Muro de placas: compresión, flexión y cortante, incendio (4.2.4d(d)) y segundo orden. |
| `composite_c_wall.json` | Muro en C (alma en −3): tracción con flexión en el eje menor e incendio con perfil y constante. |
| `composite_coupling_beam.json` | Viga de acoplamiento: flexión y cortante (A.3, Ec. 2-19) e incendio con perfil de concreto. |

## Comandos

Uno, con su resultado y sus memorias en `results/aisc_360_22/compuestos/muros/<ejemplo>/`:

```powershell
python -m structurelab_hfs.run examples/aisc_360_22/compuestos/muros/composite_wall.json
python -m structurelab_hfs.run examples/aisc_360_22/compuestos/muros/composite_c_wall.json
python -m structurelab_hfs.run examples/aisc_360_22/compuestos/muros/composite_coupling_beam.json
```

Todos los de la carpeta (sin `pruebas/`):

```powershell
Get-ChildItem examples\aisc_360_22\compuestos\muros\*.json | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName | Out-Null
}
```

El resultado no se imprime: la consola solo muestra las rutas escritas. Con `--output`, `--report` o `--pdf` se escribe solo lo pedido (con una ruta, en esa ruta).
