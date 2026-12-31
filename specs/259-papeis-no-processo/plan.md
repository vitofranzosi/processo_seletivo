# Implementation Plan: Papéis na unidade ou num Processo só

**Input**: [spec.md](spec.md)

Uma coluna, um gatilho, nenhuma tabela e nenhuma permissão nova.

| Parte | Onde |
|---|---|
| `Vinculo.processo`, vazio ou preenchido, e o gatilho da unidade | `seguranca/models.py`, `seguranca/migrations/0005_papel_no_processo.py` |
| `vigentes()` só da unidade; `nos_processos()` e `em_vigor()`; conceder e alterar com `processo` | `seguranca/application/acessos.py` |
| O ator diante de um Processo: `no`, `na_unidade`, `em_algum`, `processos_em_que` | `seguranca/domain.py` |
| O comando diz o objeto, e a autorização confere o Processo dele | `seguranca/application/authorization.py`, `objeto.py` |
| A leitura do não publicado reconhece o papel no Processo | `publicacoes/application/leitura_do_nao_publicado.py` |
| As telas de acesso, com a escolha por busca | `interface/acessos.py` |
| O bloco Papéis | `interface/equipe.py` |

## Entregas

1. O mecanismo e o Elaborador.
2. Homologador e Publicador.
3. Julgador de recursos, depois da `256`.

Ligar um papel é convertê-lo comando a comando e pô-lo em `PAPEIS_NO_PROCESSO`. O teste acha os comandos do papel no código, e reprova enquanto um não disser o objeto.

As decisões estão em [research.md](research.md).
