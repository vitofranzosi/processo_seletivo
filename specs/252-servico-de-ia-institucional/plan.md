# Plano: O serviço de IA institucional (252)

| PR | Traz | Migration |
|---|---|---|
| **1a** | O app `ia` sem tabela: transporte que recusa redirecionamento, destino autorizado, adaptador do LiteLLM, contadores de tokens; os adaptadores existentes sobre o mesmo transporte; tokenizers na release | não |
| **1b** | Cofre, configuração, conferência, suspensão e a página | `ia/0001`; `M` vai a 104 |
| **1c** | A verificação do diagnóstico, a limpeza e os limites editáveis | não |

A conferência entrou na 1b, e não na 1c como no estudo: a FR-15618 não deixa configuração valer sem ela.

## Onde

| Parte | Caminho (em `backend/processo_seletivo/`) |
|---|---|
| Pedido HTTP, falhas e destino | `ia/infrastructure/transporte.py`, `ia/domain/falhas.py`, `ia/domain/destino.py` |
| LiteLLM | `ia/infrastructure/litellm.py` |
| Contagem | `ia/infrastructure/contagem.py`, `ia/dados/tokenizers/` |
| Cofre | `ia/infrastructure/cofre.py` |
| Serviço vigente e suspensão | `ia/application/servico.py` |
| Conferência | `ia/application/conferencia.py`, `ia/domain/prova.py` |
| Atos | `ia/application/configuracao.py` |
| Páginas | `interface/servico_de_ia.py` |
| Consumidor | `duvidas/infrastructure/inferencia/`, que continua a porta do assistente |

## Decisões

### D-001 — Um app pequeno, e a porta do assistente no lugar

`duvidas.infrastructure.inferencia.conversar` continua sendo o que a `perguntar` chama. Ela passa a perguntar ao app `ia` qual é o serviço. A conferência da resposta, as fontes e as instruções não mudam.

### D-002 — Fernet, com o endereço dentro do que se cifra

`cryptography` é a única dependência nova: o Python não traz cifra simétrica. `MultiFernet` dá a rotação da chave de cifra em uma linha a mais no arquivo. A origem vai dentro do texto cifrado, e decifrar para
outra origem é recusado (FR-15614).

### D-003 — A chave de cifra nasce na subida

No contêiner, o `entrypoint` a cria num volume próprio. Na VM, o `ps-ativar` a cria em `/etc/processoseletivo/ia.chave`, do usuário da aplicação, 0400. Ninguém digita nada. Fora do backup do banco, vai ao cofre com os outros segredos;
perdida, basta recadastrar a chave de API.

### D-004 — A suspensão é da configuração

Uma linha de estado por configuração guarda a suspensão e a última falha. Configuração nova nasce sem ela, e por isso conferir de novo retoma, sem ato de "retomar".

### D-005 — A conferência avança por htmx, um pedido por item

O servidor do GPS desiste em 120 segundos, e seis provas em sequência passariam disso. O htmx já é da gestão; sem script, o mesmo botão avança.
