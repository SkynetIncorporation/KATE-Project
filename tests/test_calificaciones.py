import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import kate_mcp as k
from clases_stub import CLASES_STUB

PREF = {"tipo": "preferir_profesores_calificados", "dureza": "blanda", "importancia": "fuerte"}


def _con_cal():
    return [c for c in CLASES_STUB if k.calificacion_clase(c) is not None]


def _par_misma_materia():
    """Dos secciones de una misma materia con profesores de calificación muy distinta."""
    por_clave: dict[str, list[dict]] = {}
    for c in _con_cal():
        por_clave.setdefault(c["clave"], []).append(c)
    for secciones in por_clave.values():
        secciones.sort(key=k.calificacion_clase)
        malo, bueno = secciones[0], secciones[-1]
        if k.calificacion_clase(bueno) - k.calificacion_clase(malo) >= 2:
            return malo, bueno
    raise unittest.SkipTest("el catálogo no tiene un par de profesores tan distintos")


class Calificaciones(unittest.TestCase):
    def test_ya_no_existe_el_stub_de_estrellas(self):
        self.assertFalse(hasattr(k, "ESTRELLAS_STUB"))
        self.assertFalse(hasattr(k, "ESTRELLAS_DEFAULT"))

    def test_se_cargan_desde_resenas_json(self):
        self.assertTrue(k.RESENAS_PATH.exists())
        self.assertGreater(len(k.CALIFICACIONES), 100)
        self.assertTrue(all(0 <= v <= k.CALIFICACION_MAX for v in k.CALIFICACIONES.values()))

    def test_pocas_resenas_se_acercan_a_la_media(self):
        # ALVAREZ PADILLA tiene 10.0 con solo 2 reseñas: no debe quedarse en 10.
        cal = k.CALIFICACIONES[k._norm("ALVAREZ PADILLA, JUAN RODOLFO")]
        self.assertLess(cal, 10.0)
        self.assertGreater(cal, k.CALIFICACION_MEDIA)

    def test_archivo_inexistente_deja_todo_neutro(self):
        cals, media = k._cargar_calificaciones(k.RESENAS_PATH.with_name("no_existe.json"))
        self.assertEqual(cals, {})
        self.assertEqual(media, k.CALIFICACION_MEDIA_RESPALDO)

    def test_solo_se_permite_blanda(self):
        with self.assertRaises(ValueError):
            k.validar_restricciones([{**PREF, "dureza": "dura"}])

    def test_bono_segun_calificacion(self):
        regla = k.validar_restricciones([PREF])[0]
        malo, bueno = _par_misma_materia()
        self.assertGreater(k._bono_blanda(bueno, regla), 0)
        self.assertLess(k._bono_blanda(malo, regla), 0)
        sin_cal = next(c for c in CLASES_STUB if k.calificacion_clase(c) is None)
        self.assertEqual(k._bono_blanda(sin_cal, regla), 0.0)

    def test_prefiere_la_seccion_del_mejor_profesor(self):
        malo, bueno = _par_misma_materia()
        r = k.resolver("voraz", [malo["nrc"], bueno["nrc"]], [PREF])
        self.assertEqual(r["nrcs"], [bueno["nrc"]])
        self.assertEqual(r["violaciones"], [])

    def test_reporta_violacion_si_el_profesor_esta_bajo_la_media(self):
        malo, _ = _par_misma_materia()
        r = k.resolver("voraz", [malo["nrc"]], [PREF, {"tipo": "incluir_materia", "dureza": "dura", "materia": malo["clave"]}])
        v = [x for x in r["violaciones"] if x.get("calificacion") is not None]
        self.assertEqual(len(v), 1)
        self.assertEqual(v[0]["nrc"], malo["nrc"])
        self.assertLess(v[0]["calificacion"], k.CALIFICACION_MEDIA)


if __name__ == "__main__":
    unittest.main()
