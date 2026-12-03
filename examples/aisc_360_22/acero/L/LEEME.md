# Ángulos simples (hoja L)

Ejemplos de `examples/aisc_360_22/acero/L/`. Campos de entrada y salida: [docs/formatos/acero.md](../../../../docs/formatos/acero.md). Cada ejemplo es una plantilla de ETABS que lee sus solicitaciones de los Excel del proyecto en `examples/etabs/` ([lista](../../../etabs/LEEME.md)): el archivo de fuerzas de su tipo de miembro, su Unique Name y `Combinaciones.xlsx` ([formato](../../../../docs/formatos/etabs.md)). Salvo los `*_etabs.json` (viga 351, de un modelo real), las filas son sintéticas: las fuerzas del ejemplo con el formato de ETABS. La copia congelada que leen las pruebas está en `pruebas/`.

| Ejemplo | Qué muestra |
| --- | --- |
| `single_angle.json` | Ángulo simple: compresión por E5, tracción, flexión en eje geométrico y en eje principal (Mx_3 y My_2 con el talón), construcción. |
| `diseno_angulo.json` | Diseño: 3 opciones de una diagonal de OCBF, L = 2,5 m, con compresión por E5 y tracción (An/Ag). |

## Comandos

Uno, con su resultado y sus memorias en `results/aisc_360_22/acero/L/<ejemplo>/`:

```powershell
python -m structurelab_hfs.run examples/aisc_360_22/acero/L/single_angle.json
python -m structurelab_hfs.run examples/aisc_360_22/acero/L/diseno_angulo.json
```

Todos los de la carpeta (sin `pruebas/`):

```powershell
Get-ChildItem examples\aisc_360_22\acero\L\*.json | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName | Out-Null
}
```

El resultado no se imprime: la consola solo muestra las rutas escritas. Con `--output`, `--report` o `--pdf` se escribe solo lo pedido (con una ruta, en esa ruta).

Los `diseno_*.json` son diseños: proponen las N opciones más baratas de la hoja que cumplen, primero las usualmente disponibles. Dejan un resumen `<nombre>.json` y una memoria por opción, `<nombre>_opcion<k>_<perfil>.txt` y `.pdf` ([formato](../../../../docs/formatos/acero.md#diseño)). Los costos unitarios de los ejemplos son ilustrativos.
