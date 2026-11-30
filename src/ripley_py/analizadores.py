"""Analizadores pedagógicos para código fuente y tracebacks en Python."""

from __future__ import annotations

import ast
import json
import py_compile
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

from yutani.hallazgos import hallazgo

_LLAMADAS_PELIGROSAS = {
    "eval": "Evaluar texto arbitrario con eval() permite ejecutar código no confiable.",
    "exec": "Ejecutar cadenas dinámicas con exec() impide analizar el flujo y abre riesgos de seguridad.",
}

_METODOS_PELIGROSOS = {
    ("os", "system"): "os.system() invoca un intérprete de comandos y es vulnerable a inyección.",
    ("pickle", "loads"): "pickle.loads() puede ejecutar código arbitrario al deserializar datos no confiables.",
    ("pickle", "load"): "pickle.load() puede ejecutar código arbitrario al deserializar datos no confiables.",
}

_EXCEPCIONES_PEDAGOGICAS = {
    "ZeroDivisionError": (
        "División por cero en tiempo de ejecución.",
        "Validá que el divisor sea distinto de cero antes de dividir o calcular el resto.",
    ),
    "IndexError": (
        "Índice fuera de rango al acceder a una secuencia (lista, tupla o cadena).",
        "Verificá la longitud con len() o los límites del lazo antes de indexar.",
    ),
    "KeyError": (
        "Clave inexistente al consultar un diccionario.",
        "Usá diccionario.get(clave) o verificá `if clave in diccionario:` antes de leerla.",
    ),
    "TypeError": (
        "Operación o llamada entre tipos incompatibles o con cantidad incorrecta de argumentos.",
        "Revisá los tipos esperados por la función y el operador utilizado.",
    ),
    "AttributeError": (
        "El objeto no tiene el atributo o método indicado (o vale None).",
        "Comprobá que la variable no sea None y que el tipo coincida con el método invocado.",
    ),
    "NameError": (
        "Se usó un nombre o variable que todavía no fue definido en ese ámbito.",
        "Revisá la ortografía del identificador y que esté inicializado antes de leerlo.",
    ),
    "RecursionError": (
        "Se superó la profundidad máxima de recursión.",
        "Verificá que el caso base exista, sea alcanzable y reduzca el problema en cada llamada.",
    ),
    "SyntaxError": (
        "Error de sintaxis detectado al interpretar el archivo Python.",
        "Revisá paréntesis, dos puntos y la indentación cerca de la línea señalada.",
    ),
}

_NODOS_DECISION = (
    ast.If,
    ast.While,
    ast.For,
    ast.AsyncFor,
    ast.ExceptHandler,
    ast.With,
    ast.AsyncWith,
    ast.IfExp,
    ast.comprehension,
)


def _archivos_python(ruta: Path) -> list[Path]:
    if ruta.is_file():
        return [ruta] if ruta.suffix == ".py" else []
    if ruta.is_dir():
        return sorted(
            p
            for p in ruta.rglob("*.py")
            if ".venv" not in p.parts and "__pycache__" not in p.parts
        )
    return []


def _parsear_ast(archivo: Path) -> tuple[ast.Module | None, dict[str, Any] | None]:
    fuente = archivo.read_text(encoding="utf-8", errors="replace")
    try:
        return ast.parse(fuente, filename=str(archivo)), None
    except SyntaxError as exc:
        linea = exc.lineno if exc.lineno and exc.lineno >= 1 else 1
        col = exc.offset if exc.offset and exc.offset >= 1 else None
        return None, hallazgo(
            "daedalus-py",
            "DPY001",
            "sintaxis",
            "error",
            f"Error de sintaxis: {exc.msg}.",
            archivo=str(archivo),
            linea=linea,
            columna=col,
            sugerencia="Revisá los dos puntos, paréntesis e indentación en esa línea.",
        )


def analizar_sintaxis(ruta: Path) -> list[dict[str, Any]]:
    """Valida sintaxis vía ast.parse y compilación bytecode sin dejar __pycache__ en destino."""
    hallazgos: list[dict[str, Any]] = []
    for archivo in _archivos_python(ruta):
        arbol, error_ast = _parsear_ast(archivo)
        if error_ast is not None:
            hallazgos.append(error_ast)
            continue
        assert arbol is not None
        try:
            py_compile.compile(str(archivo), cfile=str(archivo) + ".pyc_tmp", doraise=True)
        except py_compile.PyCompileError as exc:
            hallazgos.append(
                hallazgo(
                    "daedalus-py",
                    "DPY001",
                    "sintaxis",
                    "error",
                    f"No se pudo compilar el archivo: {exc.msg}",
                    archivo=str(archivo),
                    linea=1,
                )
            )
        finally:
            pyc_tmp = Path(str(archivo) + ".pyc_tmp")
            if pyc_tmp.exists():
                pyc_tmp.unlink()
    return hallazgos


def _complejidad_funcion(nodo: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    complejidad = 1
    for sub in ast.walk(nodo):
        if isinstance(sub, _NODOS_DECISION):
            complejidad += 1
        elif isinstance(sub, ast.BoolOp):
            complejidad += max(1, len(sub.values) - 1)
    return complejidad


def analizar_complejidad(ruta: Path, max_complejidad: int = 10) -> list[dict[str, Any]]:
    """Calcula complejidad ciclomática por función y detecta estado global mutable."""
    hallazgos: list[dict[str, Any]] = []
    for archivo in _archivos_python(ruta):
        arbol, error_ast = _parsear_ast(archivo)
        if error_ast is not None or arbol is None:
            continue
        for nodo in arbol.body:
            if isinstance(nodo, ast.Assign):
                for target in nodo.targets:
                    if isinstance(target, ast.Name) and not target.id.isupper() and not target.id.startswith("_"):
                        if isinstance(nodo.value, (ast.List, ast.Dict, ast.Set)):
                            hallazgos.append(
                                hallazgo(
                                    "spunkmeyer-py",
                                    "SPY002",
                                    "declaraciones",
                                    "advertencia",
                                    f"Variable global mutable '{target.id}' en el módulo.",
                                    archivo=str(archivo),
                                    linea=nodo.lineno,
                                    sugerencia="Pasá el estado como parámetro o encapsulalo en una función o clase.",
                                )
                            )
        for fn_nodo in ast.walk(arbol):
            if isinstance(fn_nodo, (ast.FunctionDef, ast.AsyncFunctionDef)):
                comp = _complejidad_funcion(fn_nodo)
                if comp > max_complejidad:
                    hallazgos.append(
                        hallazgo(
                            "spunkmeyer-py",
                            "SPY001",
                            "funciones",
                            "advertencia",
                            f"La función '{fn_nodo.name}' tiene complejidad ciclomática {comp} (máximo {max_complejidad}).",
                            archivo=str(archivo),
                            linea=fn_nodo.lineno,
                            sugerencia="Dividí la función en auxiliares más simples y cohesivas.",
                        )
                    )
    return hallazgos


def _es_subprocess_con_shell_true(call: ast.Call) -> bool:
    if isinstance(call.func, ast.Attribute) and isinstance(call.func.value, ast.Name):
        if call.func.value.id == "subprocess" and call.func.attr in {"run", "Popen", "call", "check_output", "check_call"}:
            return any(
                kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True
                for kw in call.keywords
            )
    return False


def analizar_seguridad(ruta: Path) -> list[dict[str, Any]]:
    """Detecta llamadas inseguras sobre AST Python."""
    hallazgos: list[dict[str, Any]] = []
    for archivo in _archivos_python(ruta):
        arbol, error_ast = _parsear_ast(archivo)
        if error_ast is not None or arbol is None:
            continue
        for nodo in ast.walk(arbol):
            if not isinstance(nodo, ast.Call):
                continue
            msg: str | None = None
            if isinstance(nodo.func, ast.Name) and nodo.func.id in _LLAMADAS_PELIGROSAS:
                msg = _LLAMADAS_PELIGROSAS[nodo.func.id]
            elif (
                isinstance(nodo.func, ast.Attribute)
                and isinstance(nodo.func.value, ast.Name)
                and (nodo.func.value.id, nodo.func.attr) in _METODOS_PELIGROSOS
            ):
                msg = _METODOS_PELIGROSOS[(nodo.func.value.id, nodo.func.attr)]
            elif _es_subprocess_con_shell_true(nodo):
                msg = "subprocess con shell=True expone el comando a inyección de shell."
            if msg:
                hallazgos.append(
                    hallazgo(
                        "kaneda-py",
                        "KPY001",
                        "seguridad",
                        "error",
                        msg,
                        archivo=str(archivo),
                        linea=nodo.lineno,
                        columna=(nodo.col_offset + 1) if nodo.col_offset >= 0 else None,
                        sugerencia="Reemplazá la llamada por alternativas seguras sin evaluación dinámica ni shell=True.",
                    )
                )
    return hallazgos


def traducir_traceback(texto: str) -> list[dict[str, Any]]:
    """Traduce un traceback de Python a hallazgos pedagógicos en español rioplatense."""
    ubicaciones = re.findall(r'File "([^"]+)", line (\d+)', texto)
    archivo: str | None = ubicaciones[-1][0] if ubicaciones else None
    linea: int | None = max(1, int(ubicaciones[-1][1])) if ubicaciones else None

    lineas = [ln.strip() for ln in texto.splitlines() if ln.strip()]
    ultima = lineas[-1] if lineas else ""
    for tipo, (mensaje, sugerencia) in _EXCEPCIONES_PEDAGOGICAS.items():
        if re.match(rf"^{re.escape(tipo)}\b", ultima) or re.search(rf"\b{re.escape(tipo)}\b:", texto):
            return [
                hallazgo(
                    "hal-py",
                    "HPY001",
                    "control",
                    "error",
                    f"{tipo}: {mensaje}",
                    archivo=archivo,
                    linea=linea,
                    sugerencia=sugerencia,
                    explicacion=ultima or None,
                )
            ]
    if ultima:
        return [
            hallazgo(
                "hal-py",
                "HPY001",
                "control",
                "error",
                f"Excepción durante la ejecución: {ultima}",
                archivo=archivo,
                linea=linea,
                sugerencia="Revisá la línea del último marco en la traza y los valores recibidos.",
            )
        ]
    return []


def analizar_ruff(ruta: Path) -> list[dict[str, Any]]:
    """Ejecuta ruff en modo JSON (si está en PATH) y traduce hallazgos a Yutani."""
    ruff_bin = shutil.which("ruff")
    if not ruff_bin:
        return []
    proc = subprocess.run(
        [ruff_bin, "check", "--output-format", "json", str(ruta)],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if not proc.stdout.strip():
        return []
    try:
        items = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return []
    hallazgos: list[dict[str, Any]] = []
    for it in items:
        loc = it.get("location") or {}
        codigo = str(it.get("code") or "RPY001")
        msg = str(it.get("message") or "Observación de estilo o calidad en Python.")
        hallazgos.append(
            hallazgo(
                "gaff-py",
                codigo,
                "estilo",
                "advertencia",
                f"Ruff ({codigo}): {msg}",
                archivo=it.get("filename"),
                linea=max(1, int(loc.get("row") or 1)),
                columna=max(1, int(loc.get("column") or 1)),
                sugerencia="Corregí la observación indicada por ruff siguiendo PEP 8.",
            )
        )
    return hallazgos


def analizar_mypy(ruta: Path) -> list[dict[str, Any]]:
    """Ejecuta mypy (si está en PATH) y traduce errores de tipos a Yutani."""
    mypy_bin = shutil.which("mypy")
    if not mypy_bin:
        return []
    proc = subprocess.run(
        [mypy_bin, "--hide-error-context", "--no-color-output", "--show-column-numbers", str(ruta)],
        capture_output=True,
        text=True,
        timeout=45,
    )
    if proc.returncode == 0:
        return []
    hallazgos: list[dict[str, Any]] = []
    for ln in proc.stdout.splitlines():
        m = re.match(r"^(.+?):(\d+):(?:(\d+):)?\s*error:\s*(.+)$", ln)
        if m:
            hallazgos.append(
                hallazgo(
                    "daedalus-py",
                    "MPY001",
                    "tipos",
                    "error",
                    f"Error de tipos: {m.group(4)}",
                    archivo=m.group(1),
                    linea=max(1, int(m.group(2))),
                    columna=int(m.group(3)) if m.group(3) else None,
                    sugerencia="Revisá las anotaciones de tipos y los valores retornados.",
                )
            )
    return hallazgos


def ejecutar_suite(ruta: Path) -> list[dict[str, Any]]:
    """Orquesta la verificación completa de ripley-py sobre archivo o carpeta."""
    hallazgos = analizar_sintaxis(ruta)
    hallazgos.extend(analizar_complejidad(ruta))
    hallazgos.extend(analizar_seguridad(ruta))
    hallazgos.extend(analizar_ruff(ruta))
    hallazgos.extend(analizar_mypy(ruta))
    return hallazgos
