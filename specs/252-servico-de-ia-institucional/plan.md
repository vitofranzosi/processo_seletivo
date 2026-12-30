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

As decisões estão em [research.md](research.md).
