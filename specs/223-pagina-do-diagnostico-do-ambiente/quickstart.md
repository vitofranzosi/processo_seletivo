# Quickstart: Diagnóstico do ambiente — a página do Administrador institucional

Quatro roteiros. O **A** é a suíte. O **B** é a demonstração local, que qualquer pessoa repete. O
**C** depende de um servidor de homologação e de pessoas, e é a parte que nenhum teste automático
fecha. O **D** é o passo de implantação.

**A ressalva do parecer de 24/12/2026 vale aqui:** nada foi comprovado na infraestrutura real do
Ifes. O roteiro C é onde isso acontece.

**Pré-requisito:** a `222` implementada. Sem ela, não há leitura consolidada para mostrar.

---

## A — A suíte

```bash
cd backend && make lint check
make test-pg DB_NAME=ps_223
```

Durante a implementação, só o que a feature toca: `tests/authorization/test_diagnosticar_ambiente.py`,
`tests/interface/test_diagnostico_do_ambiente*.py`, `tests/integration/diagnostico/`,
`tests/test_situacoes_de_mensagem.py`, `tests/test_diagnostico_e_ponta.py` e `tests/pdfa/`.

O que a suíte prova, e onde olhar se falhar:

| O quê | Critério |
|---|---|
| Abrir a página cem vezes não executa, não envia e não grava | SC-6101 |
| A página e o relatório mostram o veredito e as capacidades do comando, na tabela de casos da `222` | SC-6102 |
| Os valores-sentinela não aparecem em tela, relatório, mensagem, trilha nem log | SC-6103 |
| A mensagem vai só ao e-mail de quem pediu, com a requisição adulterada; a quarta é recusada | SC-6104 |
| A matriz de papéis contra as rotas, com e sem demonstração | SC-6105 |
| O relatório confere com a página, e é determinístico | SC-6106 |
| Cada gesto tem exatamente um evento na trilha | SC-6109 |
| O correio que conecta e recusa a mensagem: degraus um e dois operacionais, três em falha | SC-6110 |

A conferência de PDF/A do relatório roda no CI, com o lote dos demais documentos. Localmente, o
módulo do lote pula sem a pasta dos exemplares.

A jornada no navegador, a 1440 px e a 375 px, pede o grupo `navegador` e cobre o `SC-6107`.

## B — A demonstração local

O ambiente é o de homologação funcional da `110`: configurações de desenvolvimento, o seletor de
identidade **desligado**, e o provedor de homologação. Com o seletor ligado, a página recusa: é o
comportamento certo, e é o primeiro passo do roteiro.

```bash
cd backend && make preparar DB_NAME=ps_223_demo POSTGRES_DB=ps_223_demo
```

1. **A demonstração é recusada.** Com o seletor ligado, entre como Administrador institucional e
   abra `/gestao/administracao-do-ambiente`. O esperado é a recusa que diz que a página é da entrada
   institucional. O item não está na barra.
2. **A primeira abertura.** Com o seletor desligado, entre como o Administrador institucional do
   ambiente. Abra "Diagnóstico do ambiente", na barra, depois de "Assistente do Edital". O esperado:
   "Prontidão não comprovada", "Nenhuma verificação foi registrada", as oito capacidades "não
   comprovadas", e o aviso de que o ambiente não é de produção.
3. **Verificar tudo agora.** Peça. Em até meio minuto a página volta com o resultado, o instante e o
   seu nome. Num banco novo, sem servidor de correio, o esperado é o do roteiro A da `222`: a
   configuração do correio "não configurado", as evidências da infraestrutura "não verificado", e o
   banco, a estrutura, os registros imutáveis, a gravação de arquivos e a composição de documentos
   operacionais.
4. **O intervalo.** Peça de novo. Nada executa, e a página diz a partir de que hora o pedido pode
   ser repetido.
5. **Uma capacidade comprometida.** Pare o servidor de correio de teste e rode a verificação
   contínua à mão, com o comando da `222`: fora do servidor, ninguém a repete por você. Abra a
   página. O cartão "Inscrição de candidatos" leva à linha da conexão do correio, que diz o que
   depende, o que fazer e quem responde.
6. **A mensagem de teste.** Com o coletor de correio do ambiente containerizado no ar, abra
   "Enviar mensagem de teste". Confira o destinatário, sem campo para digitar. Envie. Leia a
   mensagem no coletor: sem link, com a referência que a página mostra. Volte e informe "Chegou à
   caixa de entrada". Os degraus três e quatro ficam operacionais.
7. **O limite.** Envie mais duas. A quarta é recusada, com a hora da próxima.
8. **O relatório.** Baixe. Confira o veredito e as capacidades contra a tela, o identificador da
   emissão no pé, e que nenhuma senha aparece. Na trilha de auditoria, o evento tem o mesmo
   identificador e o resumo do arquivo: `sha256sum` do arquivo baixado confere.
9. **O histórico.** No fim da página: a verificação completa, a mudança de veredito da contínua, as
   mensagens e o recebimento, com o seu nome.
10. **A 375 px.** Estreite a janela. A página não rola na horizontal; as tabelas rolam na caixa.

Registre uma captura de cada passo, a 1440 px e a 375 px nos passos 2, 5, 6 e 10.

**Cookies entre portas.** O navegador não separa os cookies de `localhost` por porta. Use uma janela
anônima para a segunda identidade.

## C — Em homologação, com quem exerce o papel

**Quem:** a pessoa que exercerá o papel Administrador institucional, e uma pessoa da infraestrutura
ao telefone. **Onde:** o servidor de homologação, com a mesma release que irá a produção, depois do
roteiro C da `222`.

1. **A leitura, sem ajuda.** A pessoa abre a página e diz, em voz alta, se o ambiente está pronto, o
   que impede e a quem pedir. É o `SC-6100`: menos de um minuto, sem terminal. Registrar onde ela
   hesitou.
2. **A mesma leitura dos dois lados.** A infraestrutura roda o comando da `222`; a pessoa lê a
   página. O veredito, as capacidades e a ordem dos grupos são os mesmos.
3. **A verificação completa**, pedida pela página. Registrar quanto demorou (`SC-6108`).
4. **A mensagem de teste, no correio real.** Enviar, achar na caixa institucional, informar o
   recebimento. **Registrar onde ela chegou**: se foi ao lixo eletrônico, é achado para o setor de
   correio antes da entrada em produção.
5. **O quinto degrau.** Com uma caixa externa autorizada, uma pessoa entra pelo portal, como
   candidata, sem inscrição e sem Edital fictício. Na hora seguinte, o quinto degrau mostra um
   pedido, um aceito e uma entrada concluída. É a validação das comunicações do checklist de entrada
   em produção.
6. **O relatório**, gerado nessa mesma hora, para que traga o quinto degrau com evidência. Anexar ao
   checklist, com o identificador da emissão.
7. **A recusa.** Uma pessoa com papel de unidade tenta o endereço. Não vê nada.

O resultado fica em `verificacao.md`, com data, quem fez e as capturas. **Este roteiro não fecha
com o merge.**

## D — Antes do deploy em cada ambiente instalado

É o passo zero da migração da `110`, repetido pela `170` e pela `188`.

1. Liste os vínculos vigentes do papel Administrador institucional.
2. Se houver algum, o usuário autoriza expressamente que essas pessoas passem a ver o diagnóstico
   do ambiente, a pedir a verificação, a enviar a mensagem de teste e a gerar o relatório — ou a
   implantação retira o papel antes do deploy (`FR-12501`).
3. Registre a autorização, com a data e os nomes, no registro de implantação do ambiente.
4. Rode a migração e confira a linha de provisionamento: o `M` **não muda** com esta feature, e o
   `N` não é zero.
5. Depois da ativação: o roteiro de pós-implantação do manual manda abrir a página, pedir a
   verificação completa, enviar a mensagem de teste e informar o recebimento.
