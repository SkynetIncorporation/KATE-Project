import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import kate_mcp as k
from clases_stub import CLASES_STUB

SUBCONJUNTO = [c["nrc"] for c in CLASES_STUB if k._tiene_horario(c)][:12]


def _clase(hora, dias=("L",)):
    return {"hora": hora, "dias": list(dias)}


class HuecosPorDia(unittest.TestCase):
    def test_hueco_mayor_a_la_tolerancia_cuenta(self):
        elegidas = [_clase("07:00-08:55"), _clase("11:00-12:55")]
        self.assertEqual(k._huecos_por_dia(elegidas, 30), {"L": 125})

    def test_clases_casi_consecutivas_no_son_hueco(self):
        elegidas = [_clase("07:00-08:55"), _clase("09:00-10:55")]
        self.assertEqual(k._huecos_por_dia(elegidas, 30), {})

    def test_huecos_se_calculan_por_dia(self):
        elegidas = [_clase("07:00-08:55", ("L",)), _clase("11:00-12:55", ("M",))]
        self.assertEqual(k._huecos_por_dia(elegidas, 30), {})


class HuecosPorDefecto(unittest.TestCase):
    def test_se_aplica_por_defecto(self):
        r = k.resolver("voraz", SUBCONJUNTO)
        self.assertTrue(r["huecos_por_defecto"])
        self.assertTrue(any("minimizar huecos" in t for t in r["restricciones_aplicadas"]))

    def test_se_puede_desactivar(self):
        r = k.resolver("voraz", SUBCONJUNTO, penalizar_huecos=False)
        self.assertFalse(r["huecos_por_defecto"])
        self.assertFalse(any("minimizar huecos" in t for t in r["restricciones_aplicadas"]))

    def test_restriccion_explicita_reemplaza_la_de_defecto(self):
        r = k.resolver("voraz", SUBCONJUNTO, [
            {"tipo": "minimizar_huecos", "dureza": "blanda", "importancia": "fuerte"}
        ])
        self.assertFalse(r["huecos_por_defecto"])
        self.assertEqual(sum("minimizar huecos" in t for t in r["restricciones_aplicadas"]), 1)

    def test_tolerancia_negativa_se_rechaza(self):
        with self.assertRaises(ValueError):
            k.validar_restricciones([{"tipo": "minimizar_huecos", "dureza": "blanda", "tolerancia_min": -5}])

    def test_no_admite_dureza_dura(self):
        with self.assertRaises(ValueError):
            k.validar_restricciones([{"tipo": "minimizar_huecos", "dureza": "dura"}])


class HuecosYAlgoritmos(unittest.TestCase):
    def test_exactos_coinciden_con_huecos(self):
        valores = {
            e: k.resolver(e, SUBCONJUNTO)["valor_total"]
            for e in ("fuerza_bruta", "backtracking", "backtracking_sin_cota")
        }
        self.assertEqual(len(set(valores.values())), 1, valores)

    def test_voraz_no_supera_al_optimo(self):
        vz = k.resolver("voraz", SUBCONJUNTO)["valor_total"]
        fb = k.resolver("fuerza_bruta", SUBCONJUNTO)["valor_total"]
        self.assertLessEqual(vz, fb + 1e-9)

    def test_castigar_huecos_nunca_aumenta_los_huecos_del_optimo(self):
        con = k.resolver("backtracking", SUBCONJUNTO)
        sin = k.resolver("backtracking", SUBCONJUNTO, penalizar_huecos=False)
        self.assertLessEqual(con["horas_hueco"], sin["horas_hueco"] + 1e-9)

    def test_violaciones_reportan_el_dia_del_hueco(self):
        r = k.resolver("backtracking", SUBCONJUNTO)
        for v in r["violaciones"]:
            if "horas_hueco" in v:
                self.assertIn(v["dia"], k.DIAS_VALIDOS)
                self.assertGreater(v["costo"], 0)


if __name__ == "__main__":
    unittest.main()
