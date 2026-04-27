"""Validações estáticas das linhas (sem chamar a API de update)."""
from __future__ import annotations

from . import config
from .encoders import encode_value, EncoderError
from .resolvers import ResolverCache, resolver_identificador
from .schemas import SCHEMAS, get_prop, is_nao_editavel


class LineValidationError(ValueError):
    """Falha em algum dos checks por linha."""


def validar_usuario(usuario: str) -> None:
    """A coluna 4 deve ser um dos usuários autorizados."""
    if (usuario or "").strip() not in config.USUARIOS_AUTORIZADOS:
        raise LineValidationError(
            f"usuário inválido: {usuario!r} (use {' ou '.join(config.USUARIOS_AUTORIZADOS)})"
        )


def validar_propriedade(base: str, nome_prop: str) -> None:
    """Confere se a propriedade existe e é editável."""
    nome = (nome_prop or "").strip()
    if not nome:
        raise LineValidationError("propriedade vazia")
    if is_nao_editavel(base, nome):
        raise LineValidationError(f"propriedade não editável: {nome!r}")
    if get_prop(base, nome) is None:
        raise LineValidationError(f"propriedade inexistente em {base!r}: {nome!r}")


def validar_linha(base: str, identificador: str, prop: str, valor: str,
                  usuario: str, cache: ResolverCache) -> tuple[str, dict]:
    """Faz todas as validações e devolve (page_id, payload).

    Levanta LineValidationError ou EncoderError em caso de falha.
    """
    validar_usuario(usuario)
    validar_propriedade(base, prop)

    page_id = resolver_identificador(base, identificador, cache)
    if not page_id:
        raise LineValidationError(
            f"identificador não encontrado em {base!r}: {identificador!r}"
        )

    spec = get_prop(base, prop)
    try:
        payload = encode_value(spec, valor, cache)
    except EncoderError as exc:
        raise LineValidationError(str(exc)) from exc

    return page_id, payload
