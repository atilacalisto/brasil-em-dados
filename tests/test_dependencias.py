import unittest
from fastapi import HTTPException
from app.core.dependencias import ParametrosPaginacao


class TestDependenciasPaginacao(unittest.TestCase):
    def test_parametros_padrao(self):
        params = ParametrosPaginacao(skip=0, limit=20, sort=None)
        self.assertEqual(params.skip, 0)
        self.assertEqual(params.limit, 20)
        self.assertIsNone(params.sort_campo)
        self.assertEqual(params.sort_direcao, 1)

    def test_sort_ascendente(self):
        params = ParametrosPaginacao(skip=10, limit=50, sort="nome")
        self.assertEqual(params.skip, 10)
        self.assertEqual(params.limit, 50)
        self.assertEqual(params.sort_campo, "nome")
        self.assertEqual(params.sort_direcao, 1)

    def test_sort_descendente(self):
        params = ParametrosPaginacao(skip=0, limit=10, sort="-populacao_estimada")
        self.assertEqual(params.sort_campo, "populacao_estimada")
        self.assertEqual(params.sort_direcao, -1)

    def test_sort_invalido_bloqueado(self):
        for sort_invalido in ["-", "-   ", "$where", "nome;drop", "campo.sub"]:
            with self.assertRaises(HTTPException) as ctx:
                ParametrosPaginacao(skip=0, limit=20, sort=sort_invalido)
            self.assertEqual(ctx.exception.status_code, 400)

    def test_paginacao_invalida_bloqueada(self):
        with self.assertRaises(HTTPException):
            ParametrosPaginacao(skip=-5, limit=20, sort=None)
        with self.assertRaises(HTTPException):
            ParametrosPaginacao(skip=0, limit=200, sort=None)


if __name__ == "__main__":
    unittest.main()
