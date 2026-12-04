# Canales (hoja C)

Ejemplos de `examples/aisc_360_22/acero/C/`. Campos de entrada y salida: [docs/formatos/acero.md](../../../../docs/formatos/acero.md). Cada ejemplo es una plantilla de ETABS que lee sus solicitaciones de los Excel del proyecto en `examples/etabs/` ([lista](../../../etabs/LEEME.md); [formato](../../../../docs/formatos/etabs.md)). Los de esta carpeta leen la viga 351 del modelo real, para iterar; algunos quedan INCOMPLETE con esas fuerzas ([hoja de ruta](../../../../docs/ROADMAP.md)). «Qué muestra» describe la copia congelada de `pruebas/`, que lee su elemento sintético de `examples/etabs/pruebas/`.

| Ejemplo | Qué muestra |
| --- | --- |
| `channel.json` | Canal C15X50 con compresión (pandeo flexotorsional), tracción, flexión, construcción e incendio. |
| `diseno_canal_etabs.json` | Plantilla de ETABS de diseño: 3 canales que cumplen las 460 estaciones del Unique Name 351, con arriostramiento a media luz (Cb de F1-1 por tramo). |
| `diseno_canal.json` | Diseño: 3 opciones de una correa de cubierta (gravedad), L = 6 m, con flexión positiva y negativa (succión), construcción y deflexiones escaladas desde C10X15.3. |

## Comandos

Uno, con su resultado y sus memorias en `results/aisc_360_22/acero/C/<ejemplo>/`:

```powershell
python -m structurelab_hfs.run examples/aisc_360_22/acero/C/channel.json
python -m structurelab_hfs.run examples/aisc_360_22/acero/C/diseno_canal_etabs.json
python -m structurelab_hfs.run examples/aisc_360_22/acero/C/diseno_canal.json
```

Todos los de la carpeta (sin `pruebas/`):

```powershell
Get-ChildItem examples\aisc_360_22\acero\C\*.json | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName | Out-Null
}
```

El resultado no se imprime: la consola solo muestra las rutas escritas. Con `--output`, `--report` o `--pdf` se escribe solo lo pedido (con una ruta, en esa ruta).

Los `diseno_*.json` son diseños: proponen las N opciones más baratas de la hoja que cumplen, primero las usualmente disponibles. Dejan un resumen `<nombre>.json` y una memoria por opción, `<nombre>_opcion<k>_<perfil>.txt` y `.pdf` ([formato](../../../../docs/formatos/acero.md#diseño)). Los costos unitarios de los ejemplos son ilustrativos.
