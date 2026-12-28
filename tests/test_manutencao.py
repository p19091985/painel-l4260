import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import manutencao as man


class ManutencaoTest(unittest.TestCase):
    def test_rede(self):
        for uri, esperado in [
            ("socket://impressora.local:9100", "http://impressora.local/"),
            ("ipp://192.0.2.20:631/ipp/print", "http://192.0.2.20/"),
            ("ipps://[2001:db8::a]:631/", "https://[2001:db8::a]/")
        ]:
            self.assertEqual(man.web_config("device for FILA: " + uri), esperado)

    def test_endereco_invalido(self):
        for uri in ("usb://epson/", "socket://user@impressora.local",
                    "implicitclass://printer", "file:///tmp/f", "socket://127.0.0.1",
                    "ipp://example.com", "socket://impressora.local\nextra"):
            with self.assertRaises(ValueError):
                man.web_config("device for FILA: " + uri)

    @patch("manutencao.subprocess.Popen")
    @patch("manutencao.localizar", return_value=None)
    def test_ausente(self, localizar, popen):
        with self.assertRaises(FileNotFoundError):
            man.iniciar()
        popen.assert_not_called()

    @patch("manutencao.subprocess.Popen")
    @patch("manutencao.localizar", return_value="/usr/bin/epson-printer-utility")
    def test_somente_abrir(self, localizar, popen):
        man.iniciar()
        popen.assert_called_once_with([localizar.return_value],
            start_new_session=True, stdin=man.subprocess.DEVNULL)


if __name__ == "__main__":
    unittest.main()
