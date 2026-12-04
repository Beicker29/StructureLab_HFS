# Muros y vigas de acoplamiento (Guía 38)

Ejemplos de `examples/aisc_360_22/compuestos/muros/`. Campos de entrada y salida: [docs/formatos/compuestos.md](../../../../docs/formatos/compuestos.md). Cada ejemplo es una plantilla de ETABS que lee sus solicitaciones de los Excel del proyecto en `examples/etabs/` ([lista](../../../etabs/LEEME.md); [formato](../../../../docs/formatos/etabs.md)). Los de esta carpeta leen la viga 351 del modelo real, para iterar; algunos quedan INCOMPLETE con esas fuerzas ([hoja de ruta](../../../../docs/ROADMAP.md)). «Qué muestra» describe la copia congelada de `pruebas/`, que lee su elemento sintético de `examples/etabs/pruebas/`.

| Ejemplo | Qué muestra |
| --- | --- |
| `composite_wall.json` | Muro de placas: compresión, flexión y cortante e incendio (4.2.4d(d)) con las revisiones de la Guía 38. |
| `composite_c_wall.json` | Muro en C (alma en −3): tracción con flexión en el eje menor e incendio con temperatura constante. |
| `composite_c_wall_incendio_capas.json` | El mismo muro en C, de 5 m, en incendio con perfiles de temperatura en alma y alas (hoja «Temperaturas por capas»). |
| `composite_coupling_beam.json` | Viga de acoplamiento: flexión y cortante (A.3, Ec. 2-19) e incendio con perfil de concreto. |

## Comandos

Uno, con su resultado y sus memorias en `results/aisc_360_22/compuestos/muros/<ejemplo>/`:

```powershell
python -m structurelab_hfs.run examples/aisc_360_22/compuestos/muros/composite_wall.json
python -m structurelab_hfs.run examples/aisc_360_22/compuestos/muros/composite_c_wall.json
python -m structurelab_hfs.run examples/aisc_360_22/compuestos/muros/composite_c_wall_incendio_capas.json
python -m structurelab_hfs.run examples/aisc_360_22/compuestos/muros/composite_coupling_beam.json
```

Todos los de la carpeta (sin `pruebas/`):

```powershell
Get-ChildItem examples\aisc_360_22\compuestos\muros\*.json | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName | Out-Null
}
```

El resultado no se imprime: la consola solo muestra las rutas escritas. Con `--output`, `--report` o `--pdf` se escribe solo lo pedido (con una ruta, en esa ruta).
