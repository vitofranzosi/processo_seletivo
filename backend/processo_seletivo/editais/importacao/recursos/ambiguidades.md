# Casos difíceis — como escrevê-los

| O edital diz | Errado | Certo |
|---|---|---|
| "Período de inscrições: 01/03 a 10/03/2027" | `"hora": "00:00"` e `"23:59"` | `"hora": {"estado": "ausente"}` nos dois; quem importa decide |
| "31/12/2026 a 13/01/2026" | corrigir um dos anos | escrever o que está lá + pendência `divergencia_na_fonte` |
| Quadro: 20 vagas; texto: 25 vagas | escolher um | `{"estado": "incerto", "motivo": ..., "evidencias": [duas origens]}` |
| "f) alistamento militar (para todos os candidatos)", e o texto restringe a homens | `obrigatorio: true` sem condição | `condicao` com as palavras do edital que restringem |
| "Para candidatos às vagas reservadas PcD" | `condicao: "Para candidatos às vagas reservadas PcD"` | `codigo_da_modalidade: "PcD"` e nenhuma condição |
| "1ª vaga AC, 2ª vaga PcD, 3ª vaga PPIQ…" | montar quadro com quantidades | Modalidades com fundamento e percentual, sem quadro; pendência `nao_representavel` |
| "Lei nº 12.711/2012", sem data | `data_do_fundamento: "2012-08-29"` | só `fundamento`; quem importa informa a data |
| "PcD: de 5% a 20%" | `"percentual": "5"` | `{"estado": "incerto", "motivo": "faixa de 5% a 20%", ...}` |
| Barema: "entrevista: fraco 0–5, bom 6–10, ótimo 11–15" | três critérios | um critério com a máxima 15 + pendência `nao_representavel` para as faixas |
| Barema: "considera-se apenas a maior titulação" (soma 123, total 100) | estruturar os critérios | não estruturar o barema; pendência `nao_representavel` com os itens e pontos |
| "Em caso de empate, o mais idoso" | estrutura de desempate | pendência `fora_do_escopo`, assunto `desempate` |
| "Não haverá cadastro de reserva" | `{"estado": "ausente"}` | `{"tipo": "nenhum", "origem": ...}` |
| O edital não fala de cadastro de reserva | `{"tipo": "nenhum"}` | `{"estado": "ausente"}` |
| "As etapas são eliminatórias e/ou classificatórias" | marcar as duas | `{"estado": "incerto", ...}` onde a Etapa não diz |
| Página digitalizada que não se lê | adivinhar | pendência `ilegivel` |
| "Ampla concorrência: 28; PcD: 2; PPI: 10", e o edital não dá à AC um código de lista | Modalidade AC | `quadro_de_vagas.ampla: 28`; só PcD e PPI são Modalidades |
