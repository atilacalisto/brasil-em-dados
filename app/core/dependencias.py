from typing import Optional
from fastapi import HTTPException, Query, status
from app.core.validadores import validar_paginacao






class ParametrosPaginacao:
    def __init__(
        self,
        skip: int = Query(0, description="Quantidade de registros a pular (offset)."),
        limit: int = Query(
            20, description="Quantidade máxima de registros retornados (1 a 100)."
        ),
        sort: Optional[str] = Query(
            None,
            description="Campo para ordenação. Use prefixo '-' para ordem decrescente (ex.: -populacao_estimada).",
        ),
    ):
        self.skip, self.limit = validar_paginacao(skip, limit)
        self.sort_campo, self.sort_direcao = self._interpretar_sort(sort)

    @staticmethod
    def _interpretar_sort(sort: Optional[str]) -> tuple[Optional[str], int]:
        if not sort or not sort.strip():
            return None, 1

        valor = sort.strip()
        if valor.startswith("-"):
            campo = valor[1:].strip()
            direcao = -1
        else:
            campo = valor
            direcao = 1

        if not campo or not campo.replace("_", "").isalnum():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Parâmetro 'sort' inválido: '{sort}'.",
            )

        return campo, direcao