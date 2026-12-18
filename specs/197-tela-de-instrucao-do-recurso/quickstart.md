# Quickstart: validar a tela de instrução do recurso

**Feature**: [spec.md](spec.md) · **Contrato**: [contracts/telas.md](contracts/telas.md)

Roteiro de validação para depois da implementação. Ele não descreve como implementar.

## Pré-requisitos

- O ambiente da gestão de pé, com `INTERFACE_SELETOR_IDENTIDADE=true` (sem ele, `/gestao/` devolve 503).
- Um banco com o cenário de treinamento do recurso, **C08**, carregado
  (`CENARIOS_DE_TREINAMENTO=true`, `carregar_cenario_de_treinamento`, roteiro em
  `doc/cenarios-de-treinamento/`). Ele tem um recurso admitido, sem instrução, e uma presidência
  **sem** o papel de julgar.

## 1. A presidência instrui sem julgar (SC-3750, SC-3755)

1. Entre como a presidência do C08, sem marcar papel nenhum.
2. Abra Minhas atividades. **Esperado:** "Instruir 1 recurso admitido" entre as pendentes, e não
   entre as impedidas.
3. Siga o link. **Esperado:** a tela de instrução daquele recurso, com protocolo, objeto e situação;
   *"Anexar o parecer atacado"*; no lugar dos documentos, a frase do que falta; **sem** a
   fundamentação; **sem** nada de admissibilidade ou decisão.
4. Marque o parecer, escreva uma razão e envie. **Esperado:** *"Instrução registrada."*, o parecer
   listado como anexado, com quando e por quem, e o parecer não oferecido de novo.
5. Abra o Centro do Edital. **Esperado:** a linha "Instruir" sumiu (o recurso já tem instrução).

## 2. O Gestor vê a fundamentação e os documentos (US2, `Q-INS-1` A)

1. Entre como alguém com o papel Gestor e abra a tela de instrução do mesmo recurso, pela lista
   *Recursos a instruir* do Edital.
2. **Esperado:** a fundamentação e os documentos da inscrição ainda não anexados.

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
