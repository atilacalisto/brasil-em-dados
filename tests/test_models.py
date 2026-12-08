import unittest
from pydantic import ValidationError
from app.models.estado import EstadoCreate, EstadoResponse
from app.models.municipio import MunicipioCreate, MunicipioResponse
from app.models.populacao import PopulacaoCreate, PopulacaoResponse
from app.models.pib import PibCreate, PibResponse
from app.models.idhm import IdhmCreate, IdhmResponse


class TestModelsPydantic(unittest.TestCase):
    def test_estado_valido_e_invalido(self):
        estado = EstadoCreate(
            codigo_uf="23",
            nome="Ceará",
            sigla="CE",
            regiao="Nordeste",
            idhm_medio=0.734,
        )
        self.assertEqual(estado.codigo_uf, "23")

        with self.assertRaises(ValidationError):
            EstadoCreate(
                codigo_uf="230",
                nome="Ceará",
                sigla="CE",
                regiao="Nordeste",
            )

    def test_municipio_valido_e_invalido(self):
        mun = MunicipioCreate(
            codigo_ibge="2311306",
            nome="Quixadá",
            uf_id="23",
            latitude=-4.9714,
            longitude=-39.0153,
        )
        self.assertEqual(mun.codigo_ibge, "2311306")

        with self.assertRaises(ValidationError):
            MunicipioCreate(
                codigo_ibge="123",
                nome="Quixadá",
                uf_id="23",
            )

    def test_populacao_valida_e_negativa(self):
        pop = PopulacaoCreate(
            municipio_id="2311306",
            ano=2026,
            populacao_estimada=88321,
        )
        self.assertEqual(pop.populacao_estimada, 88321)

        with self.assertRaises(ValidationError):
            PopulacaoCreate(
                municipio_id="2311306",
                ano=2026,
                populacao_estimada=-10,
            )

    def test_pib_valido_e_alias_id(self):
        pib = PibCreate(
            municipio_id="2311306",
            ano=2023,
            pib_total=1424438.0,
        )
        self.assertEqual(pib.pib_total, 1424438.0)

        pib_resp = PibResponse(
            _id="6755a1b2c3d4e5f600000001",
            municipio_id="2311306",
            ano=2023,
            pib_total=1424438.0,
        )
        self.assertEqual(pib_resp.id, "6755a1b2c3d4e5f600000001")

    def test_idhm_limites_e_alias_id(self):
        idhm = IdhmCreate(
            municipio_id="2311306",
            ano=2010,
            idhm_geral=0.659,
        )
        self.assertEqual(idhm.idhm_geral, 0.659)

        idhm_resp = IdhmResponse(
            _id="6755a1b2c3d4e5f600000002",
            municipio_id="2311306",
            ano=2010,
            idhm_geral=0.659,
        )
        self.assertEqual(idhm_resp.id, "6755a1b2c3d4e5f600000002")

        with self.assertRaises(ValidationError):
            IdhmCreate(
                municipio_id="2311306",
                ano=2010,
                idhm_geral=1.5,
            )


if __name__ == "__main__":
    unittest.main()
