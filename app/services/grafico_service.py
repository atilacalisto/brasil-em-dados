import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import io
from pymongo.database import Database

class GraficoService:
    def __init__(self, db: Database):
        self.db = db

    def gerar_grafico_populacao(self, municipio_id: str):
        dados = list(self.db.populacao.find({"municipio_id": municipio_id}).sort("ano", 1))
        
        if not dados:
            return None, None

        municipio = self.db.municipios.find_one({"_id": municipio_id})
        nome_municipio = municipio["nome"] if municipio else municipio_id

        anos = [d["ano"] for d in dados]
        populacoes = [d.get("populacao_estimada", 0) for d in dados]

        plt.figure(figsize=(10, 6))
        plt.plot(anos, populacoes, marker='o', color='teal', linestyle='-', linewidth=2)
        
        plt.title(f"Evolução Populacional - {nome_municipio}")
        plt.xlabel("Ano")
        plt.ylabel("População")
        plt.grid(True, linestyle='--', alpha=0.6)
        
        buf = io.BytesIO()
        plt.savefig(buf, format="png", bbox_inches="tight")
        buf.seek(0)
        plt.close()
        
        return buf, nome_municipio

    def gerar_grafico_pib_top_municipios(self, ano: int | None = None, limite: int = 10):
        from app.services.agregacao_service import AgregacaoService

        dados = AgregacaoService(self.db).pib_top_municipios(ano=ano, limite=limite)
        itens = dados.get("itens") or []
        if not itens:
            return None, dados.get("ano")

        labels = dados["labels"][::-1]
        valores = dados["valores_pib_total"][::-1]
        ano_ref = dados.get("ano")

        plt.figure(figsize=(10, 6))
        plt.barh(labels, valores, color="teal")

        titulo_ano = f" ({ano_ref})" if ano_ref else ""
        plt.title(f"Top {len(itens)} Municípios por PIB{titulo_ano}")
        plt.xlabel("PIB Total (em mil R$)")
        plt.ylabel("Município")
        plt.grid(True, axis="x", linestyle="--", alpha=0.6)

        buf = io.BytesIO()
        plt.savefig(buf, format="png", bbox_inches="tight")
        buf.seek(0)
        plt.close()

        return buf, ano_ref

    def gerar_grafico_pib_por_regiao(self, ano: int | None = None):
        from app.services.agregacao_service import AgregacaoService

        dados = AgregacaoService(self.db).pib_por_regiao(ano=ano)
        itens = dados.get("itens") or []
        if not itens:
            return None, dados.get("ano")

        labels = dados["labels"]
        valores = dados["valores"]
        ano_ref = dados.get("ano")

        plt.figure(figsize=(10, 6))
        plt.bar(labels, valores, color="teal")

        titulo_ano = f" ({ano_ref})" if ano_ref else ""
        plt.title(f"PIB Total por Região{titulo_ano}")
        plt.xlabel("Região")
        plt.ylabel("PIB Total (em mil R$)")
        plt.grid(True, axis="y", linestyle="--", alpha=0.6)

        buf = io.BytesIO()
        plt.savefig(buf, format="png", bbox_inches="tight")
        buf.seek(0)
        plt.close()

        return buf, ano_ref