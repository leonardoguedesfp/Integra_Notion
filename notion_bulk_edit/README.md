# Notion Bulk Edit — Ricardo Passos Advocacia

Script Python para edição em massa de propriedades nas 4 bases do Notion do
escritório (Processos, Clientes, Tarefas e Catálogo de Tarefas) a partir de uma
planilha xlsx.

Cada linha da planilha = uma alteração atômica.

---

## 1. Pré-requisitos

- Python 3.11 ou superior
- Acesso ao workspace do Notion do escritório
- Permissão para criar uma integração interna

---

## 2. Criar a integração no Notion e pegar o token

1. Abra <https://www.notion.so/profile/integrations>.
2. Clique em **New integration** (Nova integração).
3. Dê um nome (ex.: `Bulk Edit RPADV`), escolha o workspace do escritório e
   o tipo **Internal**.
4. Em **Capabilities**, marque:
   - Read content
   - Update content
   - (não precisa de Insert content nem User information além do default)
5. Salve. Na aba **Secrets**, copie o **Internal Integration Secret**
   (começa com `secret_` ou `ntn_`).

---

## 3. Compartilhar os 4 databases com a integração

Para cada uma das 4 bases (Processos, Clientes, Tarefas, Catálogo de Tarefas):

1. Abra a base no Notion.
2. Clique em **...** no canto superior direito → **Add connections**.
3. Selecione a integração que você acabou de criar.

Sem esse passo a integração recebe `404` ao tentar ler/atualizar as páginas.

---

## 4. Instalação

Na raiz do repositório:

```bash
pip install -r notion_bulk_edit/requirements.txt
```

---

## 5. Configurar o `.env`

Copie o template e cole o token:

```bash
cp notion_bulk_edit/.env.example notion_bulk_edit/.env
```

Edite `notion_bulk_edit/.env`:

```
NOTION_TOKEN=secret_...   # cole o token aqui
NOTION_VERSION=2022-06-28
```

O arquivo `.env` está no `.gitignore` e **nunca** deve ser commitado.

---

## 6. CLI

Todos os comandos são executados a partir da raiz do repositório (a que contém
a pasta `notion_bulk_edit/`).

### Gerar a planilha-template

```bash
python -m notion_bulk_edit.gerar_template alteracoes.xlsx
```

Isso cria um arquivo `alteracoes.xlsx` com 4 abas (`⚖️ Processos`, `👥 Clientes`,
`🎯 Tarefas`, `📚 Catálogo de Tarefas`) e cabeçalhos prontos.

### Validar (dry-run — modo padrão)

```bash
python -m notion_bulk_edit.main alteracoes.xlsx
```

Não altera nada no Notion. Gera um log em `notion_bulk_edit/logs/` com sufixo
`_DRYRUN` mostrando o que seria feito e quais linhas têm problema.

### Aplicar de verdade

```bash
python -m notion_bulk_edit.main alteracoes.xlsx --apply
```

O script pede confirmação interativa antes de tocar no Notion. Cada alteração
é registrada no log com **valor antigo** e **valor novo**.

---

## 7. Estrutura da planilha

Cada aba tem 5 colunas, sempre na mesma ordem:

| # | Coluna | O que vai aqui |
|---|---|---|
| 1 | Identificador | CNJ (Processos), CPF (Clientes), URL da página (Tarefas), Título (Catálogo). Em qualquer aba, se a célula contiver `https://www.notion.so/...` o script extrai o page_id direto. |
| 2 | Propriedade | Nome **exato** da propriedade no Notion |
| 3 | Novo valor | Valor codificado conforme tabela abaixo |
| 4 | Usuário | `Déborah` ou `Leonardo` (quem está executando) |
| 5 | Justificativa | Texto livre, opcional |

A linha 1 é o cabeçalho. Linhas vazias são ignoradas.

---

## 8. Codificação dos valores (coluna 3)

| Tipo da propriedade | Como digitar | Exemplo |
|---|---|---|
| `text`, `url`, `email`, `phone_number` | string literal | `2ª Vara Cível de Brasília` |
| `number` | número (vírgula ou ponto) | `15` ou `1234,56` |
| `select` | nome **exato** da opção | `Trabalhista` |
| `multi_select` | opções separadas por `;` | `Horas extras; Anuênios; Indenização — I` |
| `checkbox` | `Sim` ou `Não` | `Sim` |
| `date` | `dd/mm/aaaa` | `15/03/2024` |
| `relation → Processos` | CNJ; múltiplos com `;` | `0000398-69.2021.5.10.0013` |
| `relation → Clientes` | CPF; múltiplos com `;` | `404.119.231-53; 332.068.050-15` |
| `relation → Catálogo` | Título; múltiplos com `;` | `Contestação trabalhista` |
| `people` | Nome do usuário; múltiplos com `;` | `Déborah; Leonardo` |
| **Limpar campo** | `<vazio>` | `<vazio>` |

Observações:

- Em selects/multi-selects, o vocabulário é **fechado**: o script não cria
  opção nova, ele dá erro.
- O em-dash `—` (caractere U+2014) em opções tipo `Indenização — I` precisa ser
  preservado exatamente — não é hífen comum.
- Em `people`, o nome é case/accent-insensitive: `deborah` casa com `Déborah`.
- Em CNJ/CPF, pontuação não importa (o script normaliza para só dígitos).

---

## 9. Exemplo de uso passo a passo

1. Gere o template: `python -m notion_bulk_edit.gerar_template alteracoes.xlsx`
2. Abra `alteracoes.xlsx` no Excel/LibreOffice/Google Sheets.
3. Preencha as linhas. Por exemplo, na aba `⚖️ Processos`:

| Identificador | Propriedade | Novo valor | Usuário | Justificativa |
|---|---|---|---|---|
| 0000398-69.2021.5.10.0013 | Vara | 13ª VT de Brasília | Déborah | atualização cadastral |
| 0000398-69.2021.5.10.0013 | Tipo de ação | Horas extras; Anuênios | Déborah | aditamento |
| 0000398-69.2021.5.10.0013 | Tema 955 — Sobrestado | Sim | Déborah | despacho de 12/03 |

4. Rode em dry-run: `python -m notion_bulk_edit.main alteracoes.xlsx`
5. Abra o log gerado em `notion_bulk_edit/logs/Log_*_DRYRUN.xlsx` e revise.
6. Quando estiver tudo OK, aplique: `python -m notion_bulk_edit.main alteracoes.xlsx --apply`
7. Confirme com `s` quando perguntado.
8. Confira o log final em `notion_bulk_edit/logs/Log_*.xlsx` — ele tem
   `Valor antigo` e `Valor novo` para cada alteração.

---

## 10. Como o script lida com erros

- **Token inválido**: para tudo com mensagem clara.
- **Linha com erro** (identificador não achado, propriedade não-editável,
  vocabulário inválido, formato de data errado, etc.): registra `ERRO: ...` no
  log e **continua** com a próxima linha. Nunca trava.
- **Erro da API do Notion** numa linha (404, 400, etc.): mesmo tratamento.
- **Rate limit**: o script já obedece 3 req/s e respeita `Retry-After` quando
  recebe 429.

No fim, imprime resumo: `97 OK, 3 ERRO — ver logs/Log_24.04.2026_15.32.10.xlsx`.

---

## 11. Estrutura interna (referência)

```
notion_bulk_edit/
├── config.py           # carrega .env e expõe IDs / usuários
├── schemas.py          # schema das 4 bases
├── notion_api.py       # wrapper REST do Notion
├── resolvers.py        # CNJ/CPF/Título/URL → page_id
├── encoders.py         # planilha → JSON da API + decoder p/ log
├── validators.py       # validações por linha
├── main.py             # entrypoint do CLI
├── gerar_template.py   # gera planilha-template
├── requirements.txt
├── .env.example
├── .gitignore
└── logs/               # logs xlsx (gerados a cada execução)
```
