"""Genera malla_stub.py (clave -> semestre) desde la malla de Ingeniería en Computación
de web/app/datos.js (la misma que pinta la vista "Malla" de la página).

Uso:
    python scripts/exportar_malla.py
Semestre 10 = bloque de optativas (la página lo etiqueta como "Optativas").
"""
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
datos = (RAIZ / "web" / "app" / "datos.js").read_text(encoding="utf-8")

bloque = re.search(r'\{id:"inco".*?\]\},', datos, flags=re.S)
if not bloque:
    raise SystemExit('No se encontró la carrera {id:"inco"} en datos.js')
filas = re.findall(r'\[(\d+),"([^"]+)","([^"]+)",(\d+)', bloque.group(0))

lineas = [
    '"""Malla curricular (clave -> semestre). GENERADO por scripts/exportar_malla.py desde',
    'web/app/datos.js; no editar a mano. Semestre 10 = optativas."""',
    "",
    "SEMESTRE_POR_CLAVE: dict[str, int] = {",
]
vistas = set()
for sem, clave, nombre, _cred in filas:
    if clave in vistas:
        raise SystemExit(f"Clave repetida en la malla: {clave}")
    vistas.add(clave)
    lineas.append(f'    "{clave}": {sem},  # {nombre}')
lineas.append("}")
(RAIZ / "malla_stub.py").write_text("\n".join(lineas) + "\n", encoding="utf-8")
print(f"malla_stub.py: {len(filas)} materias")
