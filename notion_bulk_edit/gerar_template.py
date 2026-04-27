"""Gera a planilha-template com 4 abas, cabeçalhos e validações básicas."""
from __future__ import annotations

import argparse
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from . import config
from .schemas import SCHEMAS


HEADERS = ("Identificador", "Propriedade", "Novo valor", "Usuário", "Justificativa")

# Quantas linhas de validação preencher (Excel exige range fixo).
LINHAS_VALIDACAO = 1000


def _aplica_cabecalho(ws) -> None:
    ws.append(HEADERS)
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor="DDDDDD")
    larguras = (40, 32, 50, 14, 50)
    for i, w in enumerate(larguras, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def _adiciona_validacoes(ws, base: str) -> None:
    # Coluna 4 (Usuário): lista fixa.
    usuarios = ",".join(config.USUARIOS_AUTORIZADOS)
    dv_user = DataValidation(
        type="list", formula1=f'"{usuarios}"', allow_blank=False,
        showErrorMessage=True, errorTitle="Usuário inválido",
        error="Use Déborah ou Leonardo.",
    )
    dv_user.add(f"D2:D{LINHAS_VALIDACAO + 1}")
    ws.add_data_validation(dv_user)

    # Coluna 2 (Propriedade): lista das propriedades editáveis daquela base.
    nomes = list(SCHEMAS[base]["props"].keys())
    # Excel limita a fórmula inline em ~255 chars; se ultrapassar, deixa livre.
    formula = ",".join(nomes)
    if len(formula) <= 250:
        dv_prop = DataValidation(
            type="list", formula1=f'"{formula}"', allow_blank=False,
            showErrorMessage=False,
        )
        dv_prop.add(f"B2:B{LINHAS_VALIDACAO + 1}")
        ws.add_data_validation(dv_prop)


def gerar(caminho: Path) -> None:
    """Cria o xlsx com as 4 abas configuradas."""
    wb = Workbook()
    # remove a aba default
    default = wb.active
    wb.remove(default)

    for base, sheet_name in config.SHEET_NAMES.items():
        ws = wb.create_sheet(title=sheet_name)
        _aplica_cabecalho(ws)
        _adiciona_validacoes(ws, base)
        ws.freeze_panes = "A2"

    wb.save(caminho)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="notion_bulk_edit.gerar_template",
        description="Gera a planilha-template para edição em massa.",
    )
    parser.add_argument("destino", help="caminho do arquivo .xlsx a criar")
    args = parser.parse_args(argv)

    destino = Path(args.destino).expanduser().resolve()
    destino.parent.mkdir(parents=True, exist_ok=True)
    gerar(destino)
    print(f"Template criado em: {destino}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
