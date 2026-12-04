# Ángulos dobles (hoja 2L)

Ejemplos de `examples/aisc_360_22/acero/2L/`. Campos de entrada y salida: [docs/formatos/acero.md](../../../../docs/formatos/acero.md). Cada ejemplo es una plantilla de ETABS que lee sus solicitaciones de los Excel del proyecto en `examples/etabs/` ([lista](../../../etabs/LEEME.md); [formato](../../../../docs/formatos/etabs.md)). Los de esta carpeta leen la viga 351 del modelo real, para iterar; algunos quedan INCOMPLETE con esas fuerzas ([hoja de ruta](../../../../docs/ROADMAP.md)). «Qué muestra» describe la copia congelada de `pruebas/`, que lee su elemento sintético de `examples/etabs/pruebas/`.

| Ejemplo | Qué muestra |
| --- | --- |
| `double_angle.json` | Ángulo doble (E6, F9): compresión, tracción, flexión con las alas verticales en tracción y en compresión, construcción. |
| `diseno_cercha_2l.json` | Diseño: 3 opciones de un cordón de cercha (gravedad), L = 3 m, con compresión por E6 y tracción (An/Ag); el PB de cada 2L sale de su L. |

## Comandos

Uno, con su resultado y sus memorias en `results/aisc_360_22/acero/2L/<ejemplo>/`:

```powershell
python -m structurelab_hfs.run examples/aisc_360_22/acero/2L/double_angle.json
python -m structurelab_hfs.run examples/aisc_360_22/acero/2L/diseno_cercha_2l.json
```

Todos los de la carpeta (sin `pruebas/`):

```powershell
Get-ChildItem examples\aisc_360_22\acero\2L\*.json | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName | Out-Null
}
```

El resultado no se imprime: la consola solo muestra las rutas escritas. Con `--output`, `--report` o `--pdf` se escribe solo lo pedido (con una ruta, en esa ruta).

Los `diseno_*.json` son diseños: proponen las N opciones más baratas de la hoja que cumplen, primero las usualmente disponibles. Dejan un resumen `<nombre>.json` y una memoria por opción, `<nombre>_opcion<k>_<perfil>.txt` y `.pdf` ([formato](../../../../docs/formatos/acero.md#diseño)). Los costos unitarios de los ejemplos son ilustrativos.
