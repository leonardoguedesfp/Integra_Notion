"""Codifica valores da planilha em payloads JSON da API e decodifica para leitura."""
from __future__ import annotations

from datetime import datetime

from . import config
from .resolvers import (
    ResolverCache, extract_uuid_from_url, is_notion_url, resolver_pessoas,
)
from .schemas import PropSpec


class EncoderError(ValueError):
    """Erro de codificação de valor (formato, vocabulário, lookup)."""


# ---------------------------------------------------------------------------
# Helpers de parsing
# ---------------------------------------------------------------------------
def _split_multi(value: str) -> list[str]:
    """Quebra valor por ';' e remove espaços/itens vazios."""
    return [p.strip() for p in (value or "").split(";") if p.strip()]


def _parse_date_br(value: str) -> str:
    """dd/mm/aaaa → YYYY-MM-DD. Aceita datetime já em ISO."""
    s = (value or "").strip()
    if not s:
        raise EncoderError("data vazia")
    # Tenta dd/mm/aaaa primeiro.
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            continue
    raise EncoderError(f"data inválida: {s!r} (use dd/mm/aaaa)")


def _parse_number(value: str) -> float | int:
    s = (value or "").strip()
    if not s:
        raise EncoderError("número vazio")
    # Heurística simples de decimal BR: se houver vírgula e nenhum ponto, troca.
    if "," in s and "." not in s:
        s = s.replace(",", ".")
    else:
        s = s.replace(".", "").replace(",", ".") if s.count(",") == 1 and "." in s else s
    try:
        f = float(s)
    except ValueError:
        raise EncoderError(f"número inválido: {value!r}")
    return int(f) if f.is_integer() else f


def _parse_checkbox(value: str) -> bool:
    s = (value or "").strip().lower()
    if s in ("sim", "s", "true", "verdadeiro", "yes", "y", "x", "1"):
        return True
    if s in ("não", "nao", "n", "false", "falso", "no", "0"):
        return False
    raise EncoderError(f"checkbox inválido: {value!r} (use Sim ou Não)")


def is_clear(value: str) -> bool:
    """True se a célula contém o sentinela de limpeza."""
    return (value or "").strip() == config.SENTINEL_CLEAR


# ---------------------------------------------------------------------------
# Encoders por tipo
# ---------------------------------------------------------------------------
def encode_value(spec: PropSpec, raw: str, cache: ResolverCache) -> dict:
    """Converte o texto da planilha no payload da propriedade Notion.

    Levanta EncoderError em qualquer falha de parsing/lookup/vocabulário.
    """
    if is_clear(raw):
        return _clear_payload(spec)

    s = "" if raw is None else str(raw)

    if spec.tipo == "title":
        return {"title": [{"type": "text", "text": {"content": s}}]}

    if spec.tipo in ("text", "rich_text"):
        return {"rich_text": [{"type": "text", "text": {"content": s}}]}

    if spec.tipo == "url":
        return {"url": s.strip() or None}

    if spec.tipo == "email":
        return {"email": s.strip() or None}

    if spec.tipo == "phone_number":
        return {"phone_number": s.strip() or None}

    if spec.tipo == "number":
        return {"number": _parse_number(s)}

    if spec.tipo == "checkbox":
        return {"checkbox": _parse_checkbox(s)}

    if spec.tipo == "date":
        return {"date": {"start": _parse_date_br(s)}}

    if spec.tipo == "select":
        opt = s.strip()
        if spec.opcoes and opt not in spec.opcoes:
            raise EncoderError(
                f"opção {opt!r} fora do vocabulário de {spec.nome!r}: "
                f"{', '.join(spec.opcoes)}"
            )
        return {"select": {"name": opt}}

    if spec.tipo == "multi_select":
        opts = _split_multi(s)
        if spec.opcoes:
            invalidos = [o for o in opts if o not in spec.opcoes]
            if invalidos:
                raise EncoderError(
                    f"opções fora do vocabulário de {spec.nome!r}: "
                    f"{', '.join(invalidos)}"
                )
        return {"multi_select": [{"name": o} for o in opts]}

    if spec.tipo == "people":
        nomes = _split_multi(s)
        uids, miss = resolver_pessoas(nomes)
        if miss:
            raise EncoderError(
                f"pessoa(s) não encontrada(s): {', '.join(miss)}"
            )
        return {"people": [{"id": u} for u in uids]}

    if spec.tipo == "relation":
        return {"relation": _encode_relation(spec, s, cache)}

    raise EncoderError(f"tipo não suportado: {spec.tipo}")


def _encode_relation(spec: PropSpec, raw: str, cache: ResolverCache) -> list[dict]:
    """Resolve cada item (separado por ;) para o page_id alvo."""
    itens = _split_multi(raw)
    if not itens:
        return []
    rels: list[dict] = []
    miss: list[str] = []

    for item in itens:
        # URL do Notion sempre vence.
        if is_notion_url(item):
            uid = extract_uuid_from_url(item)
            if uid:
                rels.append({"id": uid})
                continue
            miss.append(item)
            continue

        if spec.relation_chave == "cnj":
            uid = cache.resolver_cnj(item)
        elif spec.relation_chave == "cpf":
            uid = cache.resolver_cpf(item)
        elif spec.relation_chave == "title":
            uid = cache.resolver_titulo_catalogo(item)
        elif spec.relation_chave == "url":
            uid = extract_uuid_from_url(item)
        else:
            uid = None

        if uid:
            rels.append({"id": uid})
        else:
            miss.append(item)

    if miss:
        raise EncoderError(
            f"relation {spec.nome!r}: não resolvido(s) → {', '.join(miss)}"
        )
    return rels


def _clear_payload(spec: PropSpec) -> dict:
    """Gera o payload de limpeza adequado ao tipo."""
    t = spec.tipo
    if t == "title":
        return {"title": []}
    if t in ("text", "rich_text"):
        return {"rich_text": []}
    if t == "url":
        return {"url": None}
    if t == "email":
        return {"email": None}
    if t == "phone_number":
        return {"phone_number": None}
    if t == "number":
        return {"number": None}
    if t == "checkbox":
        return {"checkbox": False}
    if t == "date":
        return {"date": None}
    if t == "select":
        return {"select": None}
    if t == "multi_select":
        return {"multi_select": []}
    if t == "people":
        return {"people": []}
    if t == "relation":
        return {"relation": []}
    raise EncoderError(f"tipo não suportado para limpeza: {t}")


# ---------------------------------------------------------------------------
# Decoders — para registrar "valor antigo" no log na mesma codificação
# ---------------------------------------------------------------------------
def _plain_text(rich: list[dict] | None) -> str:
    if not rich:
        return ""
    return "".join(part.get("plain_text", "") for part in rich)


_USERS_BY_ID: dict[str, str] = {uid: nome for nome, uid in config.NOTION_USERS.items()}


def decode_value(spec: PropSpec, prop: dict, cache: ResolverCache) -> str:
    """Lê o valor cru de uma propriedade e devolve string na codificação de entrada."""
    t = prop.get("type")
    v = prop.get(t)

    if t == "title":
        return _plain_text(v)
    if t == "rich_text":
        return _plain_text(v)
    if t in ("url", "email", "phone_number"):
        return v or ""
    if t == "number":
        if v is None:
            return ""
        return str(v).replace(".", ",") if isinstance(v, float) else str(v)
    if t == "checkbox":
        return "Sim" if v else "Não"
    if t == "date":
        if not v or not v.get("start"):
            return ""
        try:
            return datetime.fromisoformat(v["start"][:10]).strftime("%d/%m/%Y")
        except ValueError:
            return v.get("start", "")
    if t == "select":
        return (v or {}).get("name", "") if v else ""
    if t == "multi_select":
        return "; ".join(o.get("name", "") for o in (v or []))
    if t == "people":
        nomes = []
        for u in (v or []):
            uid = u.get("id", "")
            nomes.append(_USERS_BY_ID.get(uid, u.get("name") or uid))
        return "; ".join(nomes)
    if t == "relation":
        return _decode_relation(spec, v or [], cache)
    return ""


def _decode_relation(spec: PropSpec, items: list[dict], cache: ResolverCache) -> str:
    """Reconstrói a chave de negócio de cada relation; cai para page_id se não achar."""
    chave = spec.relation_chave
    saida: list[str] = []
    if chave == "cnj":
        inv = {v: k for k, v in cache.cnj_to_id.items()}
    elif chave == "cpf":
        inv = {v: k for k, v in cache.cpf_to_id.items()}
    elif chave == "title":
        inv = {v: k for k, v in cache.titulo_catalogo_to_id.items()}
    else:
        inv = {}

    for it in items:
        pid = it.get("id", "")
        if chave in ("cnj", "cpf") and pid in inv:
            saida.append(_format_cnj_or_cpf(inv[pid], chave))
        elif chave == "title" and pid in inv:
            saida.append(inv[pid])
        else:
            # Sem mapeamento reverso (ex.: Tarefas) → devolve o page_id.
            saida.append(pid)
    return "; ".join(saida)


def _format_cnj_or_cpf(digits: str, chave: str) -> str:
    """Formata números crus de volta na máscara usual."""
    d = digits
    if chave == "cpf" and len(d) == 11:
        return f"{d[0:3]}.{d[3:6]}.{d[6:9]}-{d[9:11]}"
    if chave == "cpf" and len(d) == 14:
        return f"{d[0:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:14]}"
    if chave == "cnj" and len(d) == 20:
        return f"{d[0:7]}-{d[7:9]}.{d[9:13]}.{d[13:14]}.{d[14:16]}.{d[16:20]}"
    return digits
