import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import kate_mcp as k

# Subconjunto chico (n=14) para que la fuerza bruta (2^n) sea rápida. Se toman a lo más
# 2 secciones por materia para que haya varias materias (un prefijo del catálogo puede
# ser casi solo de 3 materias y dejar a la voraz sin solución con min_materias).
_POR_CLAVE: dict[str, int] = {}
NRCS = []
for _c in k.CLASES:
    if k._tiene_horario(_c) and _POR_CLAVE.get(_c["clave"], 0) < 2:
        _POR_CLAVE[_c["clave"]] = _POR_CLAVE.get(_c["clave"], 0) + 1
        NRCS.append(_c["nrc"])
NRCS = NRCS[:14]
ESTRATEGIAS = ("fuerza_bruta", "voraz", "backtracking", "backtracking_sin_cota")


def _r(estrategia, restricciones):
    return k.resolver(estrategia, NRCS, restricciones)


class RestriccionesMaterias(unittest.TestCase):
    def test_max_materias_dura_se_respeta(self):
        for est in ESTRATEGIAS:
            r = _r(est, [{"tipo": "max_materias", "dureza": "dura", "materias": 2}])
            self.assertLessEqual(r["num_materias"], 2, est)

    def test_min_materias_dura_se_respeta(self):
        for est in ESTRATEGIAS:
            r = _r(est, [{"tipo": "min_materias", "dureza": "dura", "materias": 3}])
            self.assertFalse(r.get("sin_solucion"), est)
            self.assertGreaterEqual(r["num_materias"], 3, est)

    def test_min_mayor_que_max_se_rechaza(self):
        with self.assertRaises(ValueError):
            k.validar_restricciones([
                {"tipo": "min_materias", "dureza": "dura", "materias": 5},
                {"tipo": "max_materias", "dureza": "dura", "materias": 3},
            ])

    def test_cantidades_invalidas_se_rechazan(self):
        for tipo in ("min_materias", "max_materias"):
            for malo in (0, -1, 2.5, "abc"):
                with self.assertRaises(ValueError):
                    k.validar_restricciones([{"tipo": tipo, "dureza": "dura", "materias": malo}])
        with self.assertRaises(ValueError):
            k.validar_restricciones([{"tipo": "preferir_num_materias", "cantidad": 0}])

    def test_preferencia_es_blanda_y_el_ideal_por_defecto_es_6(self):
        (n,) = k.validar_restricciones([{"tipo": "preferir_num_materias"}])
        self.assertEqual((n["dureza"], n["cantidad"]), ("blanda", 6))
        with self.assertRaises(ValueError):
            k.validar_restricciones([{"tipo": "preferir_num_materias", "dureza": "dura"}])

    def test_preferencia_alcanza_la_cantidad_y_estrategias_optimas_coinciden(self):
        regla = [{"tipo": "preferir_num_materias", "dureza": "blanda", "cantidad": 3,
                  "importancia": "casi_obligatoria"}]
        res = {est: _r(est, regla) for est in ("fuerza_bruta", "backtracking", "backtracking_sin_cota")}
        self.assertEqual(res["fuerza_bruta"]["num_materias"], 3)
        self.assertEqual(res["fuerza_bruta"]["violaciones"], [])
        for est, r in res.items():
            self.assertAlmostEqual(r["valor_total"], res["fuerza_bruta"]["valor_total"], places=2, msg=est)

    def test_preferencia_incumplida_por_tope_duro_reporta_violacion(self):
        r = _r("backtracking", [
            {"tipo": "max_materias", "dureza": "dura", "materias": 2},
            {"tipo": "preferir_num_materias", "dureza": "blanda", "cantidad": 6},
        ])
        self.assertEqual(r["num_materias"], 2)
        v = r["violaciones"][0]
        self.assertEqual(v["materias_en_horario"], 2)
        self.assertGreater(v["costo"], 0)

    def test_preferencia_no_descarta_candidatas(self):
        r = _r("voraz", [{"tipo": "preferir_num_materias"}])
        self.assertEqual(r["candidatas_iniciales"], r["candidatas_tras_filtros"])


if __name__ == "__main__":
    unittest.main()
