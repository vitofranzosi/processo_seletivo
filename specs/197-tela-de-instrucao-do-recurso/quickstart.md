# Quickstart: validar a tela de instrução do recurso

**Feature**: [spec.md](spec.md) · **Contrato**: [contracts/telas.md](contracts/telas.md)

Roteiro de validação para depois da implementação. Ele não descreve como implementar.

## Pré-requisitos

- O ambiente da gestão de pé, com `INTERFACE_SELETOR_IDENTIDADE=true` (sem ele, `/gestao/` devolve 503).
- Um banco com o cenário de treinamento do recurso, **C08**, carregado
  (`CENARIOS_DE_TREINAMENTO=true`, `carregar_cenarios_de_treinamento --cenario C08`, roteiro em
  `doc/cenarios-de-treinamento/`). Ele tem um recurso admitido **contra a publicação**, sem
  instrução, e uma presidência **sem** o papel de julgar.
- **Nenhum cenário de treinamento tem recurso admitido contra um Resultado eliminado com parecer.**
  O caminho da presidência que anexa o parecer (SC-3750) é conferido pelos testes
  (`test_tela_de_instrucao.py`, `test_minhas_atividades_papeis.py`), e não por este roteiro.

## 1. Sem o que o GPS saiba que falta, não há pendência (SC-3755, FR-9964, FR-9965)

1. Entre como a presidência do C08 (`treino.presidencia`), sem marcar papel nenhum.
2. Abra Minhas atividades. **Esperado:** nenhuma linha "Instruir", nem pendente nem impedida. O
   recurso contesta a publicação e não tem parecer a anexar.
3. Abra o Edital SIM08/2026. **Esperado:** a ação *Recursos a instruir*. Siga-a e abra o recurso.
   **Esperado:** a tela de instrução, com protocolo, objeto e situação; a frase de que não há parecer
   a instruir; a frase do que falta para anexar documento, **sem** dizer que o parecer continua
   instruível; **sem** a fundamentação; **sem** formulário; **sem** nada de admissibilidade ou
   decisão.

## 2. O Gestor vê a fundamentação e os documentos (US2, `Q-INS-1` A)

1. Entre como alguém com o papel Gestor e abra a tela de instrução do mesmo recurso, pela ação
   *Recursos a instruir* do Edital.
2. **Esperado:** a fundamentação e os documentos da inscrição ainda não anexados.
3. Anexe um documento, com uma razão. **Esperado:** *"Instrução registrada."*, o documento listado
   como anexado, e *"Não há mais o que anexar a este recurso."*.

## 3. A separação (SC-3751, SC-3752)

| Entre como | Abra | Esperado |
|---|---|---|
| só Julgador de recursos | a tela de instrução | 403, com a frase das bases da gestão da comissão |
| só presidência | a peça de quem julga | a recusa de hoje |
| presidência e Julgador | a peça de quem julga | o que foi instruído, e o link *"Instruir este recurso"*; nenhum formulário de instrução |

## 4. A trilha (SC-3753)

Abra a trilha de auditoria do Edital. **Esperado:** um registro *"Leitura do recurso para
instruir"* por abertura dos passos 1.3 e 2.1, com a base (presidência; gestão da comissão) e o
escopo (*sem a fundamentação*; *com a fundamentação; N documento(s)*). Nenhum registro traz o texto
da fundamentação, do parecer, da razão ou nome de arquivo.

## 5. O desfecho (FR-9957)

Julgue o recurso (como o Julgador) e volte à tela de instrução como a presidência. **Esperado:**
*"Este recurso já teve desfecho (com a decisão). Não se instrui mais."*, o que foi anexado continua
listado, nenhum formulário, nenhuma fundamentação, e nenhum registro novo de leitura.

## Suíte

```bash
cd backend && make lint check test-pg
```

Enquanto trabalha, rode só os diretórios que a mudança toca: `tests/interface/`,
`tests/integration/treinamento/` e os testes de varredura (`tests/test_gramatica_das_portas.py`,
`tests/test_citacoes_de_requisito.py`).
