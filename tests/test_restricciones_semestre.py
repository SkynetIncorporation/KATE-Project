import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import kate_mcp as k
from clases_stub import CLASES_STUB

POR_NRC = {c["nrc"]: c for c in CLASES_STUB}


def _semestres(resultado):
    return {k._semestre(POR_NRC[n]) for n in resultado["nrcs"]}


class RestriccionesSemestre(unittest.TestCase):
    def test_incluir_dura_deja_solo_esos_semestres(self):
        r = k.resolver("voraz", None, [{"tipo": "incluir_semestre", "dureza": "dura", "semestres": [3, 4]}])
        self.assertTrue(r["nrcs"])
        self.assertLessEqual(_semestres(r), {3, 4})

    def test_excluir_dura_quita_el_semestre(self):
        r = k.resolver("voraz", None, [{"tipo": "excluir_semestre", "dureza": "dura", "semestres": [5]}])
        self.assertNotIn(5, _semestres(r))

    def test_preferir_blanda_no_descarta_y_favorece(self):
        base = k.resolver("voraz", None, [])
        pref = k.resolver("voraz", None, [
            {"tipo": "preferir_semestre", "dureza": "blanda", "semestres": [5], "importancia": "casi_obligatoria"}
        ])
        self.assertEqual(pref["candidatas_iniciales"], pref["candidatas_tras_filtros"])
        cuenta = lambda r: sum(k._semestre(POR_NRC[n]) == 5 for n in r["nrcs"])
        self.assertGreaterEqual(cuenta(pref), cuenta(base))

    def test_preferir_reporta_violaciones_de_otros_semestres(self):
        r = k.resolver("voraz", None, [
            {"tipo": "preferir_semestre", "dureza": "blanda", "semestres": [1], "importancia": "ligera"}
        ])
        propias = [v for v in r["violaciones"] if "semestres 1" in v["restriccion"]]
        self.assertTrue(propias)
        for v in propias:
            self.assertNotEqual(v["semestre"], 1)

    def test_sin_semestre_se_exige_preguntar(self):
        for tipo, dureza in (("incluir_semestre", "dura"), ("excluir_semestre", "dura"),
                             ("preferir_semestre", "blanda")):
            for malo in ({}, {"semestres": []}, {"semestres": None}):
                with self.assertRaises(ValueError) as ctx:
                    k.validar_restricciones([{"tipo": tipo, "dureza": dureza, **malo}])
                self.assertIn("pregunta al usuario", str(ctx.exception))

    def test_semestre_invalido(self):
        for malo in ([0], [11], ["abc"], [2.5]):
            with self.assertRaises(ValueError):
                k.validar_restricciones([{"tipo": "incluir_semestre", "dureza": "dura", "semestres": malo}])

    def test_dureza_no_permitida(self):
        with self.assertRaises(ValueError):
            k.validar_restricciones([{"tipo": "incluir_semestre", "dureza": "blanda", "semestres": [3]}])
        with self.assertRaises(ValueError):
            k.validar_restricciones([{"tipo": "preferir_semestre", "dureza": "dura", "semestres": [3]}])

    def test_contradicciones(self):
        with self.assertRaises(ValueError):
            k.validar_restricciones([
                {"tipo": "incluir_semestre", "dureza": "dura", "semestres": [3]},
                {"tipo": "excluir_semestre", "dureza": "dura", "semestres": [3, 4]},
            ])
        with self.assertRaises(ValueError):
            k.validar_restricciones([
                {"tipo": "incluir_semestre", "dureza": "dura", "semestres": [3]},
                {"tipo": "incluir_semestre", "dureza": "dura", "semestres": [4]},
            ])

    def test_acepta_alias_semestre_entero(self):
        n = k.validar_restricciones([{"tipo": "excluir_semestre", "dureza": "dura", "semestre": 2}])
        self.assertEqual(n[0]["semestres"], [2])

    def test_reporta_claves_fuera_de_la_malla(self):
        r = k.resolver("voraz", None, [{"tipo": "excluir_semestre", "dureza": "dura", "semestres": [1]}])
        self.assertIn("V2455", r["claves_sin_semestre_en_malla"])


if __name__ == "__main__":
    unittest.main()
