# Pesquisa e decisões: O serviço de IA institucional (252)

## D-001 — Um app pequeno, e a porta do assistente no lugar

`duvidas.infrastructure.inferencia.conversar` continua sendo o que a `perguntar` chama. Ela passa a perguntar ao app `ia` qual é o serviço. A conferência da resposta, as fontes e as instruções não mudam.

## D-002 — Fernet, com o endereço dentro do que se cifra

`cryptography` é a única dependência nova: o Python não traz cifra simétrica. `MultiFernet` dá a rotação da chave de cifra em uma linha a mais no arquivo. A origem vai dentro do texto cifrado, e decifrar para
outra origem é recusado (FR-15614).

## D-003 — A chave de cifra nasce na subida

No contêiner, o `entrypoint` a cria num volume próprio. Na VM, o `ps-ativar` a cria em `/etc/processoseletivo/ia.chave`, do usuário da aplicação, 0400. Ninguém digita nada. Fora do backup do banco, vai ao cofre com os outros segredos;
perdida, basta recadastrar a chave de API.

## D-004 — A suspensão é da configuração

Uma linha de estado por configuração guarda a suspensão e a última falha. Configuração nova nasce sem ela, e por isso conferir de novo retoma, sem ato de "retomar".

## D-005 — A conferência avança por htmx, um pedido por item

O servidor do GPS desiste em 120 segundos, e seis provas em sequência passariam disso. O htmx já é da gestão; sem script, o mesmo botão avança.

## D-006 — O que se sabe do LiteLLM, e de onde

Lido na documentação e no código público da 1.116.0, em 30/12/2026. Nada foi testado contra a instalação do Ifes.

- O campo `model` da resposta volta com o nome pedido, salvo quando houve substituto por outro grupo. Por isso a comparação de nome da `071` passaria sempre.
- `x-litellm-model-id` identifica o **cadastro** que respondeu. Os pesos podem mudar sem que ele mude: é a FR-15637.
- `disable_fallbacks`, `cache` e `no-log` vão no corpo do pedido. `no-log` pode ser ignorado por configuração global.
- Limite de gasto e limite de uso respondem 429; o que os separa é o tipo do erro.
- Uma chave comum consulta `/v1/models` e `/v1/model/info`, se as rotas dela não forem restritas.

## D-007 — A margem da estimativa

Medido com o tokenizer do Qwen: 0,319 token por byte no 01/2026, 0,302 no 91/2026, 0,306 no 92/2026 e 0,313 no texto da conferência. Quinze por cento cobrem com sobra a variação, de 4%. O teste a refaz.

## D-008 — A chave nova apaga a tentativa, e não a que está em uso

Uma chave digitada no primeiro passo se guarda cifrada, porque os outros dois precisam dela. Se a pessoa cancela, começa de novo ou some por um dia, ela é apagada.
