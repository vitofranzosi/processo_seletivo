# Contrato: as mensagens e o comprovante

## O recibo da renúncia

- **A quem**: toda credencial da conta, uma mensagem para cada, depois do commit.
- **Assunto**: `Você renunciou à vaga — Edital ‹nº/ano›`
- **Corpo**, em texto e em HTML:

> Recebemos a confirmação da sua renúncia à vaga.
>
> Seleção: ‹processo e Edital›
> Curso: ‹Perfil›
> Protocolo da renúncia: ‹REN›
> Confirmada em: ‹data e hora›
>
> A renúncia é definitiva e vale para todas as listas desta inscrição. As suas outras inscrições não mudam. Ela
> espera o registro da comissão, e você não precisa fazer mais nada.
>
> Para baixar o comprovante, entre na Área do candidato: ‹endereço›
>
> Se não foi você, fale logo com o atendimento: ‹contato›

"Recebemos" se refere à confirmação feita no portal. O texto não diz que a comissão leu ou recebeu a renúncia.

## O aviso de renúncia sem efeito

- **A quem**: toda credencial da conta, depois do commit da decisão.
- **Assunto**: `A sua convocação voltou a valer — Edital ‹nº/ano›`
- **Corpo**: seleção, curso, protocolo da renúncia e data da decisão; "A comissão decidiu que a renúncia não tem efeito. A sua
  convocação voltou a valer. Entre na Área do candidato para ver o prazo e o motivo: ‹endereço›"; o contato.

Nenhuma das duas leva nome, CPF, documento, motivo ou link que autentique. Falha de envio: um registro por tentativa, com o
identificador da renúncia e sem endereço.

## A emenda à FR-084 da `010`

Na norma, de nove para **onze** situações; no código, de oito para **dez**, porque a da `156` ainda não tem código. São o recibo da renúncia à vaga e o aviso de renúncia sem efeito. As duas são da `208`. A redação de
hoje fica preservada. `tests/test_situacoes_de_mensagem.py` ganha os dois pares e a data da revisão, e as asserções
por posição (`[-1]`, `[-2]`) passam a procurar pelo módulo.

## O comprovante

- PDF/A-2 nível U, título "Comprovante de renúncia à vaga".
- Unidade, protocolo da renúncia, código de verificação e endereço da vitrine, como nos outros comprovantes.
- Campos: Processo Seletivo; Edital; Perfil de Vaga; Listas alcançadas; Candidato; Protocolo da inscrição; Convocação (chamada e
  lista); Renúncia confirmada em; Declaração.
- Frase final: "Esta renúncia é definitiva para a pessoa candidata. O registro pela comissão é ato posterior, e a situação atual
  está na Área do candidato."
- Lê só a renúncia e o conteúdo publicado citado por ela (D-017). Exemplar `renuncia` no lote do veraPDF.
