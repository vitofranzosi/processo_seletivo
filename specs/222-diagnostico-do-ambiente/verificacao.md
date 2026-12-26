# Verificação — 222

Medida em 24/12/2026, na branch `claude/gps-environment-diagnostics-1eda42`, no macOS da equipe,
contra o PostgreSQL 16 local, com banco próprio (`ps_222`).

**O que isto prova e o que não prova.** Prova que o código faz o que a spec pede, numa máquina de
desenvolvimento. **Não prova nada na infraestrutura real do Ifes**: nenhum script de
`implantacao/` rodou num servidor, e o correio, o diretório e o proxy dos testes são falsos e
locais. Isso é dos roteiros C e D do quickstart, que continuam pendentes.

## Controles obrigatórios

| Controle | Resultado |
|---|---|
| `ruff check .` e `ruff format --check .` | verdes |
| `manage.py check` | sem apontamento |
| `makemigrations --check --dry-run` | sem migration pendente |
| Suíte inteira, 4 workers, `worksteal`, `DB_NAME=ps_222` | **28 555 passando, 62 pulados e 1 falha**, em 872 s |
| A falha | `tests/integration/test_observabilidade.py::test_operational_endpoints_stay_outside_the_business_contract`: o guardião da raiz, que lista os endereços operacionais, não conhecia o `/diagnostico`. É a decisão 010 da pesquisa passando por onde o guardião manda que ela passe; a lista foi atualizada, com a razão |
| Depois da correção e da revisão de código | os testes da feature e os guardiões que leem `specs/`, o `README` e o manual: **2 359 passando**, nenhuma falha, em 22 s |
| `bash -n` nos dez scripts de `implantacao/sbin/` | sem erro |
| `shellcheck` | **não rodou**: não está instalado nesta máquina. Roda no job de lint do CI |

**A suíte inteira não foi repetida depois das correções da revisão de código.** O que mudou depois
dela foram quatro módulos de `diagnostico/`, os testes deles e a lista do guardião da raiz, e esses
foram rodados. O CI roda a suíte inteira.

Os 62 pulados não foram conferidos um a um contra os números do `AGENTS.md`. Esta feature não
acrescenta pulado contra PostgreSQL: os casos dela só pulam fora do PostgreSQL ou rodando como
root.

## Quickstart A — na máquina de desenvolvimento

No banco `ps_diag_1eda42`, preparado pelos três passos, com o papel de runtime.

```
$ manage.py diagnosticar_ambiente --completo        → saída 1
VEREDITO: NÃO COMPROVADO
  3 verificações críticas não configuradas · 5 verificações críticas não verificadas
```

Como o roteiro previa: o correio de desenvolvimento não entrega ("não configurado"), as quatro
evidências e as rotinas estão sem registro ("não verificado"), e banco, estrutura, gravação de
arquivos e composição de documentos estão operacionais, com **98 de 98 tabelas sem alteração nem
exclusão e 98 de 98 com gatilho ativo**.

```
$ manage.py despachar_avisos
Despacho de avisos: 0 tentativa(s) em 0 aviso(s).
$ manage.py diagnosticar_ambiente | grep -A2 "Despacho dos avisos"
  [operacional]    Despacho dos avisos (crítica)
                   Última execução bem-sucedida há 0 segundos. Atenção a
                   partir de 5 minutos; falha a partir de 15 minutos.
```

É a `L-01` da auditoria fechada: o despacho com a fila vazia deixa rastro.

## Quickstart B — o cenário da auditoria

As mesmas settings de produção fictícias da auditoria de 24/12/2026, com o correio e o diretório
apontando para nomes que não resolvem. **Na auditoria, o pré-voo dizia "no issues" e a prontidão
dizia `ready`.**

```
$ manage.py diagnosticar_ambiente                   → saída 2
VEREDITO: COMPROMETIDO
  2 verificações críticas em falha
  [falha]  Correio: conexão e conta (crítica)
           Não conectou a smtp.exemplo.test:587: o nome do servidor não foi encontrado (gaierror).
  [falha]  Diretório institucional (crítica)
           0 de 1 endereços aprovados; endereço 1: falha em tls (indisponivel).
$ GET /diagnostico                                  → 503
{"veredito":"comprometido","idade_segundos":0}
```

## O que os testes exercitaram

- **Nenhum envio real e nenhum servidor real.** O correio é um servidor SMTP falso, local e de vida
  curta, que anota o que ouviu: `AUTH` e `QUIT`, e nunca `MAIL`, `RCPT` nem `DATA`.
- **Isolamento** (`SC-6002`): cem execuções completas, com uma inscrição e um documento reais do
  cenário da suíte; a contagem e o resumo de todas as tabelas que não são do diagnóstico, e a
  árvore da raiz dos documentos, idênticas às de antes.
- **Sentinelas** (`SC-6003`): senha do correio, chave da aplicação, credencial do assistente, senha e
  conta técnica do diretório, CPF, e-mail de pedido de código e login de quem registrou um ensaio,
  plantados. Zero ocorrência na saída legível, na estruturada, nos dois registros e nos logs, com o
  ambiente bom e com o ambiente quebrado.
- **As duas camadas da proteção** (`FR-12419`), pelo papel de runtime da suíte, inclusive com um
  gatilho desabilitado.
- **A evidência gravada pelos scripts do servidor** é lida pela aplicação sem recusa: o contrato
  entre `implantacao/` e a app, dos dois lados.
- **Desempenho** (`SC-6005`): com dez mil documentos registrados, a contínua e a completa cabem nos
  limites, e a completa lê duzentos.

## O que a implementação achou, e a spec não previa

- **A mensagem de uma exceção vaza segredo pelo log.** O primeiro teste de sentinela achou a senha
  plantada na pilha que o `logger.exception` escreve. Nenhum log do app o usa: registra-se a classe
  e o lugar do erro (`domain/erro.py`).
- **O guardião de dependência recusou o meu próprio comando de limpeza**, que importava o modelo do
  diagnóstico. A exclusão das execuções antigas foi para `diagnostico.rotinas`.
- **Os códigos `1` e `2` colidem com os do interpretador.** Duas defesas, no comando e no
  `ps-verificar`, descritas em `contracts/saidas.md`.
- **A suíte conecta como superusuário**, e a verificação dos registros imutáveis dá falha fora de
  `como_producao()`. É o comportamento certo, e está no `AGENTS.md`.

## A revisão de código

Feita em 24/12/2026, sobre o diff inteiro, em duas passadas. Cinco achados de correção, todos
corrigidos e com teste:

1. a falha constatada depois do tempo-limite virava "não verificado" — a `FR-12411` foi revisada;
2. um erro de banco numa verificação abortava a transação de quem chamou;
3. o terceiro pedido da amostra de integridade na mesma hora relia os arquivos;
4. a condição do sorteio carregava o conteúdo de todo Edital publicado;
5. a evidência do correio dizia "autenticou" mesmo sem conta declarada.

Um de segurança, **não aplicado**: o `/diagnostico` não tem defesa própria se o proxy não o
restringir. A resposta é só o veredito e a idade, por desenho, e a restrição é conferida no passo 8
do quickstart C.

## Estado

**Implementada, com validação operacional pendente.**

## Pendente

- **Quickstart C** (`SC-6008`, `SC-6009`): um servidor de homologação, com quem implanta, seguindo
  só o manual. É a primeira vez que os scripts de `implantacao/` rodam fora do papel.
- **Quickstart D** (`SC-6004` em servidor): as oito quedas provocadas.
- **A dependência das capacidades** (T098): a tabela 3 de `contracts/verificacoes.md`, revisada por
  quem conhece a operação. A implementação seguiu a proposta.
- **A instrução de construir a release com o grupo do assistente** conflita com o `ps-ativar`
  reinstalar os scripts a cada ativação. É o achado
  [`achado-release-sem-o-grupo-do-assistente.md`](../../doc/achado-release-sem-o-grupo-do-assistente.md),
  que ganhou um adendo datado; a decisão é do usuário.
