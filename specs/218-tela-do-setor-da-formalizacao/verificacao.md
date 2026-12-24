# Verificação: A tela do setor da formalização

Feita em 24/12/2026, sobre uma cópia do cenário da auditoria (dois cursos, oito convocados, uma desistência depois do pacote e
um documento acrescentado depois dele) e, para as larguras e o download, pela jornada em
`backend/tests/navegador/test_jornada_da_formalizacao.py`.

## As medidas

| Medida | Antes | Agora | Critério |
|---|---|---|---|
| Altura com 40 pessoas e cinco documentos, a 1280 px | 16.246 px | **3.650 px** | SC-5922 |
| Onde está o botão de exportar | depois de 15.500 px | **acima da lista, na primeira tela** | SC-5922 |
| Exportar só quem é novo | 4 acionamentos e procurar por pessoa | **3, sem marcar ninguém** | SC-5923 |
| Ler os documentos de alguém | uma aba por arquivo | **uma página** | SC-5924 |
| Definir e designar pela primeira vez | 2 gravações, 2 motivos | **1 e 1** | SC-5926 |
| Rolagem lateral a 1280 e a 375 px | nenhuma | **nenhuma** | SC-5927 |
| Consultas com 5 e com 45 aptas | as mesmas | **as mesmas**, na página, na verificação e na pessoa | SC-5928 |

As 40 linhas repetem as cinco reais na tela, como na medida da auditoria.

## Os achados da auditoria, refeitos

| Item | O que se viu |
|---|---|
| R1 | Alice, desistente depois do pacote, está no alto da página de quem atende o curso, e em "Minhas atividades" |
| R3 | Quem atende um curso não recebe a atividade do outro; as contagens da atividade, da lista e do grupo coincidem |
| R4 | Quem só atende o outro curso lê que há pacotes de outros Perfis, sem nome nem número |
| R5 | Isadora voltou a *A exportar*, com *"Falta exportar: Autodeclaração étnico-racial (entrou na definição em 24/12/2026)"* |
| R6 | *1 de 1 pessoa incluída*; quem teve a designação revogada lê quando, e a quem pedir |
| R7, R8 | Os grupos, a busca, o aviso no lugar e a volta sozinha depois do download |
| R9 | O arquivo aberto ao lado, num navegador com visualizador de PDF |
| R10 | A pessoa designada com trabalho caiu em "Minhas atividades" ao entrar |
| R12 | O atalho marcou os quatro da convocação e deixou a autodeclaração de fora; as duas partes saíram num envio |
| R13, R14, R15 | Data da convocação, campus, presidência, Edital publicado, *encerrado* e o Requerimento por outra porta |

## O que a verificação corrigiu

- A coluna da caixa de marcar saía com a largura da coluna do nome.
- O Centro fazia uma consulta a mais por Edital sem ninguém apto.
- "Álvaro" vinha depois de "Zélia", e a busca por "cecilia" não achava "Cecília".
- A frase *"ainda sem documentos disponibilizados"* era dita de quem já tinha parte deles.

## Capturas

- [A segunda leva, com quem deixou de ser apto](capturas/segunda-leva-1280.jpg) e [a 375 px](capturas/segunda-leva-375.jpg)
- [Documento acrescentado depois do pacote](capturas/documento-novo-1280.jpg) e [a 375 px](capturas/documento-novo-375.jpg)
- [Quarenta pessoas](capturas/quarenta-pessoas-1280.jpg)
- [A pessoa, com o documento ao lado](capturas/pessoa-com-documento-1280.jpg) e [a 375 px](capturas/pessoa-375.jpg)
- [Minhas atividades](capturas/atividades-1280.jpg) e [a lista de Editais](capturas/lista-1280.jpg)
- [Definir e designar](capturas/definir-e-designar-1280.jpg) e [a 375 px](capturas/definir-e-designar-375.jpg)

## O que falta

- **A SC-5929**, com pessoas de um setor real.
- **A volta depois do download** foi vista só no Chromium. Safari e Firefox ficam para a homologação; sem ela, a página da
  verificação diz como voltar.
- **A entrada pela conta institucional real**: o destino foi provado pelo seletor de demonstração. As outras duas portas chamam
  a mesma função.
- **Leitor de tela e zoom de 200%.**
