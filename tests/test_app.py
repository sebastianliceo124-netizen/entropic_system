"""python -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from es_app import universo as u
from es_app.pdf import crear_pdf


class Pruebas(unittest.TestCase):
    def test_datos(self):
        self.assertEqual([len(x) for x in (u.FACCIONES, u.RAZAS, u.TIPOS, u.AURAS)], [6, 6, 3, 6])
        self.assertEqual(len(u.FAMILIAS), 20)

    def test_aleatorio_y_validacion(self):
        for _ in range(200):
            pj = u.nuevo()
            pj["name"] = "Zahir"
            for k in ("faccion", "race", "tipoInvocacion", "familia", "aura"):
                u.aleatorio(pj, k)
            self.assertEqual(u.faltantes(pj), [])
            self.assertEqual(u.limpiar(pj), pj)

    def test_datos_hostiles(self):
        pj = u.limpiar({"name": "x" * 500, "race": "../x", "aura1": "ladron", "aura2": "ladron",
                        "photo": "javascript:alert(1)", "familia": 5})
        self.assertEqual((len(pj["name"]), pj["race"], pj["aura2"], pj["photo"], pj["familia"]),
                         (40, None, None, None, None))

    def test_pdf_con_texto_largo(self):
        pj = u.nuevo()
        pj.update(name="<b>Ñandú 🐉", apariencia="palabra " * 370, trasfondo="historia " * 550, habilidad="línea\n" * 400,
                  aura1="ladron", familia="dathil")
        self.assertTrue(crear_pdf(pj).startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main()
