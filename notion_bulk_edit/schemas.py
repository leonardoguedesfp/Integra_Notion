"""Schemas das 4 bases: tipo de cada propriedade, vocabulário e relations."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class PropSpec:
    """Especificação de uma propriedade editável."""
    nome: str
    tipo: str  # title | text | number | select | multi_select | checkbox | date |
               # url | email | phone_number | relation | people
    opcoes: tuple[str, ...] = ()        # vocabulário fechado de selects
    relation_para: str | None = None    # nome da base alvo (Processos/Clientes/CatalogoTarefas)
    relation_chave: str | None = None   # tipo da chave usada (cnj/cpf/title)


# ---------------------------------------------------------------------------
# Processos
# ---------------------------------------------------------------------------
PROCESSOS_PROPS: tuple[PropSpec, ...] = (
    PropSpec("Número do processo", "title"),
    PropSpec("Número STF", "text"),
    PropSpec("Número STJ/TST", "text"),
    PropSpec("ID Legal One", "number"),
    PropSpec("Natureza", "select", ("Trabalhista", "Cível")),
    PropSpec(
        "Tribunal", "select",
        ("TRT/10", "TJDFT", "TJRJ", "TJRS", "TJBA", "TJMG", "TJSP", "TJSC",
         "TJPR", "TJMS", "TJES", "TJGO", "TST", "STJ", "STF", "Outro"),
    ),
    PropSpec("Instância", "select", ("1º grau", "2º grau", "TST", "STJ", "STF")),
    PropSpec("Cidade", "text"),
    PropSpec("Vara", "text"),
    PropSpec("Turma no 2º grau", "text"),
    PropSpec("Turma no STF", "text"),
    PropSpec("Turma no STJ/TST", "text"),
    PropSpec("Relator no 2º grau", "text"),
    PropSpec("Relator no STF", "text"),
    PropSpec("Relator no STJ/TST", "text"),
    PropSpec(
        "Tipo de processo", "select",
        ("Principal", "Incidente", "Recurso autônomo", "Reclamação constitucional"),
    ),
    PropSpec(
        "Tipo de ação", "multi_select",
        (
            "Revisão de benefício (Tema 955)", "Revisão de benefício (antigo)",
            "Indenização — I", "Indenização — IR", "Indenização — RI", "Indenização — R",
            "Verbas trabalhistas", "Horas extras", "Anuênios",
            "Ação de 15 minutos", "Ação PREVI", "Ação CASSI", "Execução de AC",
            "Periculosidade", "Redução Salarial — HE", "Redução Salarial — PCS",
            "Descomissionamento", "Descomissionamento — LS", "Preservação",
            "Plano de Saúde", "Outra",
        ),
    ),
    PropSpec("Detalhamento da ação", "text"),
    PropSpec("Posição do cliente", "select", ("Autor", "Réu", "Recorrente", "Recorrido")),
    PropSpec(
        "Partes adversas", "multi_select",
        (
            "Banco do Brasil", "PREVI", "CASSI", "Bradesco Saúde", "Outro",
            "BB administradora de Consórcios S.A",
        ),
    ),
    PropSpec(
        "Fase", "select",
        ("Cognitiva", "Executiva", "Liquidação pendente", "Liquidação de sentença",
         "TJ - sentença não será executada"),
    ),
    PropSpec(
        "Status", "select",
        ("Ativo", "Arquivado provisoriamente (tema 955)", "Arquivado"),
    ),
    PropSpec("Data de distribuição", "date"),
    PropSpec("Data do trânsito em julgado (cognitiva)", "date"),
    PropSpec("Data do trânsito em julgado (executiva)", "date"),
    PropSpec("Tema 955 — Sobrestado", "checkbox"),
    PropSpec("Sobrestado - TJ conexa", "checkbox"),
    PropSpec("Sobrestado - IRR 20", "checkbox"),
    PropSpec("Observações", "text"),
    PropSpec("Link externo", "url"),
    PropSpec("Clientes", "relation", relation_para="Clientes", relation_chave="cpf"),
    PropSpec("Processo pai", "relation", relation_para="Processos", relation_chave="cnj"),
    PropSpec("Tarefas", "relation", relation_para="Tarefas", relation_chave="url"),
)

PROCESSOS_NAO_EDITAVEIS: frozenset[str] = frozenset({
    "Atualizado em", "Criado em", "Criado em 1", "Desdobramentos", "Documentos",
})

# ---------------------------------------------------------------------------
# Clientes
# ---------------------------------------------------------------------------
CLIENTES_PROPS: tuple[PropSpec, ...] = (
    PropSpec("Nome", "title"),
    PropSpec("CPF/CNPJ", "text"),
    PropSpec("Tipo", "select", ("PF", "PJ")),
    PropSpec("Status do cadastro", "select", ("Ativo", "Inativo", "Prospect")),
    PropSpec("Sexo", "select", ("Feminino", "Masculino")),
    PropSpec(
        "Estado civil", "select",
        ("solteiro(a)", "casado(a)", "em união estável",
         "separado(a) judicialmente", "divorciado(a)", "viúvo(a)"),
    ),
    PropSpec(
        "Situação funcional", "select",
        ("Aposentado", "Ativo (em atividade)", "Pensionista",
         "Ex-funcionário", "Não se aplica"),
    ),
    PropSpec(
        "UF", "select",
        ("AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS",
         "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC",
         "SP", "SE", "TO"),
    ),
    PropSpec("Data de nascimento", "date"),
    PropSpec("Data de ingresso no BB", "date"),
    PropSpec("Data de aposentadoria", "date"),
    PropSpec("Falecido", "checkbox"),
    PropSpec("RG", "text"),
    PropSpec("Órgão expedidor", "text"),
    PropSpec("Profissão", "text"),
    PropSpec("Telefone", "phone_number"),
    PropSpec("E-mail", "email"),
    PropSpec("Outros telefones", "text"),
    PropSpec("Outros e-mails", "text"),
    PropSpec("Logradouro", "text"),
    PropSpec("Número", "text"),
    PropSpec("Complemento", "text"),
    PropSpec("Bairro", "text"),
    PropSpec("Cidade", "text"),
    PropSpec("CEP", "text"),
    PropSpec("Observações", "text"),
    PropSpec("Sucessor de", "relation", relation_para="Clientes", relation_chave="cpf"),
)

CLIENTES_NAO_EDITAVEIS: frozenset[str] = frozenset({
    "Atualizado em", "Criado em", "Sucedido por", "Processos", "Documentos",
})

# ---------------------------------------------------------------------------
# Tarefas
# ---------------------------------------------------------------------------
TAREFAS_PROPS: tuple[PropSpec, ...] = (
    PropSpec("Tarefa", "title"),
    PropSpec("Descrição", "text"),
    PropSpec("Processo", "relation", relation_para="Processos", relation_chave="cnj"),
    PropSpec("Tipo de tarefa", "relation", relation_para="CatalogoTarefas", relation_chave="title"),
    PropSpec("Responsável", "people"),
    PropSpec("Revisor 1", "people"),
    PropSpec("Revisor 2", "people"),
    PropSpec("Revisor 3", "people"),
    PropSpec("Peça responsável", "url"),
    PropSpec("Peça revisor 1", "url"),
    PropSpec("Peça revisor 2", "url"),
    PropSpec("Peça revisor 3", "url"),
    PropSpec("Data de publicação", "date"),
    PropSpec("Prazo fatal", "date"),
    PropSpec("Data de protocolo", "date"),
)

TAREFAS_NAO_EDITAVEIS: frozenset[str] = frozenset({
    "Atualizado em", "Criado em", "Cliente", "Tribunal",
})

# ---------------------------------------------------------------------------
# Catálogo de Tarefas
# ---------------------------------------------------------------------------
CATALOGO_PROPS: tuple[PropSpec, ...] = (
    PropSpec("Nome", "title"),
    PropSpec(
        "Categoria", "select",
        ("Peças processuais", "Outras tarefas jurídicas", "Administrativo", "Diversos"),
    ),
    PropSpec("Prazo", "number"),
    PropSpec("Observações", "text"),
)

CATALOGO_NAO_EDITAVEIS: frozenset[str] = frozenset({
    "Atualizado em", "Criado em", "Tarefas",
})

# ---------------------------------------------------------------------------
# Registro mestre
# ---------------------------------------------------------------------------
SCHEMAS: dict[str, dict] = {
    "Processos": {
        "props": {p.nome: p for p in PROCESSOS_PROPS},
        "nao_editaveis": PROCESSOS_NAO_EDITAVEIS,
        "id_kind": "cnj",
    },
    "Clientes": {
        "props": {p.nome: p for p in CLIENTES_PROPS},
        "nao_editaveis": CLIENTES_NAO_EDITAVEIS,
        "id_kind": "cpf",
    },
    "Tarefas": {
        "props": {p.nome: p for p in TAREFAS_PROPS},
        "nao_editaveis": TAREFAS_NAO_EDITAVEIS,
        "id_kind": "url",
    },
    "CatalogoTarefas": {
        "props": {p.nome: p for p in CATALOGO_PROPS},
        "nao_editaveis": CATALOGO_NAO_EDITAVEIS,
        "id_kind": "title",
    },
}


def get_prop(base: str, nome: str) -> PropSpec | None:
    """Retorna o PropSpec ou None se a propriedade não for editável/inexistente."""
    return SCHEMAS[base]["props"].get(nome)


def is_nao_editavel(base: str, nome: str) -> bool:
    """True se o campo está na blocklist de não-editáveis explícitos."""
    return nome in SCHEMAS[base]["nao_editaveis"]
