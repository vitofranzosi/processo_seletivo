# Verificação da 265

Feita em 31/12/2026, contra a `main` em `73be408d3`.

## Os defeitos, gravados

Edital fictício de 120 inscrições, quatro listas e 40 vagas, pela tela, com o mesmo roteiro nos dois códigos.

| Momento | Antes | Depois |
|---|---|---|
| Listas classificadas; definir as vagas em lote | 4 a praticar; 20 vagas reservadas passam à ampla | 1 a praticar, a ampla; 3 impedidas, com a razão |
| Lista PCD com 2 inscrições à espera da prova | gravada sem ninguém | recusada, com a Etapa que falta |
| Empate na última vaga, com as listas já apuradas | o Centro perde "O que fazer agora"; a reservada responde erro interno | o Centro continua, com o empate como impedimento |

## Testes

`tests/integration/ocupacao/test_atos_antes_da_hora.py`. Da primeira versão, com 18 casos, 13 falham no código anterior, e passam os 5 que guardam os fluxos preservados: a vaga ocupada, o Edital sem Etapa seguinte, a reversão que não é pelo saldo, a lista de eliminados e a classificação parcial. A revisão acrescentou os demais.

## Revisão independente

Uma passada, com testes descartáveis, achou nove problemas comprovados na primeira versão, todos corrigidos e com teste: o recurso contra Etapa que o marco não lê (a verificação depois da classificação) não segurava a vaga; o sorteio desatualizado e o habilitado por recurso fora dele, também não; a reavaliação determinada não segurava a lista vazia; corrigir uma convocação já feita passou a ser recusado com o empate; o empate da ampla dava respostas erradas na reservada, e a travava sem razão; o lote cedia duas vagas anunciando uma; e o inventário não via o recurso pendente.

A segunda passada, só sobre as correções, achou mais quatro, também corrigidos e com teste: o Centro voltava a cair quando o empate era só entre pessoas sem reserva; a destinação da vaga, no mesmo empate, mandava apurar de novo sem que isso resolvesse; o Centro oferecia a ocupação que o caso de CPF pendente recusa; e, com a relação nova congelada, a recusa pedia resultado quando faltava sortear.

Depois das duas passadas, o usuário mandou o recurso sem decisão segurar também a lista vazia. Os testes cobrem a operação individual, o lote, a conferência e o Centro; o recurso inadmitido, o indeferido, o deferido, o de outra lista, o que não alcança a Etapa que eliminou, e o interposto contra a publicação.

Uma terceira passada, só sobre esse complemento, achou que o recurso **deferido** soltava a lista cedo demais: o corte anterior ainda não tinha lido a pessoa que voltou, a lista saía vazia e a vaga passava à ampla. Corrigido e com teste, junto de um recurso que segurava sem poder mudar a lista e de uma omissão do inventário.

A quarta passada, pedida pelo usuário, percorreu o recurso deferido, a nota alterada, os recursos simultâneos, a eliminação em mais de uma Etapa e a coerência entre comando, lote, conferência e Centro. Nos marcos por pontuação, tudo certo. Achou que, com o marco anterior por sorteio, o recurso deferido ainda liberava a vaga: o corte de sorteio não fica desatualizado quando alguém volta. Corrigido e com teste. No mesmo conserto apareceram dois vizinhos, também com teste: a lista da ampla não tinha a proteção, e a modalidade declarada como a ampla podia esperar por um corte que não existe.

A conferência desse conserto achou a nota que chega depois do corte, sem recurso nenhum, e quem perdeu a reserva prendendo a ampla. Ficou claro que cada passada acrescentava um motivo à mesma pergunta. As condições soltas deram lugar a uma regra (D-008 da pesquisa), que fechou também um bloqueio sem saída que ninguém tinha visto: quem o corte deixa de fora de uma Etapa nunca tem nota nas seguintes, e seguraria a vaga para sempre. Oito dos testes novos falham no código imediatamente anterior.

A revisão da regra única achou três buracos nela, também corrigidos e com teste: a cotista que ainda podia avançar pela ampla; o marco final por sorteio, que não a consultava e errava nos dois sentidos; e a definitiva que deixou de conferir, que derrubava o Centro.

A conferência final rodou o mesmo roteiro nos dois códigos, em 330 certames comuns: 18 formas de classificação, as três respostas sobre reversão, com e sem recurso. Nenhum respondeu diferente da `main`. Nos casos difíceis, nenhuma vaga foi cedida e ninguém ficou preso.

**O que fica registrado, igual na `main`:** o ato de destinar não vê o recurso de quem parou numa classificação anterior (vai para a `268`); e, com a verificação da reserva depois de um corte, quem ficou além dele não pode ser verificado, e a classificação final do Perfil inteiro é recusada.

## O Centro, antes e depois

Nos 34 Editais de treinamento, nenhuma célula do andamento mudou de situação ou de razão. A medida é de antes da regra única; depois dela, a comparação foi a dos 330 certames.

**Testes que fixavam o comportamento antigo**, e mudaram com a regra:

- `test_espera_pela_verificacao.py`: dois casos em que a vaga cedia com gente à espera da Etapa seguinte.
- `test_reversao.py` e `test_ocupacao.py`: o certame de sorteio cedia a vaga sem corte e com cotista classificado. Passou a ter corte, e o cotista ocupa pela ampla.
- `test_previa_por_recorte_equivale_ao_oficial.py`: esperava a recusa "crua" do empate em toda reservada. Agora só a que tem gente no empate é recusada, e pelo nome.

## A suíte

O CI do PR roda a suíte inteira sobre o commit final.

## Registros anteriores

Os bancos desta máquina são todos fictícios. O comando foi conferido sobre os registros gravados na reprodução, e lista os quatro. **A homologação não foi consultada**: não há acesso a ela daqui.
