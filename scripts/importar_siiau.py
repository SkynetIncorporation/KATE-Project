"""Convierte la "Consulta de Oferta Académica" del SIIAU (HTML) en web/app/catalogo.json.

Uso (desde la raíz del repo):
    python scripts/importar_siiau.py pagina1.html [pagina2.html ...] [-o web/app/catalogo.json]

El SIIAU entrega 500 filas por página ("500 Próximos"): pasa todas las páginas
guardadas y se combinan sin duplicar NRC. Sirven tanto el HTML original del SIIAU
como el que guarda el navegador con "Guardar como" (etiquetas en minúsculas, <tbody>,
codificación windows-1252).

catalogo.json guarda uno o varios ciclos. Al importar, los NRC de cada ciclo
presente en las páginas reemplazan a los que ya había de ese ciclo; los demás
ciclos se conservan tal cual. Los consumidores (kate_mcp.py y la web) usan un solo
ciclo: el más reciente que ya publicó horarios.

Llaves de cada clase (CAMPOS): ciclo, nrc, clave, materia, seccion, creditos, cupo,
disponibles, dias, hora, edificio, aula, profesor, profesores.

Un NRC puede tener varias sesiones (días/horas/aulas distintos), pero las llaves
planas solo admiten una franja, así que se resumen así:
  - dias:    unión de los días de todas las sesiones.
  - hora:    envolvente (primera entrada - última salida) de todas las sesiones;
             es conservadora: nunca oculta un traslape real.
  - edificio / aula: los de la primera sesión.
Los NRC sin horario publicado (p. ej. cursos virtuales, o un ciclo cuyos horarios
aún no salen) quedan con dias=[] y hora/edificio/aula=None.
"""
import argparse
import html
import json
import re
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CATALOGO = RAIZ / "web" / "app" / "catalogo.json"

DIAS = ["L", "M", "I", "J", "V", "S"]  # posiciones de la columna "Días" del SIIAU

# Solo los campos que la interfaz y kate_mcp necesitan (el JSON queda liviano).
CAMPOS = ["ciclo", "nrc", "clave", "materia", "seccion", "creditos", "cupo",
          "disponibles", "dias", "hora", "edificio", "aula", "profesor", "profesores"]


def _leer(ruta: str) -> str:
    """Lee el HTML con la codificación que declara (el SIIAU usa windows-1252)."""
    datos = Path(ruta).read_bytes()
    m = re.search(rb"charset=([\w-]+)", datos[:4096], flags=re.I)
    codificacion = m.group(1).decode("ascii") if m else "utf-8"
    try:
        return datos.decode(codificacion)
    except (UnicodeDecodeError, LookupError):
        return datos.decode("cp1252", errors="replace")


def _texto(fragmento: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", fragmento)).strip()


def _celdas(fragmento: str) -> list[str]:
    return [_texto(c) for c in re.findall(r"<TD[^>]*>(.*?)</TD>", fragmento, flags=re.S | re.I)]


def _fecha(dd_mm_aa: str) -> str:
    d, m, a = dd_mm_aa.strip().split("/")
    return date(2000 + int(a), int(m), int(d)).isoformat()


def _hora(hhmm_hhmm: str) -> str:
    ini, fin = hhmm_hhmm.split("-")
    return f"{ini[:2]}:{ini[2:]}-{fin[:2]}:{fin[2:]}"


def _ciclo(codigo: str) -> str:
    """202620 -> 2026B (10 = A, 20 = B)."""
    return f"{codigo[:4]}{'A' if codigo[4:] == '10' else 'B'}"


def _a_min(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def _a_hhmm(minutos: int) -> str:
    return f"{minutos // 60:02d}:{minutos % 60:02d}"


def parsear(ruta: str) -> list[dict]:
    s = _leer(ruta)
    ciclo = _ciclo(re.search(r"ciclo (\d{6})", s).group(1))
    clases = []
    for bloque in re.split(r'<TR style="background-color:#[0-9A-Fa-f]+;">', s, flags=re.I)[1:]:
        nrc, clave, materia, seccion, cr, cup, dis = _celdas(
            re.split(r"<TABLE", bloque, maxsplit=1, flags=re.I)[0])[:7]
        tablas = re.findall(r"<TABLE.*?</TABLE>", bloque, flags=re.S | re.I)

        sesiones = []
        for tr in re.findall(r"<TR>(.*?)</TR>", tablas[0] if tablas else "", flags=re.S | re.I):
            c = _celdas(tr)
            if len(c) < 6:
                continue
            _, hora, dias, edif, aula, periodo = c[:6]
            ini, fin = (p.strip() for p in periodo.split("-"))
            sesiones.append({
                "dias": [DIAS[i] for i, x in enumerate(dias.split()) if x != "."],
                "hora": _hora(hora),
                "edificio": edif,
                "aula": aula,
                "periodo": {"inicio": _fecha(ini), "fin": _fecha(fin)},
            })

        profesores = []
        for tr in re.findall(r"<TR[^>]*>(.*?)</TR>", tablas[1] if len(tablas) > 1 else "",
                             flags=re.S | re.I):
            c = _celdas(tr)
            if len(c) >= 2 and c[1] not in profesores:
                profesores.append(c[1])

        clase = {
            "ciclo": ciclo, "nrc": nrc, "clave": clave, "materia": materia,
            "seccion": seccion, "creditos": int(cr), "cupo": int(cup),
            "disponibles": int(dis),  # puede ser negativo (sobrecupo en el SIIAU)
        }
        if sesiones:
            inicios, fines = zip(*(s_["hora"].split("-") for s_ in sesiones))
            primera = sesiones[0]
            clase.update(
                dias=[d for d in DIAS if any(d in s_["dias"] for s_ in sesiones)],
                hora=f"{_a_hhmm(min(map(_a_min, inicios)))}-{_a_hhmm(max(map(_a_min, fines)))}",
                edificio=primera["edificio"], aula=primera["aula"], periodo=primera["periodo"],
            )
        else:
            clase.update(dias=[], hora=None, edificio=None, aula=None, periodo=None)
        clase.update(
            profesor=" / ".join(profesores),
            profesores=profesores,
            multihorario=len({s_["hora"] for s_ in sesiones}) > 1,
            sesiones=sesiones,
        )
        clases.append(clase)
    return clases


def combinar(existentes: list[dict], nuevas: list[dict]) -> list[dict]:
    """Los ciclos presentes en `nuevas` reemplazan a los de `existentes`; el resto se conserva."""
    ciclos_nuevos = {c["ciclo"] for c in nuevas}
    conservadas = [c for c in existentes if c["ciclo"] not in ciclos_nuevos]
    # sorted es estable: dentro de cada ciclo se respeta el orden de las páginas.
    return sorted(conservadas + nuevas, key=lambda c: c["ciclo"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("html", nargs="+", help="páginas HTML del SIIAU")
    ap.add_argument("-o", "--salida", default=str(CATALOGO), help="catálogo a actualizar")
    args = ap.parse_args(argv)

    por_nrc: dict[tuple[str, str], dict] = {}
    for ruta in args.html:
        for c in parsear(ruta):
            por_nrc.setdefault((c["ciclo"], c["nrc"]), c)
    nuevas = [{k: c.get(k) for k in CAMPOS} for c in por_nrc.values()]

    destino = Path(args.salida)
    existentes = json.loads(destino.read_text(encoding="utf-8")) if destino.exists() else []
    catalogo = combinar(existentes, nuevas)
    destino.write_text(json.dumps(catalogo, ensure_ascii=False, separators=(",", ":")),
                       encoding="utf-8")

    for ciclo in sorted({c["ciclo"] for c in nuevas}):
        del_ciclo = [c for c in nuevas if c["ciclo"] == ciclo]
        con_horario = sum(1 for c in del_ciclo if c["hora"] and c["dias"])
        print(f"ciclo {ciclo}: {len(del_ciclo)} NRC ({con_horario} con horario)")
        if not con_horario:
            print(f"  aviso: el SIIAU aún no publica horarios de {ciclo}; no se usará mientras "
                  "exista un ciclo con horarios")
    print(f"{len(catalogo)} NRC en total -> {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
