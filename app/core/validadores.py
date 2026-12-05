import re




from typing import Optional
from fastapi import HTTPException, status


def validar_codigo_uf(codigo_uf: str) -> str:
    if not re.fullmatch(r"\d{2}", codigo_uf):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Código de UF inválido: '{codigo_uf}'. Deve conter exatamente 2 dígitos numéricos.",
        )
    return codigo_uf


def validar_codigo_municipio(codigo_ibge: str) -> str:
    if not re.fullmatch(r"\d{7}", codigo_ibge):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Código IBGE de município inválido: '{codigo_ibge}'. Deve conter exatamente 7 dígitos numéricos.",
        )
    return codigo_ibge


def validar_ano(ano: int, ano_min: int = 1900, ano_max: int = 2100) -> int:
    if ano < ano_min or ano > ano_max:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Ano inválido: {ano}. Deve estar entre {ano_min} e {ano_max}.",
        )
    return ano


def validar_intervalo_anos(
    ano_inicio: Optional[int], ano_fim: Optional[int]
) -> tuple[Optional[int], Optional[int]]:
    if ano_inicio is not None:
        validar_ano(ano_inicio)
    if ano_fim is not None:
        validar_ano(ano_fim)
    if ano_inicio is not None and ano_fim is not None and ano_inicio > ano_fim:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Intervalo de anos inválido: ano_inicio ({ano_inicio}) não pode ser maior que ano_fim ({ano_fim}).",
        )
    return ano_inicio, ano_fim


def validar_paginacao(skip: int, limit: int, max_limit: int = 100) -> tuple[int, int]:
    if skip < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="O parâmetro 'skip' deve ser maior ou igual a 0.",
        )
    if limit < 1 or limit > max_limit:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"O parâmetro 'limit' deve estar entre 1 e {max_limit}.",
        )
    return skip, limit


def sanitizar_regex(texto: str, max_len: int = 100) -> str:
    texto_limpo = texto.strip()
    if not texto_limpo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="O termo de busca não pode ser vazio.",
        )
    if len(texto_limpo) > max_len:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"O termo de busca excede o limite de {max_len} caracteres.",
        )
    return re.escape(texto_limpo)