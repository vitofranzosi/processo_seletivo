# Verificação: Município do candidato

Feita em 22/12/2026, na branch `claude/gps-address-collection-config-18d4f4`, com um banco próprio (`ps_205_demo`:
`migrate`, `semear_unidades`, `seed_demo` e Editais montados pelas fixtures da suíte) e o `runserver` na porta 8205, no
painel do navegador do app.

## Roteiro do quickstart

| Percurso | Como | O que se viu |
|---|---|---|
| 1. Padrão | navegador e suíte | No Edital 76/2027, em elaboração, a etapa Inscrição traz "Não" marcado. O PDF e "Sua inscrição" sem a pergunta, pela suíte (`test_municipio_no_documento.py`, `test_residencia_no_portal.py`). |
| 2. Coleta | navegador | `ES` traz 78 sugestões. "Vila Vela" é recusado: "Não encontramos esse município em Espírito Santo. Confira o nome ou o estado.", com o foco na recusa e o digitado preservado. `serra` vira "Serra/ES" na revisão. |
| 3. As outras respostas | suíte, em navegador real | "Prefiro não informar" esconde o município e segue até o envio (`test_jornada_do_municipio.py`). "Moro fora do Brasil" e a falta de resposta, por teste sem navegador. |
| 4. Sem script | suíte | O servidor confere o mesmo campo sem o script (`test_residencia_no_portal.py`). Não foi percorrido à mão com o JavaScript desligado. |
| 5. Uma pergunta só | navegador e suíte | Segunda inscrição, em outro Edital: "Serra" preenchido, com "Preenchemos com o que você informou antes. Mude se for o caso." Edital com o Requerimento na inscrição: a pergunta não aparece em "Sua inscrição", e o Requerimento abre com Serra e ES, com o CEP e a rua em branco. O Requerimento na convocação e a mudança de endereço, pela suíte (`test_municipio_no_requerimento.py`). |
| 6. Leitura | navegador e PDF | Edital 21/2026, com 74 inscrições em dois Perfis. No todo: Vitória 33, Vila Velha 13, Serra 11, Cariacica 6, outras localidades 5, prefere não informar 6. No Técnico: Serra 11, Cariacica 6, outras 2, prefere não informar 3, que somam as 22 inscrições dele. O PDF traz a tabela geral na página 2 e a de cada curso no anexo I. |
| 7. Cópia | suíte | `test_municipio_no_reaproveitamento.py`. Não foi percorrida à mão. |
| 8. 375 px | suíte, em navegador real | Sem rolagem horizontal, e a pergunta acrescenta menos de 400 px. |

## Achado durante a verificação, corrigido

**O seletor do curso ocupava a largura inteira da página.** A regra comum dos campos da gestão vencia a da seção, e a
escolha ficava desligada do botão "Mostrar". Passou a ter a largura do conteúdo, na mesma linha do rótulo e do botão.

## Achado do code review, corrigido

**Com o município em branco ou errado, a modalidade escolhida não era guardada.** O seletor de modalidade se envia sozinho,
e esse envio passava pela conferência do município: a página voltava com a recusa, a modalidade nova na tela e a lista de
documentos da antiga. Agora ele guarda a modalidade e mantém o que a pessoa digitava; quem confere o município é "Revisar
inscrição". Coberto em `test_residencia_no_portal.py` e, em navegador real nas duas larguras, em
`test_jornada_do_municipio.py`.

## Revisão do usuário, atendida: o município virou lista

O percurso 2 acima foi feito com o campo de texto e sugestões, e nada na tela dizia que elas existiam. A pedido do
usuário, o município passou a ser um seletor só com os do estado escolhido (R-006, revista). O campo de texto ficou para
quando o script ou a lista não carregam, e é nele que a recusa de "Vila Vela" ainda acontece. Conferido em navegador
real, a 375 e a 1280 px (`test_jornada_do_municipio.py`): lista fechada sem estado, 78 municípios no ES, troca de
estado, página já respondida, lista fora do ar. Rodaram de novo o portal com a jornada (356 passaram), a interface
(7.203, 1 pulado) e os guardiões da raiz (2.529, 13 pulados), sem falha.

Percorrido também à mão, com o `runserver` e um banco próprio: Minas Gerais trouxe 853 municípios e o Espírito Santo, 78;
a modalidade escolhida antes do município foi guardada, com a lista de documentos dela; Serra saiu "Serra/ES" na revisão
e continuou escolhida ao voltar; a segunda inscrição abriu com Serra, a 375 px e sem rolagem horizontal; "Moro fora do
Brasil" escondeu o município e saiu "Fora do Brasil". Sem erro no console. O envio até o comprovante, só pelo teste.

## Diferença do planejado

- No PDF, a distribuição por curso é a letra **I** do anexo, no fim: no meio, ela deslocaria as letras das seções que já
  existem.
- O percentual que arredonda para zero sai como "menos de 1%".

## Pendentes, antes do primeiro Edital real com "Sim"

- [ ] **Encarregado de dados (T051):** finalidade, base legal e a regra de privacidade da D-006.
- [ ] **Teste com ao menos 5 pessoas do público (T052, SC-4707).**

## Suíte

Contra PostgreSQL, em 22/12/2026, em três fatias paralelas: **25.305 passaram, 32 pularam, 1 falha esperada (a primeira
dobra da 198) e 1 falhou**. A que falhou foi o censo dos degraus do esquema, que a feature muda de propósito
(`test_elevacao_de_versao.py`); foi atualizado e passa. Depois da suíte mudaram só esse censo e a largura do seletor, e
rodaram de novo a publicação, a interface, os contratos e os guardiões da raiz. Lint limpo.

Depois da correção do code review rodaram de novo o portal (347 passaram), as inscrições, os requerimentos e a jornada do
município (496), a interface (7.226, 1 pulado) e os guardiões da raiz (2.529, 13 pulados), sem falha.

Com a `main` trazida para a branch (`d3ae0b14`), a suíte inteira rodou de novo, em três fatias: **25.751 passaram, 31
pularam e 1 falha esperada (a da 198)**.
