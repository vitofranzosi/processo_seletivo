# Contrato: telas e campos

Os wireframes do [parecer](../../../doc/parecer-localizacao-do-candidato-2026-12-22.md) valem como referência de
aparência. Onde divergem, **vale este contrato**: a escolha usa duas opções em vez de uma caixa, fica disponível
também com o Requerimento na inscrição, e a pergunta fica dentro de "Seus dados".

## 1. Composição, etapa Inscrição

```text
Município do candidato
Solicitar município e estado de residência do candidato?
(•) Não    ( ) Sim
Permite conhecer a distribuição geográfica dos inscritos. Não muda a classificação.
▸ Como preencher este campo
```

- Campo `solicita-municipio`, valores `nao` e `sim`. Âncora `#inscricao-municipio`.
- "Como preencher":
  - *Quando vale a pena*: "Quando a unidade quer saber de onde vem a procura, sobretudo em oferta presencial."
  - *O que o candidato responde*: "O estado e o município, que mora fora do Brasil ou que prefere não informar."
  - *E com o Requerimento na inscrição?*: "O candidato não responde duas vezes. O município vem do endereço do
    Requerimento."
  - *E se o Edital exige morar em um lugar?*: "Esta pergunta não confere isso. O comprovante se pede em
    Documentos exigidos."

## 2. Sua inscrição, em "Seus dados", depois do telefone

```text
Em qual estado você reside? *
[ Espírito Santo            v ]     Selecione · 27 estados · Moro fora do Brasil · Prefiro não informar
Em qual município? *
[ Serra                     v ]     Só os municípios do estado escolhido
Ajuda o Ifes a conhecer de onde vêm os inscritos. Não interfere na classificação.
```

- A frase de finalidade vem **antes** dos campos no código e na tela (FR-10936).
- Campos `residencia-estado` (sigla, `EXTERIOR` ou `NAO_INFORMADA`) e `residencia-municipio` (o nome).
- O município é um seletor com os municípios do estado: fechado com "Escolha o estado primeiro" e, enquanto a lista
  vem, com "Carregando os municípios…"; aberto, começa em "Selecione o município". Sem script ou sem a lista, é um
  campo de texto.
- Preenchido: "Preenchemos com o que você informou antes. Mude se for o caso."

| Situação | Mensagem |
|---|---|
| Município não encontrado | "Não encontramos esse município em Espírito Santo. Confira o nome ou o estado." |
| Estado sem município | "Informe o município." |
| Sem resposta, ao enviar | "Falta dizer em qual estado você reside. Se preferir, escolha “Prefiro não informar”." |

Código da recusa no envio: `residence_required`, 422.

## 3. Revisão da inscrição e detalhe na gestão

`Onde mora` → "Serra/ES", "Fora do Brasil" ou "Prefere não informar". Sem linha quando não foi perguntado.

## 4. Requerimento de Matrícula, grupo Endereço

- Município vindo de uma inscrição da pessoa: "Município e UF vieram da sua inscrição. Informe o CEP para completar."
- Requerimento na inscrição, com a escolha "Sim": "O município também ajuda o Ifes a conhecer de onde vêm os
  inscritos. Não interfere na classificação."

## 5. Relatório do Edital, depois de "Procura"

```text
Distribuição geográfica dos inscritos
Curso ou oferta [ Todos                v ] [Mostrar]
Município                       Inscrições   Do total
Serra/ES                               320        40%
Vitória/ES                             210        26%
Outras localidades                      35         4%
Prefere não informar                    15         2%
O que cada pessoa informou, sem conferência. Conta inscrições. "Outras localidades" reúne as que
têm menos de 5. Não diz como a pessoa soube do Edital.
```

- `GET …/editais/<id>/relatorio?oferta=<perfil>#titulo-distribuicao`.
- Com um curso escolhido: o nome dele e, se declarado, "Local da oferta: …".
- O percentual é inteiro, e pode não somar 100.

## 6. PDF do relatório

- No corpo, depois de "Procura": a tabela geral, com as 10 maiores localidades nomeadas. As demais entram em
  "Outras localidades", e a nota diz que ali também estão as de fora das 10 maiores.
- No anexo, com mais de um curso ou oferta: "Distribuição geográfica por curso ou oferta", um bloco por Perfil,
  com o nome, o local e a tabela, na mesma regra das 10. O Perfil omitido traz a frase do motivo.
