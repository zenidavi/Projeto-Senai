import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from Estacoes_2_3_Integradas.ler_tensao import interpretar, preparar_banco, registrar
from supervisorio.tensao import consultar_tensao


class TensaoGrupo2Tests(unittest.TestCase):
    def test_formato_serial_do_grupo_e_formatos_integrados(self):
        self.assertEqual(interpretar("Tensao: 2.70 V -> APROVADO"), (2.70, "APROVADO", "GRUPO2"))
        self.assertEqual(interpretar("TENSAO;2.69;REPROVADO;GRUPO2"), (2.69, "REPROVADO", "GRUPO2"))
        self.assertEqual(interpretar("TENSAO;2.20;APROVADO"), (2.20, "APROVADO", "LEGADO"))
        for linha in ["TENSAO;2.70;APROVADO", "TENSAO;25.01;APROVADO;GRUPO2",
                      "TENSAO;nan;APROVADO;GRUPO2", "TENSAO;3.00;APROVADO;DESCONHECIDO",
                      "ACK;abcd;OK"]:
            with self.subTest(linha=linha):
                self.assertIsNone(interpretar(linha))

    def test_historico_antes_e_depois_da_migracao(self):
        with tempfile.TemporaryDirectory() as pasta:
            banco = Path(pasta) / "tensao.db"
            with closing(sqlite3.connect(banco)) as con, con:
                con.execute("""CREATE TABLE medicoes_tensao (
                    id INTEGER PRIMARY KEY, horario_local TEXT, tensao_v REAL,
                    resultado TEXT, porta TEXT)""")
                con.execute("INSERT INTO medicoes_tensao VALUES (1, '2026-01-01T10:00:00-03:00', 2.20, 'APROVADO', 'COM1')")
            antiga = consultar_tensao(banco)["ultima"]
            self.assertEqual(antiga["perfil"], "LEGADO")
            self.assertTrue(antiga["saturada"])
            self.assertEqual(antiga["limite_v"], 1.10)

            preparar_banco(banco)
            preparar_banco(banco)
            registrar(banco, "TESTE", *interpretar("TENSAO;2.70;APROVADO;GRUPO2"))
            resposta = consultar_tensao(banco)
            ultima, historica = resposta["leituras"]
            self.assertEqual(historica, antiga)
            self.assertEqual(resposta["limite_v"], 2.70)
            self.assertEqual(ultima["perfil"], "GRUPO2")
            self.assertEqual(ultima["avaliacao"], "APROVADO")
            self.assertFalse(ultima["saturada"])

            registrar(banco, "TESTE", *interpretar("TENSAO;25.00;APROVADO;GRUPO2"))
            self.assertTrue(consultar_tensao(banco)["ultima"]["saturada"])
            self.assertEqual(consultar_tensao(banco, simulacao=True)["leituras"], [])


if __name__ == "__main__":
    unittest.main()
