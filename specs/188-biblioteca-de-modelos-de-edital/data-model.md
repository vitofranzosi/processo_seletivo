# Data Model — 188 Biblioteca institucional de Modelos de Edital

**Uma tabela nova, uma migration (`editais/0037`).** O conteúdo do modelo é o da versão publicada,
que já existe e é imutável.

## `ModeloDeEdital` (`editais_modelodeedital`)

| Campo | Tipo | Regra |
|---|---|---|
| `id` | UUID | chave |
| `nome` | texto (120) | obrigatório, aparado, único por `Lower(nome)` (FR-9001) |
| `finalidade` | texto (600) | obrigatório, aparado: "quando usar" |
| `categoria` | escolha | `ESTUDANTES`, `BOLSISTAS`, `TUTORES`, `PROFISSIONAIS`, `OUTRAS` (FR-9005, D-011) |
| `situacao` | escolha | `DISPONIVEL` ou `DESCONTINUADO` |
| `versao` | FK `VersaoConsolidada`, `PROTECT` | a versão-base. O Edital-base é `versao.edital` |
| `revision` | inteiro | começa em 1 e avança a cada alteração (FR-9011) |
| `criado_por`, `criado_em` | texto, instante | quem disponibilizou |
| `alterado_por`, `alterado_em` | texto, instante (nulos) | a última alteração |

**Restrições:**

- `uq_modelo_de_edital_nome`: único em `Lower("nome")`.
- `ck_modelo_de_edital_nome_nao_vazio`: `nome <> ''`.
- O gatilho `modelo_de_edital_nao_se_exclui` (`BEFORE DELETE`) recusa a exclusão.
- `delete()` levanta `TypeError`.

**Sem `institution_scope`:** o registro é da instituição (D-002).

### Ciclo de vida

```text
          disponibilizar
               │
               ▼
        ┌─ DISPONIVEL ─┐  editar, atualizar versão (mesmo Edital-base)
        │      ▲       │
descontinuar  reativar │
        ▼      │       │
        DESCONTINUADO ─┘  editar
```

**Oferecido** = `DISPONIVEL` e `versao.edital.status ∈ {PUBLICADO, ENCERRADO}`. É derivado, e não
gravado (D-010).

### Validações

| Regra | Onde |
|---|---|
| A versão é de Edital `PUBLICADO` ou `ENCERRADO` ao disponibilizar | aplicação |
| Atualizar a versão: a vigente do **mesmo** Edital, diferente da fixada | aplicação (D-009) |
| Revisão informada igual à atual | aplicação (`stale_revision`, 412) |
| Nome único | banco e aplicação (409 com mensagem) |
| Categoria na lista | aplicação |

## Leituras derivadas (sem persistência)

| Leitura | Fonte | Função |
|---|---|---|
| Características | `elevar(versao.content)` | `editais/domain/modelos.py: caracteristicas` |
| O que vem | idem | `resumo_do_conteudo` (o mesmo do `023`) |
| Itens a revisar | idem | `itens_a_revisar` |
| Síntese das Etapas | idem | `sintese_das_etapas` |
| Aplicações do modelo | `RegistroAuditoria(operation="APLICAR_MODELO_DE_EDITAL", detalhe__modelo=id)` | `aplicacoes_do_modelo` |

## Eventos de trilha

Ver `research.md`, T-011. O `detalhe` da aplicação:

```text
versao: 1
modelo: "<uuid>"
nome: "<nome do modelo no instante>"
versao_base: "<uuid da VersaoConsolidada>"
edital_base: {numero, ano, unidade}
revisar: [{categoria, rotulo}]        # categorias: vagas, datas, textos, contatos, anexos, fundamentos
```

Nenhum valor normativo vai no `detalhe`, só rótulos: o nome do Perfil, a descrição do Evento, o
título da seção. Os valores ficam no rascunho, que é a fonte (Princípio II).
