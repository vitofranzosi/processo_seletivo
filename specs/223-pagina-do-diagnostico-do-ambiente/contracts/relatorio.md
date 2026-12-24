# Contrato — o relatório do diagnóstico

O documento que acompanha o checklist de entrada em produção (FR-12551 a FR-12556).

## 1. A geração

`POST administracao-do-ambiente/relatorio`. Nesta ordem:

1. a permissão, o escopo e a recusa da demonstração, no caso de uso;
2. ler a leitura consolidada da `222` e o estado dos degraus três e quatro — a mesma leitura da
   página, **sem executar verificação** (FR-12554);
3. criar o identificador da emissão e fixar o instante;
4. compor o arquivo (D-010);
5. gravar o evento na trilha, com o identificador, o instante, o veredito e o resumo criptográfico
   do arquivo (FR-12555, D-011);
6. devolver o arquivo, como anexo.

**Nome do arquivo:** `diagnostico-do-ambiente-AAAAMMDD-HHMM.pdf`, na hora de Brasília.

**O arquivo não é guardado.** Pedir de novo gera outra emissão, com outro identificador.

## 2. O conteúdo, na ordem

| # | Bloco | O que traz |
|---|---|---|
| 1 | Abertura | o órgão; "Diagnóstico do ambiente"; a natureza: "Relatório técnico. Não é ato do certame." |
| 2 | Ficha | o sistema e o endereço público; o ambiente; a versão e a data de construção; o identificador da emissão; "gerado em", e por quem; o instante da última verificação contínua e o da última completa, com a origem |
| 3 | Veredito | o nome, e o que pesa, como na página; fora de produção, a frase de que não vale como prontidão de produção |
| 4 | Capacidades | os oito cartões, com a situação escrita; e a declaração da `FR-12451` da `222` |
| 5 | Fora do veredito | os degraus três e quatro, quando em falha; senão, a frase de que não entram no veredito |
| 6 | Verificações, por grupo | uma tabela por grupo, na ordem da página |
| 7 | Comunicação por e-mail | os cinco degraus, com a frase de que um não prova o seguinte |
| 8 | Infraestrutura | as quatro evidências, com o aviso de origem e quem responde |
| 9 | O que o diagnóstico não verifica | a lista da página |
| 10 | Pé de cada página | o identificador da emissão, o instante e a numeração |

**As colunas da tabela de verificações** (FR-12552): Verificação, com a criticidade; Situação;
Nível de evidência; O que foi verificado; Quando. Fora de "operacional" e de "não se aplica", a
linha seguinte traz o que depende, o que fazer e quem responde.

**O relatório não traz o histórico.** Ele é o estado de um instante.

## 3. O que nunca entra

| Coisa | Regra |
|---|---|
| Senha, credencial, chave, conteúdo de arquivo de segredo | só "presente" ou "ausente" (FR-12553, FR-12563) |
| Endereço de serviço | só servidor e porta |
| Nome de integrante da equipe | só o de quem gerou. Quem pediu a verificação e quem informou o recebimento constam como "pessoa" (`Q-PAG-4`) |
| Endereço de e-mail de pessoa | nenhum |
| Dado de candidato | nenhum. As verificações sobre pessoas trazem quantidades |

## 4. O que o relatório diz sobre si

- Na abertura: que é relatório técnico, e não ato do certame.
- Junto das capacidades: que a situação é evidência técnica, e não a certificação de um fluxo.
- Em cada resultado vencido: "não verificado", com a data do último resultado.
- No pé: o identificador da emissão, para conferir contra a trilha.

## 5. Conformidade

- O arquivo é PDF/A, com estrutura marcada, como o relatório do Edital e o consolidado (D-010).
- Ele entra no lote de conformidade como exemplar próprio, com um cenário que tenha as seis
  situações, uma capacidade em cada um dos quatro estados e os cinco degraus (FR-12556).
- A composição é determinística: a mesma leitura, o mesmo identificador e o mesmo instante dão os
  mesmos bytes.
- Um caractere sem grafia na fonte não pode impedir o relatório, que é mais necessário justamente
  quando o ambiente tem problema: o texto da evidência é normalizado antes de compor, e o que
  restar sem grafia é trocado por um marcador visível.
