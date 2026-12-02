# Tablas de ETABS: vigas

Excel exportados de ETABS para las plantillas de vigas de acero. Formato: [docs/formatos/etabs.md](../../../docs/formatos/etabs.md).
Las pruebas leen solo la copia congelada en `pruebas/`.

| Archivo | Contenido |
| --- | --- |
| `Element Forces - Ultimas.xlsx` | Tabla «Element Forces - Beams» con 15 combinaciones últimas (460 filas). Es la viga B264, Unique Name 351, de 2,58 m con 12 estaciones; algunas combinaciones traen filas Max y Min. |
| `Element Forces - Servicio.xlsx` | La misma tabla con 10 combinaciones de servicio. Todavía no se usa. |
| `Combinaciones.xlsx` | Hoja `Combinaciones`: las 15 últimas y las 10 de servicio, con `Tipo` y `Usar`. |

Plantillas que los usan (Cb de F1-1 por combinación y tramo, calculado con estos momentos):

```powershell
python -m structurelab_hfs.run examples/aisc_360_22/acero/W_IPE_HEA_HEB/viga_etabs.json
python -m structurelab_hfs.run examples/aisc_360_22/acero/W_IPE_HEA_HEB/diseno_viga_etabs.json
python -m structurelab_hfs.run examples/aisc_360_22/acero/C/diseno_canal_etabs.json
```
