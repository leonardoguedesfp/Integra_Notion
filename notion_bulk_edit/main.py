"""Entrypoint CLI: lê a planilha xlsx, valida, aplica e grava log."""
from __future__ import annotations

import argparse
import sys
import traceback
from datetime import datetime
from pathlib import Path
from typing import Iterator

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill

from . import config
from .encoders import decode_value
from .notion_api import NotionAPIError, NotionClient
from .resolvers import ResolverCache
from .schemas import SCHEMAS, get_prop
from .validators import LineValidationError, validar_linha


# ---------------------------------------------------------------------------
# Modelos
# ---------------------------------------------------------------------------
class LinhaPlanilha:
    """Linha bruta lida da planilha (1-indexed para casar com Excel)."""

    __slots__ = ("base", "linha", "identificador", "propriedade",
                 "valor_novo", "usuario", "justificativa")

    def __init__(self, base: str, linha: int, identificador: str,
                 propriedade: str, valor_novo: str, usuario: str,
                 justificativa: str) -> None:
        self.base = base
        self.linha = linha
        self.identificador = identificador
        self.propriedade = propriedade
        self.valor_novo = valor_novo
        self.usuario = usuario
        self.justificativa = justificativa


# ---------------------------------------------------------------------------
# Leitura da planilha
# ---------------------------------------------------------------------------
def _cell_str(value) -> str:
    """Normaliza qualquer valor da célula para string (preservando datas)."""
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.strftime("%d/%m/%Y")
    return str(value).strip()


def ler_planilha(caminho: Path) -> Iterator[LinhaPlanilha]:
    """Itera sobre todas as linhas das 4 abas."""
    wb = load_workbook(caminho, data_only=True)
    sheet_to_base = {nome: base for base, nome in config.SHEET_NAMES.items()}

    for sheet_name in wb.sheetnames:
        base = sheet_to_base.get(sheet_name)
        if not base:
            continue
        ws = wb[sheet_name]
        for idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            row = list(row) + [None] * (5 - len(row))  # garante 5 colunas
            ident, prop, valor, usuario, justif = (_cell_str(c) for c in row[:5])
            # pula linhas totalmente vazias
            if not any((ident, prop, valor, usuario, justif)):
                continue
            yield LinhaPlanilha(
                base=base, linha=idx,
                identificador=ident, propriedade=prop,
                valor_novo=valor, usuario=usuario,
                justificativa=justif,
            )


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOG_HEADERS = (
    "Timestamp", "Usuário", "Base", "Identificador", "UUID resolvido",
    "Propriedade", "Valor antigo", "Valor novo", "Status", "Justificativa",
)


class LogWriter:
    """Acumula linhas em memória e grava como xlsx no fim."""

    def __init__(self, dry_run: bool) -> None:
        self.dry_run = dry_run
        self.rows: list[tuple] = []
        ts = datetime.now().strftime("%d.%m.%Y_%H.%M.%S")
        sufixo = "_DRYRUN" if dry_run else ""
        self.path = config.LOGS_DIR / f"Log_{ts}{sufixo}.xlsx"
        self.ok = 0
        self.erro = 0

    def add(self, *, usuario: str, base: str, identificador: str, uuid: str,
            propriedade: str, valor_antigo: str, valor_novo: str,
            status: str, justificativa: str) -> None:
        if status.startswith("ERRO"):
            self.erro += 1
        else:
            self.ok += 1
        self.rows.append((
            datetime.now().astimezone().isoformat(timespec="seconds"),
            usuario, base, identificador, uuid, propriedade,
            valor_antigo, valor_novo, status, justificativa,
        ))

    def flush(self) -> Path:
        wb = Workbook()
        ws = wb.active
        ws.title = "Log"
        ws.append(LOG_HEADERS)
        for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.fill = PatternFill("solid", fgColor="DDDDDD")
        for row in self.rows:
            ws.append(row)
        widths = (22, 12, 18, 32, 38, 30, 40, 40, 50, 40)
        for i, w in enumerate(widths, start=1):
            ws.column_dimensions[ws.cell(1, i).column_letter].width = w
        wb.save(self.path)
        return self.path


# ---------------------------------------------------------------------------
# Pipeline por linha
# ---------------------------------------------------------------------------
def processar_linha(linha: LinhaPlanilha, *, client: NotionClient,
                    cache: ResolverCache, log: LogWriter,
                    apply_changes: bool) -> None:
    """Valida e (opcionalmente) aplica uma linha. Toda exceção vira ERRO no log."""
    page_id = ""
    valor_antigo = ""
    try:
        page_id, payload = validar_linha(
            base=linha.base,
            identificador=linha.identificador,
            prop=linha.propriedade,
            valor=linha.valor_novo,
            usuario=linha.usuario,
            cache=cache,
        )

        if apply_changes:
            page = client.get_page(page_id)
            spec = get_prop(linha.base, linha.propriedade)
            prop_atual = (page.get("properties") or {}).get(linha.propriedade, {})
            valor_antigo = decode_value(spec, prop_atual, cache)
            client.update_page(page_id, {linha.propriedade: payload})
            status = "OK"
        else:
            status = "OK (DRY RUN)"

    except LineValidationError as exc:
        status = f"ERRO: {exc}"
    except NotionAPIError as exc:
        status = f"ERRO: API Notion — {exc}"
    except Exception as exc:  # noqa: BLE001
        status = f"ERRO: {type(exc).__name__} — {exc}"
        # Em modo verbose poderíamos imprimir traceback; aqui ficamos só com a msg.

    log.add(
        usuario=linha.usuario, base=linha.base,
        identificador=linha.identificador, uuid=page_id,
        propriedade=linha.propriedade,
        valor_antigo=valor_antigo, valor_novo=linha.valor_novo,
        status=status, justificativa=linha.justificativa,
    )


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def _confirma_apply(total: int) -> bool:
    resposta = input(f"Aplicar {total} alterações reais no Notion? [s/N] ").strip().lower()
    return resposta in ("s", "sim", "y", "yes")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="notion_bulk_edit",
        description="Edição em massa de propriedades nas bases do Notion.",
    )
    parser.add_argument("planilha", help="caminho do arquivo .xlsx de alterações")
    parser.add_argument("--apply", action="store_true",
                        help="aplica de verdade (padrão é dry-run)")
    args = parser.parse_args(argv)

    caminho = Path(args.planilha).expanduser().resolve()
    if not caminho.exists():
        print(f"ERRO: planilha não encontrada: {caminho}", file=sys.stderr)
        return 2

    if not config.NOTION_TOKEN:
        print("ERRO: NOTION_TOKEN não configurado — confira o .env", file=sys.stderr)
        return 2

    client = NotionClient()

    # Validação de token.
    try:
        client.me()
    except NotionAPIError as exc:
        if exc.status == 401:
            print("ERRO: Token inválido — confira o .env", file=sys.stderr)
        else:
            print(f"ERRO ao validar token: {exc}", file=sys.stderr)
        return 2

    print("Lendo planilha...")
    linhas = list(ler_planilha(caminho))
    if not linhas:
        print("Nenhuma linha encontrada nas abas conhecidas.")
        return 0
    print(f"{len(linhas)} linhas encontradas.")

    if args.apply and not _confirma_apply(len(linhas)):
        print("Cancelado pelo usuário.")
        return 1

    print("Carregando caches de resolução (CNJ, CPF, Catálogo)...")
    cache = ResolverCache(client)
    try:
        cache.carregar_todos()
    except NotionAPIError as exc:
        print(f"ERRO ao carregar caches: {exc}", file=sys.stderr)
        return 2

    log = LogWriter(dry_run=not args.apply)
    print(f"Processando linhas em modo {'APPLY' if args.apply else 'DRY-RUN'}...")
    for i, linha in enumerate(linhas, start=1):
        processar_linha(linha, client=client, cache=cache,
                        log=log, apply_changes=args.apply)
        if i % 25 == 0:
            print(f"  ... {i}/{len(linhas)}")

    path = log.flush()
    print(f"\nResumo: {log.ok} OK, {log.erro} ERRO — ver {path}")
    return 0 if log.erro == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
