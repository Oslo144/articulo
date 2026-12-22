import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import verificar_datos as D
V = D.V

class Datos(unittest.TestCase):
    def test_rezagos_no_cruzan_huecos(self):
        d = V.cargar(); self.assertEqual(D.rezagos_invalidos(d, V.construir(d)), 0)

    def test_validacion_cronologica_solo_usa_pasado(self):
        for h in V.HORIZ:
            for anio, tr, te in V.particiones(V.tabla(V.construir(V.cargar()), h), "walk"):
                self.assertLess(tr.anio.max(), anio)

if __name__ == "__main__":
    unittest.main()
