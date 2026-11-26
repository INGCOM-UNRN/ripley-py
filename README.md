# ripley-py

Conjunto de herramientas pedagógicas de análisis estático, complejidad, seguridad y traducción de trazas para programas en Python, construido sobre [`yutani`](https://github.com/INGCOM-UNRN/yutani).

## Comandos incluidos

- `ripley-py`: orquestador integral sobre archivos o proyectos `.py`.
- `daedalus-py`: verificación sintáctica (`ast.parse` / `py_compile`) en español rioplatense.
- `spunkmeyer-py`: complejidad ciclomática por función y detección de globales mutables.
- `kaneda-py`: detección de llamadas peligrosas (`eval`, `exec`, `os.system`, `pickle.loads`, `subprocess(..., shell=True)`).
- `hal-py`: traducción pedagógica de tracebacks de Python.
