import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import banco
from regras import validar_e_transformar, ErroNegocioException
from soap_client import _parse_xml_paises


class TestRegrasIntegrador(unittest.TestCase):
    def test_pais_valido_retorna_payload_normalizado(self):
        entrada = {
            "codigo_iso": " br ",
            "nome": "Brazil",
            "capital": "Brasilia",
            "moeda": "brl",
        }
        saida = validar_e_transformar(entrada)
        self.assertEqual(saida["codigo_iso"], "BR")
        self.assertEqual(saida["moeda_iso"], "BRL")
        self.assertEqual(saida["origem"], "ERP_SOAP_IMPORT")

    def test_pais_sem_moeda_dispara_erro_negocio(self):
        entrada = {
            "codigo_iso": "AQ",
            "nome": "Antarctica",
            "capital": "",
            "moeda": "",
        }
        with self.assertRaises(ErroNegocioException):
            validar_e_transformar(entrada)

    def test_codigo_iso_invalido_dispara_erro_negocio(self):
        entrada = {
            "codigo_iso": "123",
            "nome": "Invalido",
            "capital": "",
            "moeda": "USD",
        }
        with self.assertRaises(ErroNegocioException):
            validar_e_transformar(entrada)

    def test_parse_xml_soap(self):
        xml_exemplo = """<?xml version="1.0" encoding="utf-8"?>
        <soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
          <soap:Body>
            <m:FullCountryInfoAllCountriesResponse xmlns:m="http://www.oorsprong.org/websamples.countryinfo">
              <m:FullCountryInfoAllCountriesResult>
                <m:tCountryInfo>
                  <m:sISOCode>BR</m:sISOCode>
                  <m:sName>Brazil</m:sName>
                  <m:sCapitalCity>Brasilia</m:sCapitalCity>
                  <m:sCurrencyISOCode>BRL</m:sCurrencyISOCode>
                </m:tCountryInfo>
              </m:FullCountryInfoAllCountriesResult>
            </m:FullCountryInfoAllCountriesResponse>
          </soap:Body>
        </soap:Envelope>"""
        resultado = _parse_xml_paises(xml_exemplo)
        self.assertEqual(len(resultado), 1)
        self.assertEqual(resultado[0]["codigo_iso"], "BR")
        self.assertEqual(resultado[0]["moeda"], "BRL")

    def test_idempotencia_banco(self):
        original_db = banco.DB_PATH
        with tempfile.TemporaryDirectory() as tmp:
            banco.DB_PATH = Path(tmp) / "teste.db"
            try:
                banco.iniciar_banco()
                self.assertFalse(banco.ja_processado_com_sucesso("BR"))

                banco.salvar_registro("BR", "Brazil", "BRL", "SUCESSO", 1, "OK")
                self.assertTrue(banco.ja_processado_com_sucesso("BR"))

                banco.salvar_registro("AQ", "Antarctica", "", "ERRO_NEGOCIO", 1, "Sem moeda")
                self.assertFalse(banco.ja_processado_com_sucesso("AQ"))
            finally:
                banco.DB_PATH = original_db


if __name__ == "__main__":
    unittest.main()
