# StructureLab_HFS

Motor de cálculo de la **resistencia de miembros de acero** según ANSI/AISC 360-22,
solo LRFD: capítulos D (tracción), E (compresión), F (flexión), G (cortante), H
(interacción de fuerza axial y flexión) e I (miembros compuestos: PTE rellenos, W embebidos, vigas,
muros de placas y anclajes de componentes), con los Apéndices 2, 4 (incendio, método simple) y 6 (arriostramiento de miembros)
(`a360-22w.pdf` y erratas de enero 2025 y septiembre 2026, copias locales en `references/` que no se versionan). Perfiles del catálogo
`src/structurelab_hfs/data/sections.xlsx` (base AISC v16 métrica + PTE) o barras macizas definidas en
la entrada.

Todas las solicitaciones salen de las tablas que ETABS exporta a Excel: la entrada es una plantilla con el miembro y las
rutas de esas tablas ([formato](docs/formatos/etabs.md)). El resultado es estructurado y en memoria: familia, clasificación B4.1a,
disposiciones aplicadas, cada modo de pandeo con sus variables y ecuaciones,
resistencia nominal gobernante, resistencia de diseño LRFD (φPn), obligaciones
normativas y limitaciones. Está pensado para que una futura aplicación web llame
directamente al motor.

> No es una certificación AISC global. `PASS` significa que se evaluaron todos los
> estados límite exigidos por los capítulos aplicables a cada demanda, que cada
> demanda no supera su resistencia de diseño y que la interacción (H1, H2 en ángulos simples, H4) es ≤ 1. El
> programa trabaja solo con LRFD. Las longitudes efectivas, el análisis de segundo orden
> (Capítulo C), las combinaciones de carga, las conexiones, la torsión y demás capítulos
> quedan fuera del alcance.

## Estado

Lo implementado hoy; lo que falta está en la [hoja de ruta](docs/ROADMAP.md) y el porqué de cada criterio, en el
documento de su capítulo. Todas las salidas incluyen el resultado en JSON y la memoria en texto y PDF.

| Miembro | Revisiones | Formato |
| --- | --- | --- |
| Perfiles laminados (W, canal, PTE, ángulos simples y dobles) y barras macizas | Tracción (D), compresión (E), flexión (F), cortante (G) e interacción (H1, H2 en ángulos simples, H4); construcción e incendio (Apéndice 4) | [acero](docs/formatos/acero.md) |
| I armadas soldadas | F4 y F5, cortante con rigidizadores transversales (G2.2, G2.3, G2.4) | [acero](docs/formatos/acero.md) |
| Compuestos rellenos y embebidos | I2 a I5, barras internas, Apéndice 2, anclajes (I8.3) e incendio | [compuestos](docs/formatos/compuestos.md) |
| Vigas compuestas | Flexión positiva y negativa, cortante, conectores, construcción, deflexiones e incendio | [compuestos](docs/formatos/compuestos.md) |
| Muros de placas, muros en C y vigas de acoplamiento | I2.3, I3.5, I4 e I5(c); Guía 38 para los muros en C y las vigas de acoplamiento | [compuestos](docs/formatos/compuestos.md) |
| Diseño de perfiles del catálogo (hojas W_IPE_HEA_HEB, C, L y 2L; PTE cuando tengan PB) | Las N opciones más baratas que cumplen, primero las usualmente disponibles, con una memoria cada una | [diseño](docs/formatos/acero.md#diseño) |
| Peso, área superficial y costo | En toda memoria (capítulo 13 y primera hoja), con `quantities` y `cost`; no es norma | [costo](docs/formatos/acero.md#peso-área-superficial-y-costo) |
| Solicitaciones desde ETABS | La única entrada: plantillas que toman todas las estaciones de las combinaciones elegidas de la tabla Element Forces, con su condición (última, sobrerresistencia, construcción o incendio, con sus temperaturas), para verificar o diseñar; una memoria por Unique Name | [ETABS](docs/formatos/etabs.md) |
| Clasificación y AISC 341-22 | Tipo, nivel sísmico y sistema, obligatoria; relaciones ancho-espesor de ductilidad alta y moderada (D1.1), esbeltez de riostras y separación de los arriostres de vigas (D1.2), obligatorias; capítulo 5 de la memoria |
| Arriostramientos (Apéndice 6) | Resistencia y rigidez requeridas de los arriostres laterales (panel y puntual) y torsionales, por tramo con las estaciones de ETABS, y los de D1.2 y D1.2c; capítulo 11, informativo | [Apéndice 6](docs/appendix-6.md) | [clasificación](docs/formatos/acero.md#clasificación-del-miembro), [AISC 341](docs/aisc-341.md) |

## Instalación

Requiere Python 3.12 o superior.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

El extra `pdf` (fpdf2, incluido en `dev`) genera la memoria en PDF. En VS Code el entorno `.venv` se activa solo en cada
terminal nueva (`.vscode/settings.json`); si la terminal ya estaba abierta, ciérrela y abra otra.

## Uso

```powershell
python -m structurelab_hfs.run <entrada.json>
```

Deja el resultado en JSON y la memoria en texto y PDF en `results/`, con la misma estructura de `examples/`; la
consola solo muestra las rutas escritas. `python -m structurelab_hfs.run --help` lista las opciones; los campos de
entrada y salida están en [docs/formatos/](docs/formatos/) y los comandos de cada ejemplo, en el `LEEME.md` de su carpeta.

## Ejemplos

En [examples/](examples/README.md), por norma; los de acero, por hoja de `sections.xlsx` (familia), y los compuestos, por tipología. Cada carpeta tiene un `LEEME.md` con sus
ejemplos y sus comandos, y una copia congelada en `pruebas/`, la única que leen las pruebas y la CI. `results/` es salida
generada y no se versiona.

## Documentación

- [Decisiones del usuario](docs/decision.md): herramientas y formato, e índice de las normativas por capítulo
- [Formatos de entrada y salida](docs/formatos/): [acero](docs/formatos/acero.md), [compuestos](docs/formatos/compuestos.md) y [ETABS](docs/formatos/etabs.md)
- [Ejemplos](examples/README.md)
- [Arquitectura](docs/architecture.md)
- [Ejes y signos (convención de ETABS)](docs/axes.md)
- [AISC 341-22, primera etapa](docs/aisc-341.md)
- [Capítulo D: alcance, verificación y decisiones](docs/chapter-d.md)
- [Capítulo E: alcance, familias, verificación y decisiones](docs/chapter-e.md)
- [Verificación con los AISC Design Examples v16.0](docs/design-examples.md)
- [Capítulo F: alcance, verificación, decisiones e incidencias del catálogo](docs/chapter-f.md)
- [Capítulo G: alcance, verificación y decisiones](docs/chapter-g.md)
- [Capítulo H: alcance, verificación y decisiones](docs/chapter-h.md)
- [Capítulo I: alcance, verificación y decisiones](docs/chapter-i.md)
- [Apéndice 4: incendio por el método simple](docs/appendix-4.md)
- [AISC Design Guides 6 y 38](docs/design-guides.md)
- [Pruebas y validación](CONTRIBUTING.md)
- [Hoja de ruta](docs/ROADMAP.md)
