# ripley-py

Conjunto de herramientas pedagógicas de análisis estático, complejidad, seguridad y traducción de trazas para programas en Python, construido sobre [`yutani`](https://github.com/INGCOM-UNRN/yutani).

## Comandos incluidos

- `ripley-py`: orquestador integral sobre archivos o proyectos `.py`.
- `daedalus-py`: verificación sintáctica (`ast.parse` / `py_compile`) en español rioplatense.
- `spunkmeyer-py`: complejidad ciclomática por función y detección de globales mutables.
- `kaneda-py`: detección de llamadas peligrosas (`eval`, `exec`, `os.system`, `pickle.loads`, `subprocess(..., shell=True)`).
- `hal-py`: traducción pedagógica de tracebacks de Python.

<!-- p1:referencia:inicio — generado por p1-tools/scripts/readme_generado.py: no editar a mano -->

## Referencia rápida

### Requisitos

- Python ≥ 3.11 y [uv](https://docs.astral.sh/uv/getting-started/installation/).

### Comandos de `ripley-py`

| Comando | Descripción |
|:--|:--|
| `ripley-py doctor` | Verifica que el entorno tenga lo necesario para usar la herramienta. |
| `ripley-py check` | Analiza el objetivo y reporta hallazgos en el esquema común. |

Ayuda de cada comando: `ripley-py <comando> -h`.

### Salida JSON de `ripley-py`

Con `--json`, estos comandos emiten el resultado como JSON por la salida estándar, para usarlo desde scripts, ripley o dredd: `ripley-py doctor`, `ripley-py check`. El de `doctor --json` lleva `schema_version` y `ok`.

### Códigos de salida

| Código | Significado |
|:--|:--|
| `0` | Terminó bien (en `doctor`: está todo lo requerido). |
| `1` | El comando encontró problemas (hallazgos, pruebas que fallan, un umbral que no se alcanza) o un dato no se pudo usar (un archivo ilegible, un formato inválido). |
| `2` | Error de uso: comando, opción o argumento inválido. |

<!-- p1:referencia:fin -->
