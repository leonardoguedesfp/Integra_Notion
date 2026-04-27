"""Carrega o .env e expõe constantes globais (IDs das bases, usuários, nomes de aba)."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"
LOGS_DIR = BASE_DIR / "logs"
LOGS_DIR.mkdir(exist_ok=True)

load_dotenv(ENV_PATH)

NOTION_TOKEN: str = os.getenv("NOTION_TOKEN", "").strip()
NOTION_VERSION: str = os.getenv("NOTION_VERSION", "2022-06-28").strip()
NOTION_API_BASE: str = "https://api.notion.com"

# IDs das data sources (uma por base).
DATA_SOURCES: dict[str, str] = {
    "Processos":       "5e93b734-4043-4c89-a513-5e00a14081bb",
    "Clientes":        "939e5dcf-51bd-4ffa-a28e-0313899fd229",
    "Tarefas":         "3a8bb311-5c1b-42ac-a3b2-859b75911e91",
    "CatalogoTarefas": "79afc833-77e2-4574-98ba-ebed7bd7e66c",
}

# Nome (com emoji) de cada aba na planilha de entrada.
SHEET_NAMES: dict[str, str] = {
    "Processos":       "⚖️ Processos",
    "Clientes":        "👥 Clientes",
    "Tarefas":         "🎯 Tarefas",
    "CatalogoTarefas": "📚 Catálogo de Tarefas",
}

# Mapa nome → uuid dos usuários do workspace.
NOTION_USERS: dict[str, str] = {
    "Ricardo":               "23fd872b-594c-814a-b7b8-00025b13b424",
    "Leonardo":              "240d872b-594c-81f4-82e1-000212a926fc",
    "Déborah":               "23fd872b-594c-8178-840c-00029746e827",
    "Juliana Vieira":        "166d872b-594c-81ec-990b-00026409ea7f",
    "Maria Isabel Conforti": "24cd872b-594c-81c0-affb-0002f2813b3e",
    "Juliana Chiaratto":     "23fd872b-594c-8157-9fa5-0002f2c985c0",
    "Cris Guedes":           "375960c9-51c0-4168-9f6d-3926e297aca1",
    "Ana Maria Areia Alves": "23fd872b-594c-81b5-ad3b-000231a12c8b",
    "Cecília":               "23fd872b-594c-818d-b8d8-0002df4fef64",
    "Vitor G. F. Passos":    "1f7d872b-594c-810f-8122-0002665182f5",
    "Samantha Mickievicz":   "23dd872b-594c-8102-a3f5-000231f8fea0",
    "Shirley Pessôa":        "23fd872b-594c-8115-a402-000200f69c4d",
    "Marta Vinagre":         "23fd872b-594c-81a6-a5e1-000288b6369d",
    "Erika Montalvan":       "23fd872b-594c-8151-a83f-0002f18b8f66",
    "Cíntia Pessôa":         "23fd872b-594c-811c-a0a7-00021964ceab",
    "Alanio Alves da Silva": "23ed872b-594c-8108-84ac-0002bad83051",
}

# Usuários autorizados a registrar alterações (coluna 4 da planilha).
USUARIOS_AUTORIZADOS: tuple[str, ...] = ("Déborah", "Leonardo")

# Sentinela de limpeza de campo.
SENTINEL_CLEAR: str = "<vazio>"

# Rate limit: 3 req/s.
RATE_LIMIT_RPS: float = 3.0
