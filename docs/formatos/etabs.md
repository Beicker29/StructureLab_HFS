# Formato de entrada: solicitaciones desde ETABS

**Toda solicitación sale de las tablas que ETABS exporta a Excel** (decisión del usuario, 2026-12-03): la plantilla es la
única entrada JSON, de verificación o de diseño. Describe el miembro ([acero.md](acero.md), [compuestos.md](compuestos.md)) y
lleva el bloque `etabs`; no admite `cases`, `name`, `P`, `Mx_3`, `My_2`, `Vy_2`, `Vx_3`, `condition` ni `fire` (error
`ETABS_TEMPLATE_INVALID`), y una entrada sin `etabs` se rechaza (`ETABS_TEMPLATE_REQUIRED`). Las deflexiones
(`serviceability`) y las fuerzas de los anclajes (`composite.anchor`) siguen siendo datos del analista.

**Archivos de un proyecto.** Las solicitaciones de todos los miembros del proyecto van en 7 Excel (indicación del usuario,
2026-12-03): las tablas de fuerzas de vigas, columnas y diagonales, cada una de últimas y de servicio, y un solo
`Combinaciones.xlsx`. Cada plantilla dice de cuál saca las suyas (`forces`), con qué combinaciones (`combinations`) y de qué
elementos (`unique_names`). Ejemplo: [examples/etabs/](../../examples/etabs/LEEME.md), con la viga 351 de un modelo real; su copia
congelada de `pruebas/` agrega elementos sintéticos para las pruebas (las fuerzas de los ejemplos con el formato de ETABS,
`Story` = `Sintético`).

```json
{
  "classification": {"member_role": "beam", "seismic_level": "nsrs", "system": "GRAVITY"},
  "section_name": "W6X8_5",
  "material": "ASTM A36",
  "flexure": {"tension_flange_holes": false, "Cb": 1.0},
  "lengths": {"ultimate": {"Lx_3": 2580, "Ly_2": 2580, "Lz_1": 2580}},
  "tension": {"An_Ag": 1.0, "U": 1.0},
  "quantities": {"fabricated_length": 2580},
  "etabs": {
    "forces": "../../../etabs/Element Forces - Vigas - Ultimas.xlsx",
    "combinations": "../../../etabs/Combinaciones.xlsx",
    "unique_names": ["351"]
  }
}
```

## Bloque `etabs`

| Campo | Descripción |
| --- | --- |
| `forces` | Ruta del Excel de fuerzas últimas, relativa a la plantilla. |
| `combinations` | Ruta del Excel de combinaciones, relativa a la plantilla. |
| `unique_names` | Los Unique Name de ETABS de los elementos que forman el miembro, sin repetir. |

**Unificación:** el analista garantiza que los Unique Name declarados se unifican en un mismo miembro, con
características exactamente iguales (perfil, material, longitudes y arriostramiento). La tabla no permite comprobarlo:
solo se comparan las longitudes, y si difieren más de 1 % se advierte.

## Tabla de fuerzas

Se lee la hoja «Element Forces - Beams», «Element Forces - Columns» o «Element Forces - Braces», la que tenga los
elementos.

- **Columnas requeridas:** `Unique Name`, `Output Case`, `Case Type`, `Step Type`, `Station` (m), `P`, `V2`, `V3` (kN), `T`,
  `M2` y `M3` (kN-m). `Element` es opcional.
- **Unidades:** las de la fila de unidades. Si no son m, kN y kN-m, la importación da error.
- **Filas que entran:**
  - solo las de tipo `Combination` cuya combinación está en el Excel de combinaciones;
  - todas las estaciones, de todas esas combinaciones, de todos los elementos declarados: cada fila es un case;
  - Max y Min de una envolvente son dos casos distintos;
  - una estación compartida por dos subelementos aparece dos veces, cada una con su `Element`.
- **Nombre del case:** `<Unique Name> · <combinación> [Max|Min] · x = <estación> m (<Element>)`.
- **Ejes y signos:** los de ETABS, que son los del programa ([axes.md](../axes.md)).

  | Programa | ETABS |
  | --- | --- |
  | `P` | P (tracción positiva) |
  | `Vy_2`, `Vx_3` | V2, V3 |
  | `My_2`, `Mx_3` | M2, M3 |

- **Cb:** si la plantilla no declara `flexure.Cb`, cada case lleva el Cb de F1-1 de su combinación (y paso) en el
  tramo no arriostrado que contiene su estación.
  - Los tramos tienen longitud Lb = min(Ly_2, Lz_1) de las longitudes últimas y se cuentan desde la estación 0.
  - Mmax es el mayor |Mx_3| del tramo; MA, MB y MC salen de interpolar entre estaciones.
  - La memoria muestra el tramo y los cuatro momentos.
  - Un `flexure.Cb` declarado manda; en un voladizo con el extremo libre sin arriostrar, declare `flexure.Cb = 1` (F1).
- **Torsión:** `T` no se usa, porque H3 no está programada. Si alguna fila la trae, una advertencia da cuántas filas son y el
  máximo |T|.
- **Servicio:** la tabla de fuerzas de servicio todavía no se usa.

## Excel de combinaciones

Como en StructureLab_RC. Hoja `Combinaciones`, con los encabezados en la primera fila y una combinación por fila. No
importan las tildes ni las mayúsculas.

| Columna | Contenido |
| --- | --- |
| `Combinacion` | Nombre exacto del Output Case de la tabla. No puede repetirse. |
| `Tipo` | `Última` o `Servicio`. Hoy solo entran las últimas. |
| `Usar` | `Sí` o `No`. Solo entran las filas con `Sí`. |
| `Condicion` | Obligatoria en las últimas: `Última`, `Sobrerresistencia` (combinación con la carga sísmica con sobrerresistencia de AISC 341-22), `Construcción` o `Incendio`. En las de servicio se deja vacía. |
| `T acero (°C)`, `T concreto (°C)`, `T barras (°C)` | Opcionales: temperaturas uniformes de una combinación de `Incendio` (Apéndice 4, 4.2.4d), del análisis térmico del usuario. Cada material presente es obligatorio ([detalle](../appendix-4.md)); otra condición con temperaturas es un error. |

Cada condición se revisa así:

- **Última:** todos los capítulos y AISC 341-22.
- **Sobrerresistencia:** igual que una última, en su propia sección de la memoria («Condiciones últimas con sobrerresistencia»).
  Las revisiones que la exigen (D1.4a de AISC 341-22) se incorporan por la hoja de ruta.
- **Construcción:** acero solo, flexión y cortante (I3.1b). Si la fila trae P, no se usa y se advierte.
- **Incendio:** Apéndice 4, 4.2.4d, con las temperaturas de la fila. `composite.fire` de un muro se revisa solo en estas.

**Temperaturas por capas.** Los perfiles de temperatura del concreto (muros y vigas de acoplamiento) y de alma y alas (muros
en C) van en la hoja opcional `Temperaturas por capas`: `Combinacion`, `Perfil` (`concreto`, `alma` o `alas`), `Espesor (mm)` y
`T (°C)`, una capa por fila, desde la placa hacia la mitad del espesor y en ese orden. Una capa de una combinación que no es de
`Incendio` con `Usar = Sí` es un error.

- **Combinaciones de otros miembros:** como el Excel sirve a todo el proyecto, una combinación Última con `Usar = Sí` sin filas
  de los Unique Name declarados se omite, y una advertencia dice cuántas son. Es un error si unos elementos declarados la
  tienen y otros no, o si ninguna combinación elegida tiene filas de ellos.
- **Error:** una combinación Última con `Condicion` vacía o desconocida.
- **Advertencia:** las combinaciones de la tabla que no entran se nombran y quedan fuera.

## Verificación, diseño y memoria

- **Verificación:** cada case (estación, combinación y elemento) se revisa con todos los capítulos de su condición.
- **Diseño:** cada opción tiene que cumplir todas las estaciones de todas las combinaciones de todos los elementos. La
  búsqueda descarta un candidato en el primer case que no cumple, empezando por los de mayor demanda.
- **Memoria:** es la unión de las memorias de cada Unique Name declarado, una tras otra en el mismo archivo y en el orden
  de la tabla. Cada una es idéntica a la de un solo elemento, calculada con sus estaciones y combinaciones; solo agrega la
  línea «Solicitaciones», que dice qué elemento es. En diseño, la memoria de cada opción es la unión de las de todos los
  elementos con ese perfil.
- **Resultado JSON:** trae todos los cases y el bloque `etabs`, con los elementos, el número de cases y las advertencias
  de la importación.
