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