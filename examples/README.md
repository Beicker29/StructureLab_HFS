# Ejemplos

Entradas válidas y documentadas, versionadas en Git. Cada carpeta tiene un `LEEME.md` con sus ejemplos y sus comandos;
los campos de entrada y de salida están, una sola vez, en [docs/formatos/](../docs/formatos/).

Todas las solicitaciones salen de tablas de ETABS: cada ejemplo es una plantilla con el bloque `etabs`
([formato](../docs/formatos/etabs.md)). Los Excel son los 7 de un proyecto, en `etabs/`: fuerzas de vigas, columnas y
diagonales (últimas y servicio) y combinaciones. Los ejemplos de trabajo leen la viga 351 de un modelo real; las copias de
`pruebas/` leen elementos **sintéticos** de `etabs/pruebas/` (las fuerzas de cada ejemplo con el formato de ETABS), que
muestran lo que dice la columna «Qué muestra» de cada `LEEME.md` ([detalle](etabs/LEEME.md)).

Dos copias de cada ejemplo:

- **Para iterar**: los archivos de cada carpeta. Se pueden cambiar libremente para probar perfiles, cargas o datos: ninguna
  prueba los lee.
- **Diseños**: los `diseno_*.json` proponen las N opciones más baratas de una hoja del catálogo, con una memoria cada una;
  los demás son verificaciones de un perfil dado.
- **Para las pruebas**: `pruebas/` dentro de cada carpeta, una copia congelada que leen las pruebas, la CI y las huellas
  (`tests/frozen_examples.py`). Solo cambia con un cambio de cálculo o de formato registrado.

```text
examples/
├── aisc_360_22/             ANSI/AISC 360-22, LRFD
│   ├── acero/               una carpeta por hoja de sections.xlsx, más armados y macizos
│   │   ├── W_IPE_HEA_HEB/   perfiles W (también IPE, HEA, HEB)
│   │   ├── C/               canales
│   │   ├── L/               ángulo simple
│   │   ├── 2L/              ángulo doble
│   │   ├── PTE_RECT/        PTE rectangulares (compacto y esbelto)
│   │   ├── PTE_RED/         PTE redondos
│   │   ├── armados/         I armadas soldadas (F4, F5) y almas con rigidizadores (G2.2, G2.3); sin hoja en el catálogo
│   │   └── macizos/         barra rectangular definida en la entrada; sin hoja en el catálogo
│   └── compuestos/
│       ├── rellenos/        PTE y cajones rellenos: con barras, alta resistencia, método 2, factor de forma
│       ├── embebidos/       W embebido y anclaje (I8.3)
│       ├── vigas/           viga compuesta con conectores, construcción e incendio
│       └── muros/           muro de placas, muro en C y viga de acoplamiento (Guía 38)
├── aisc_341_22/             ANSI/AISC 341-22, una carpeta por sistema sísmico
│   └── SMF/                 pórticos especiales resistentes a momento
└── etabs/                   los 7 Excel de ETABS del proyecto (vigas, columnas y diagonales, últimas y servicio;
                             combinaciones), con su pruebas/
```

Las salidas van a `results/`, con la misma estructura de carpetas y una carpeta con el nombre de cada ejemplo:
`results/aisc_360_22/acero/W_IPE_HEA_HEB/w_shape/w_shape.json`, `.txt` y `.pdf`. `results/` es salida generada e ignorada por
Git; el motor nunca la lee. Los comandos se corren desde la raíz del repositorio, con el entorno activado (en VS Code se
activa solo al abrir una terminal).

| Carpeta | Instructivo |
| --- | --- |
| `aisc_360_22/acero/W_IPE_HEA_HEB` | [LEEME.md](aisc_360_22/acero/W_IPE_HEA_HEB/LEEME.md) |
| `aisc_360_22/acero/C` | [LEEME.md](aisc_360_22/acero/C/LEEME.md) |
| `aisc_360_22/acero/L` | [LEEME.md](aisc_360_22/acero/L/LEEME.md) |
| `aisc_360_22/acero/2L` | [LEEME.md](aisc_360_22/acero/2L/LEEME.md) |
| `aisc_360_22/acero/PTE_RECT` | [LEEME.md](aisc_360_22/acero/PTE_RECT/LEEME.md) |
| `aisc_360_22/acero/PTE_RED` | [LEEME.md](aisc_360_22/acero/PTE_RED/LEEME.md) |
| `aisc_360_22/acero/armados` | [LEEME.md](aisc_360_22/acero/armados/LEEME.md) |
| `aisc_360_22/acero/macizos` | [LEEME.md](aisc_360_22/acero/macizos/LEEME.md) |
| `aisc_360_22/compuestos/rellenos` | [LEEME.md](aisc_360_22/compuestos/rellenos/LEEME.md) |
| `aisc_360_22/compuestos/embebidos` | [LEEME.md](aisc_360_22/compuestos/embebidos/LEEME.md) |
| `aisc_360_22/compuestos/vigas` | [LEEME.md](aisc_360_22/compuestos/vigas/LEEME.md) |
| `aisc_360_22/compuestos/muros` | [LEEME.md](aisc_360_22/compuestos/muros/LEEME.md) |
| `aisc_341_22/SMF` | [LEEME.md](aisc_341_22/SMF/LEEME.md) |
| `etabs` | [LEEME.md](etabs/LEEME.md) |

Todos los ejemplos (sin `pruebas/`):

```powershell
Get-ChildItem examples -Recurse -Filter *.json | Where-Object { $_.DirectoryName -notlike '*pruebas*' } | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName | Out-Null
}
```
