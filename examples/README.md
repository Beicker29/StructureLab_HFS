# Ejemplos

Entradas válidas y documentadas, versionadas en Git. Cada carpeta tiene un `LEEME.md` con sus ejemplos y sus comandos;
los campos de entrada y de salida están, una sola vez, en [docs/formatos/](../docs/formatos/).

Dos copias de cada ejemplo:

- **Para iterar**: los archivos de cada carpeta. Se pueden cambiar libremente para probar perfiles, cargas o datos: ninguna
  prueba los lee.
- **Para las pruebas**: `pruebas/` dentro de cada carpeta, una copia congelada que leen las pruebas y la CI
  (`tests/frozen_examples.py`). Solo cambia con un cambio de cálculo o de formato registrado.

```text
examples/
└── aisc_360_22/             ANSI/AISC 360-22, LRFD
    ├── acero/
    │   ├── laminados/       W y canal; varios perfiles en un archivo
    │   ├── armados/         I armadas soldadas (F4, F5) y almas con rigidizadores (G2.2, G2.3)
    │   ├── tubulares/       PTE rectangulares (compacto y esbelto) y redondos
    │   ├── angulos/         ángulo simple y doble
    │   └── macizos/         barra rectangular
    └── compuestos/
        ├── rellenos/        PTE y cajones rellenos: con barras, alta resistencia, método 2, factor de forma
        ├── embebidos/       W embebido, anclaje (I8.3) y segundo orden (Apéndice 8.1)
        ├── vigas/           viga compuesta con conectores, construcción e incendio
        └── muros/           muro de placas, muro en C y viga de acoplamiento (Guía 38)
```

Las salidas van a `results/`, con la misma estructura de carpetas y una carpeta con el nombre de cada ejemplo:
`results/aisc_360_22/acero/laminados/w_shape/w_shape.json`, `.txt` y `.pdf`. `results/` es salida generada e ignorada por
Git; el motor nunca la lee. Los comandos se corren desde la raíz del repositorio, con el entorno activado (en VS Code se
activa solo al abrir una terminal).

| Carpeta | Instructivo |
| --- | --- |
| `aisc_360_22/acero/laminados` | [LEEME.md](aisc_360_22/acero/laminados/LEEME.md) |
| `aisc_360_22/acero/armados` | [LEEME.md](aisc_360_22/acero/armados/LEEME.md) |
| `aisc_360_22/acero/tubulares` | [LEEME.md](aisc_360_22/acero/tubulares/LEEME.md) |
| `aisc_360_22/acero/angulos` | [LEEME.md](aisc_360_22/acero/angulos/LEEME.md) |
| `aisc_360_22/acero/macizos` | [LEEME.md](aisc_360_22/acero/macizos/LEEME.md) |
| `aisc_360_22/compuestos/rellenos` | [LEEME.md](aisc_360_22/compuestos/rellenos/LEEME.md) |
| `aisc_360_22/compuestos/embebidos` | [LEEME.md](aisc_360_22/compuestos/embebidos/LEEME.md) |
| `aisc_360_22/compuestos/vigas` | [LEEME.md](aisc_360_22/compuestos/vigas/LEEME.md) |
| `aisc_360_22/compuestos/muros` | [LEEME.md](aisc_360_22/compuestos/muros/LEEME.md) |

Todos los ejemplos (sin `pruebas/`):

```powershell
Get-ChildItem examples -Recurse -Filter *.json | Where-Object { $_.DirectoryName -notlike '*pruebas*' } | ForEach-Object {
    python -m structurelab_hfs.run $_.FullName --output --report --pdf | Out-Null
}
```
