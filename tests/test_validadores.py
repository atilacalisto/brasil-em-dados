import unittest
from fastapi import HTTPException
from app.core.validadores import (
    validar_codigo_uf,
    validar_codigo_municipio,
    validar_ano,
    validar_intervalo_anos,
    validar_paginacao,
    sanitizar_regex,
)


class TestValidadores(unittest.TestCase):
    def test_validar_codigo_uf_valido(self):
        self.assertEqual(validar_codigo_uf("23"), "23")

    def test_validar_codigo_uf_invalido(self):
        for invalido in ["2", "234", "CE", ""]:
            with self.assertRaises(HTTPException) as ctx:
                validar_codigo_uf(invalido)
            self.assertEqual(ctx.exception.status_code, 400)

    def test_validar_codigo_municipio_valido(self):
        self.assertEqual(validar_codigo_municipio("2311306"), "2311306")

    def test_validar_codigo_municipio_invalido(self):
        for invalido in ["231130", "23113060", "quixada", ""]:
            with self.assertRaises(HTTPException) as ctx:
                validar_codigo_municipio(invalido)
            self.assertEqual(ctx.exception.status_code, 400)

    def test_validar_ano_valido_e_invalido(self):
        self.assertEqual(validar_ano(2022), 2022)
        with self.assertRaises(HTTPException):
            validar_ano(1800)
        with self.assertRaises(HTTPException):
            validar_ano(2200)

    def test_validar_intervalo_anos(self):
        self.assertEqual(validar_intervalo_anos(2010, 2022), (2010, 2022))
        self.assertEqual(validar_intervalo_anos(None, 2022), (None, 2022))
        with self.assertRaises(HTTPException):
            validar_intervalo_anos(2022, 2010)

    def test_validar_paginacao(self):
        self.assertEqual(validar_paginacao(0, 50), (0, 50))
        with self.assertRaises(HTTPException):
            validar_paginacao(-1, 20)
        with self.assertRaises(HTTPException):
            validar_paginacao(0, 150)

    def test_sanitizar_regex(self):
        self.assertEqual(sanitizar_regex("  Quixadá  "), "Quixadá")
        self.assertEqual(sanitizar_regex("São Paulo.*$"), r"São\ Paulo\.\*\$")
        with self.assertRaises(HTTPException):
            sanitizar_regex("   ")
        with self.assertRaises(HTTPException):
            sanitizar_regex("a" * 101)


if __name__ == "__main__":
    unittest.main()
