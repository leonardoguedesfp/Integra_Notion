"""Resolução de identificadores (CNJ, CPF, título, URL) → page_id."""
from __future__ import annotations

import re
import unicodedata
from typing import Iterable

from . import config
from .notion_api import NotionClient


# UUIDs do Notion: 32 hex chars, com ou sem hífens.
_UUID_DASHED = re.compile(
    r"([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
    r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12})"
)


def _format_uuid(hex32: str) -> str:
    """Insere hífens no formato 8-4-4-4-12."""
    h = hex32.lower()
    return f"{h[0:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:32]}"


def extract_uuid_from_url(value: str) -> str | None:
    """Extrai um UUID do Notion de uma URL ou string. Retorna None se não houver."""
    if not value:
        return None
    s = value.strip()
    m = _UUID_DASHED.search(s)
    if m:
        return m.group(1).lower()
    # URLs slug-style ("...-<32hex>"): partir por separadores não-hex e
    # procurar um token de exatamente 32 chars hex (do fim para o começo, já
    # que o ID costuma estar no final da URL).
    for tok in reversed(re.split(r"[^0-9a-fA-F]+", s)):
        if len(tok) == 32:
            return _format_uuid(tok)
    return None


def is_notion_url(value: str) -> bool:
    """True se a célula parece uma URL do Notion."""
    if not value:
        return False
    s = value.strip().lower()
    return s.startswith("http") and "notion.so" in s


def normalize_digits(value: str) -> str:
    """Mantém só dígitos (útil para CPF/CNJ)."""
    return re.sub(r"\D", "", value or "")


def normalize_text(value: str) -> str:
    """Lower-case + remove acentos. Para nomes de pessoas."""
    if not value:
        return ""
    nfkd = unicodedata.normalize("NFKD", value.strip().lower())
    return "".join(c for c in nfkd if not unicodedata.combining(c))


# ---------------------------------------------------------------------------
# Extração de valores brutos das páginas
# ---------------------------------------------------------------------------
def _plain_text(rich: list[dict] | None) -> str:
    if not rich:
        return ""
    return "".join(part.get("plain_text", "") for part in rich)


def _extract_property_value(prop: dict) -> str:
    """Lê o valor de uma propriedade no formato cru da API."""
    t = prop.get("type")
    v = prop.get(t)
    if t == "title":
        return _plain_text(v)
    if t == "rich_text":
        return _plain_text(v)
    if t in ("url", "email", "phone_number"):
        return v or ""
    if t == "number":
        return str(v) if v is not None else ""
    return ""


# ---------------------------------------------------------------------------
# Caches
# ---------------------------------------------------------------------------
class ResolverCache:
    """Mantém mapas de chaves de negócio → page_id por base."""

    def __init__(self, client: NotionClient) -> None:
        self.client = client
        self.cnj_to_id: dict[str, str] = {}        # Processos
        self.cpf_to_id: dict[str, str] = {}        # Clientes
        self.titulo_catalogo_to_id: dict[str, str] = {}
        self._loaded: set[str] = set()

    # ----- carga ------------------------------------------------------------
    def carregar_processos(self) -> None:
        if "Processos" in self._loaded:
            return
        ds = config.DATA_SOURCES["Processos"]
        for page in self.client.query_data_source(ds):
            props = page.get("properties", {})
            titulo = props.get("Número do processo", {})
            cnj_raw = _extract_property_value(titulo)
            cnj = normalize_digits(cnj_raw)
            if cnj:
                self.cnj_to_id[cnj] = page["id"]
        self._loaded.add("Processos")

    def carregar_clientes(self) -> None:
        if "Clientes" in self._loaded:
            return
        ds = config.DATA_SOURCES["Clientes"]
        for page in self.client.query_data_source(ds):
            props = page.get("properties", {})
            cpf_raw = _extract_property_value(props.get("CPF/CNPJ", {}))
            cpf = normalize_digits(cpf_raw)
            if cpf:
                self.cpf_to_id[cpf] = page["id"]
        self._loaded.add("Clientes")

    def carregar_catalogo(self) -> None:
        if "CatalogoTarefas" in self._loaded:
            return
        ds = config.DATA_SOURCES["CatalogoTarefas"]
        for page in self.client.query_data_source(ds):
            props = page.get("properties", {})
            nome = _extract_property_value(props.get("Nome", {})).strip()
            if nome:
                self.titulo_catalogo_to_id[nome.casefold()] = page["id"]
        self._loaded.add("CatalogoTarefas")

    def carregar_todos(self) -> None:
        self.carregar_processos()
        self.carregar_clientes()
        self.carregar_catalogo()

    # ----- lookups ----------------------------------------------------------
    def resolver_cnj(self, cnj: str) -> str | None:
        return self.cnj_to_id.get(normalize_digits(cnj))

    def resolver_cpf(self, cpf: str) -> str | None:
        return self.cpf_to_id.get(normalize_digits(cpf))

    def resolver_titulo_catalogo(self, titulo: str) -> str | None:
        if not titulo:
            return None
        return self.titulo_catalogo_to_id.get(titulo.strip().casefold())


# ---------------------------------------------------------------------------
# Resolução do identificador da coluna 1
# ---------------------------------------------------------------------------
def resolver_identificador(base: str, identificador: str,
                           cache: ResolverCache) -> str | None:
    """Resolve o identificador da coluna 1 conforme a base. Retorna page_id ou None."""
    if not identificador:
        return None

    # URL do Notion sempre tem prioridade (em qualquer aba).
    if is_notion_url(identificador):
        return extract_uuid_from_url(identificador)

    if base == "Processos":
        return cache.resolver_cnj(identificador)
    if base == "Clientes":
        return cache.resolver_cpf(identificador)
    if base == "CatalogoTarefas":
        return cache.resolver_titulo_catalogo(identificador)
    if base == "Tarefas":
        # Para Tarefas, exigimos URL.
        return extract_uuid_from_url(identificador)
    return None


# ---------------------------------------------------------------------------
# Resolução de pessoas (people) por nome (case/accent-insensitive)
# ---------------------------------------------------------------------------
_PEOPLE_INDEX: dict[str, str] = {
    normalize_text(nome): uid for nome, uid in config.NOTION_USERS.items()
}


def resolver_pessoa(nome: str) -> str | None:
    """Mapeia nome (case/accent-insensitive) → uuid do usuário Notion."""
    if not nome:
        return None
    return _PEOPLE_INDEX.get(normalize_text(nome))


def resolver_pessoas(nomes: Iterable[str]) -> tuple[list[str], list[str]]:
    """Resolve uma lista. Retorna (uuids_resolvidos, nomes_não_encontrados)."""
    ok: list[str] = []
    miss: list[str] = []
    for n in nomes:
        uid = resolver_pessoa(n)
        if uid:
            ok.append(uid)
        else:
            miss.append(n)
    return ok, miss
