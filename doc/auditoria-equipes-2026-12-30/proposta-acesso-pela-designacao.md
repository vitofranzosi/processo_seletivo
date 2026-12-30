# Proposta: a designação dá o acesso

30/12/2026. **Só proposta. Nada foi implementado, e a implementação espera a sua aprovação.**

## Resposta curta

Dá para fazer, e recomendo. Hoje a pessoa precisa de duas coisas para trabalhar: estar na comissão **e** ter um papel na unidade. A proposta é que a comissão baste, enquanto ela durar. O acesso derivado não carrega nenhuma permissão além do que a comissão já dá.

A perda real é uma: some o botão único que tira alguém de tudo naquela unidade. Há substituto, na seção 3.

## 1. Por que existe o segundo filtro

Na `106`, a pessoa só vira alguém no GPS (um *ator*) se tiver papel na unidade. O papel "Integrante da unidade", sem permissão nenhuma, foi criado para o avaliador não ficar de fora.

Procurei a motivação nos registros. Há duas, e uma é consequência do desenho:

| Motivo | Onde está | Ainda vale? |
|---|---|---|
| **Técnico.** Sem papel não há unidade ativa, e sem unidade não há ator | `106`, D-004 e D-006 da pesquisa | Resolve-se: a comissão também sabe a unidade, pelo Processo |
| **De segurança.** Quem perde o acesso à unidade para de alcançar toda comissão dela, na hora | `106`, FR-3018, com teste próprio | **Sim.** É a garantia a repor |

Não achei registro de que a intenção fosse uma segunda pessoa conferir cada designação. O estudo de identidade de 30/10 trata a comissão como vínculo próprio e não pede esse aval.

## 2. O que muda

> A pessoa institucional tem acesso à unidade enquanto tiver papel nela **ou** integrar a comissão ativa de um Processo dela que não esteja encerrado nem cancelado.

| Situação | Hoje | Com a proposta |
|---|---|---|
| Designada presidente | "Sem acesso", até alguém conceder um papel | entra e conduz aquele Processo |
| Designada avaliadora | igual | entra e vê as avaliações dela |
| Em dois Processos | um papel vale para os dois | cada comissão vale por si; sair de uma não tira a outra |
| Em Processos de duas unidades | dois papéis, um por unidade | duas unidades no seletor da barra, sem misturar permissões |
| Removida da única comissão | continua entrando na unidade, sem nada a fazer | perde o acesso na ação seguinte |
| Processo encerrado | continua entrando | perde o acesso que vinha dele |
| Nenhuma atribuição nem papel | sem acesso | sem acesso |

**O que a pessoa enxerga:** o mesmo que o Integrante de hoje, ou seja, os Processos publicados da unidade, "Minhas atividades" e o que a comissão lhe atribui. Rascunhos seguem fechados, salvo a existência dos Editais do próprio Processo (112).

**O que não muda:**
- Publicador, Julgador de recursos, Formalização, Elaborador e os demais papéis continuam concedidos em Acessos.
- Receber a formalização continua exigindo o papel e a designação, porque ali há documento pessoal.
- Quem nunca entrou no GPS continua precisando entrar uma vez antes de ser incluído (`248`).
- Os impedimentos são de cada ato, e continuam iguais: quem avaliou não julga o recurso.

## 3. O que se perde, e como repor

| Garantia | Depois | Reposição |
|---|---|---|
| Tirar alguém da unidade com um gesto | Revogar o papel não alcança as comissões | A tela de Acessos lista também quem entra por comissão, com os Processos. Em urgência, a suspensão da pessoa (`107`) já corta tudo, em todas as unidades, na hora |
| Só a administração de acessos abre a porta | Gestor e presidência passam a abri-la, sem permissão nenhuma junto | A inclusão já vai à trilha, com quem incluiu e por qual base. A pessoa precisa ter conta institucional |
| Motivo escrito em cada acesso | Incluir na comissão não pede motivo | Não recomendo exigir: o próprio Processo é o motivo |

**Um risco a aceitar:** quem preside pode incluir pessoas, e portanto dar entrada a elas. O alcance é o da comissão daquele Processo.

## 4. Sessões, auditoria e autenticação

- **Sessão aberta.** O acesso já é recalculado a cada ação. A inclusão e a remoção valem na ação seguinte, sem sair e entrar.
- **Auditoria.** Nenhum registro novo é preciso. Convém a entrada dizer se foi por papel ou por comissão, para responder "por que esta pessoa entrou?".
- **Autenticação.** Não muda. Senha, provedor e prazos de sessão são os mesmos.

## 5. Alternativas

| | Como | Por que não, ou por que sim |
|---|---|---|
| Ficar como está | a `248` mostra quem não entra e quem resolve | Funciona, mas com 42 pessoas são 210 cliques de outra pessoa |
| Conceder o papel sozinho, ao incluir | o GPS grava o "Integrante da unidade" | O papel sobra quando a pessoa sai, e retirá-lo exige saber se outra comissão ainda precisa dele |
| **Derivar da comissão** | o acesso é lido, e não gravado | Começa e termina junto com a designação. **Recomendada** |

## 6. Tamanho e risco técnico

- Dois pontos de leitura: a resolução do ator (`interface/identidade.py`) e a lista de unidades da pessoa.
- Uma consulta a mais por ação de quem usa a gestão, e um índice novo para ela: uma migration, sem mexer em dado.
- Emendas na FR-3018 e na FR-3019 da `106`. Ao menos um teste muda de propósito: o que prova que a presidência não alcança quem perdeu o papel na unidade.
- O aviso "ainda sem acesso", da `248`, passa a aparecer só para quem não tem conta ou está suspenso.

## 7. O que preciso de você

1. **Aprovar a regra da seção 2.**
2. **O acesso termina quando o Processo encerra?** Recomendo sim. A alternativa é manter a leitura, para a pessoa rever o que fez.
3. **A suspensão basta como corte de urgência?** Ela é institucional, e não da unidade. Se a unidade precisar do corte dela, a lista em Acessos ganha o botão de retirar das comissões.
