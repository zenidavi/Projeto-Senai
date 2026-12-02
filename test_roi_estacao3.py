import unittest
import tempfile
from pathlib import Path
from roi_estacao3 import validar, salvar, carregar, limites, situar
from serial_camera import classificar_presenca

class TestROI(unittest.TestCase):
    def test_caixas(self):
        a=(100,100,300,300)
        self.assertEqual(situar((120,120,190,190),a),"DENTRO")
        self.assertEqual(situar((0,0,80,80),a),"FORA")
        self.assertEqual(situar((60,120,140,200),a),"BORDA")
        self.assertEqual(situar((95,120,195,200),a),"DENTRO")
    def test_ambiguidade(self):
        self.assertIsNone(classificar_presenca([{"classe":"__roi_ambigua__","confianca":1}],True,{"tampa_ok":"OK"}))
        self.assertIsNone(classificar_presenca([{"classe":"vazio","confianca":.9},{"classe":"__roi_ambigua__","confianca":1}],True,{"tampa_ok":"OK"}))
    def test_persistencia(self):
        d=dict(x=.2,y=.3,w=.4,h=.5,aspecto=4/3,camera=1)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"roi.json"
            self.assertIsNone(carregar(p));salvar(d,p);self.assertEqual(carregar(p),d)
            self.assertAlmostEqual(limites(d,640,480,1)[0],128)
            with self.assertRaises(RuntimeError):limites(d,640,480,0)
            with self.assertRaises(RuntimeError):limites(d,1920,1080,1)
    def test_invalidos(self):
        d=dict(x=.2,y=.3,w=.4,h=.5,aspecto=4/3,camera=1)
        for k,v in [("x",.9),("w",.01),("h",float("nan")),("camera",True)]:
            with self.assertRaises(ValueError):validar({**d,k:v})

if __name__=="__main__":unittest.main()
