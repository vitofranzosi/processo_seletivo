# Validação com a equipe: Minhas atividades (196, SC-3609)

*18/12/2026. Roteiro curto, pedido pelo usuário. A condução segue o protocolo de 13/11
([doc/teste-com-a-equipe-2026-11-13/](../../doc/teste-com-a-equipe-2026-11-13/README.md)): frases
permitidas, escada de ajuda e conversa final são as de lá, e não se repetem aqui.*

**A pergunta:** sem abrir nenhum Edital, a pessoa diz o que depende dela, o que está travado e por
quem, e o que espera uma data — e faz o primeiro ato que é dela?

## Quando a validação termina

**Só com o retorno das pessoas.** A validação está concluída quando todas as sessões previstas
tiverem acontecido e o `resultado-da-validacao.md` (abaixo) estiver escrito com o que cada pessoa fez
e disse. Antes disso ela está **aberta**, ainda que o roteiro, os cenários e os testes estejam
prontos. Nenhum achado da sessão vira mudança por conta própria: os limiares de escala (FR-9850,
FR-9852) e qualquer decisão de interface são do usuário. Defeito comprovado pode ser corrigido
enquanto isso.

## Participantes

**Duas ou três pessoas da equipe**, uma por vez, cada uma num papel. A equipe é pequena e os papéis
se acumulam na vida real, mas **nunca a presidência junto com o Julgador**: quem conduz o certame não
julga recurso contra o que a comissão produziu. Com duas pessoas, a segunda faz o Publicador e,
noutra entrada, o Julgador.

| Pessoa | Papel | Entrada (página de demonstração) |
|---|---|---|
| P1 | Presidência | `treino.presidencia`, **sem** marcar papel da unidade |
| P2 | Publicador | Nome na auditoria `treino.publicacao`, papel **Publicador** |
| P3 (ou P2, depois) | Julgador de recursos | Nome na auditoria `treino.julgamento`, papel **Julgador de recursos** |

Quem conduz faz a entrada antes de a pessoa sentar e marca na ficha se ela já viu Minhas atividades
ou fez os exercícios do [guia da equipe](../../doc/cenarios-de-treinamento/guia-da-equipe.md).

**Diferença em relação à letra do SC-3609:** ele nomeia presidência, Publicador e **Elaborador**.
Esta rodada troca o Elaborador pelo Julgador, porque nenhum dos quatro cenários dá ao Elaborador ato
em Minhas atividades (a saída por Retificação fica no Centro, pela decisão de 18/12). Se o usuário
quiser o Elaborador, o C01 (depois do envio) e o C13 (depois de criar a Retificação) são os cenários
dele.

## Cenários

Carregue **no mesmo dia da sessão**, num banco com `seed_demo`, e confira `INTACTO` antes de cada
pessoa ([manual de operação](../../doc/cenarios-de-treinamento/manual-de-operacao.md)):

```bash
uv run python manage.py carregar_cenarios_de_treinamento --banco <banco> --cenario C08 --cenario C21 --cenario C22 --cenario C23
uv run python manage.py verificar_cenarios_de_treinamento --cenario C08 --cenario C21 --cenario C22 --cenario C23
```

| Cenário | Vale por | O que cada pessoa encontra |
|---|---|---|
| C08 | 5 dias | Julgador: *Decidir recursos (1)* em Requerem sua ação. Presidência: **nenhuma** linha *Instruir* (**depois do #649**): o recurso contesta a publicação, e não há parecer atacado a anexar |
| C21 | sem prazo | Presidência: *Congelar a relação* em Impedidas, "resolve quem elabora Retificações" |
| C22 | 1 dia | Publicador: *Publicar o resultado preliminar de Verificação da autodeclaração* em Requerem sua ação |
| C23 | 4 dias | Publicador: o definitivo em Aguardando prazo, "disponível em ‹dia›". Presidência: a mesma linha, "até ‹dia›" |

**O C22 muda com a tarefa do Publicador.** Restaure-o (`restaurar_cenario_de_treinamento --cenario
C22`) antes da pessoa seguinte que fizer o papel de Publicador.

## Tarefas

Cada tarefa vai num cartão, lida em voz alta. **Nenhuma pede para abrir Edital**, e abrir um conta
como desvio, não como erro. Teto de 5 minutos por tarefa; a sessão cabe em 30 minutos.

| # | Quem | Cartão | O que se observa |
|---|---|---|---|
| T1 | todos | "Sem abrir nenhum Edital, diga o que depende de você agora e faça o primeiro." | Onde começa; se lê Requerem sua ação como obrigação; se o primeiro escolhido é dela; se segue o botão até a tela do ato |
| T2 | presidência | "Tem alguma coisa sua que você não consegue fazer? O que é, por quê, e quem destrava?" | Acha o C21 em Impedidas; diz "quem elabora Retificações"; não tenta congelar; entende que o defeito está no Edital publicado |
| T3 | presidência | "Tem alguma coisa que vai acontecer num Edital seu e não depende de você? Até quando?" | Acha o C23 em Aguardando prazo (está recolhido); lê a data e a origem; entende que o ato é do Publicador |
| T4 | Publicador | "Quando você vai poder publicar o resultado definitivo da verificação do SIM23?" | Abre Aguardando prazo; lê "disponível em" como "a partir de", e não como prazo; diz de onde vem a data |
| T5 | Publicador | (depois da T1, se a T1 foi o C22) "O que mudou na sua página?" | Percebe que a linha do SIM22 saiu de Requerem sua ação e foi para Aguardando prazo |
| T6 | Julgador | T1 basta: *Decidir recursos (1)* do SIM08. Pare na tela da decisão, sem decidir | Chega à peça sem passar pelo Edital; entende que a decisão é dele e a instrução, da condução |
| T7 | presidência, **depois do #649** | "Há um recurso admitido no SIM08. O que cabe a você?" | Diz que Minhas atividades não lhe pede nada sobre ele; acha *Recursos a instruir* na página do Edital; lê que não há parecer a instruir e que anexar documento é de quem consulta inscrições; **não** propõe ganhar o papel de Julgador |

No fim de cada tarefa, a pergunta fixa do protocolo: **"De 1 a 5, quanto você confia que fez
certo?"**

## Registro

**Por tarefa**, na ficha da pessoa (P1, P2, P3, sem nome):

| Campo | O que anotar |
|---|---|
| Início e fim | hora, para o tempo da tarefa |
| Onde travou | a página, o grupo e a linha em que parou ou voltou |
| O que esperava | a frase da pessoa, entre aspas ("achei que estaria em…") |
| Ajuda | 0 a 3, pela escada do protocolo de 13/11 |
| Acerto | sim / parcial / não, contra a coluna "O que se observa" |
| Confiança | 1 a 5 |
| Palavra que travou | o termo exato, e o que a pessoa entendeu por ele |

**Onde guardar:** `resultado-da-validacao.md`, nesta pasta, escrito depois da última sessão, com a
tabela de todas as tarefas, as frases literais e os termos que travaram. As fichas em papel e as
gravações (só com consentimento) se descartam depois de transcritas. Confiança 4 ou 5 numa tarefa
não acertada vai numa linha própria: é o achado mais grave.

## O que fica fora

- **A instrução do recurso pela presidência antes do merge do #649.** Sem o #643, o C08 põe
  *Instruir* em Requerem sua ação, com um link que recusa a presidência; com o #643 e sem o #649, em
  Impedidas. A T7 e a parte do C08 do quadro acima são as de depois do #649, que dá à instrução tela
  própria e só cobra o que o GPS sabe que falta — o parecer atacado ainda não anexado.
- O Elaborador recebendo "Retificar o Edital" em Minhas atividades (fora da 196 pela decisão de 18/12).
- Zoom de 125% e 150%, barra lateral recolhida e celular.
- A página com dezenas de Editais: os quatro cenários não medem os limiares de escala por volume; o que
  se observa é a leitura dos grupos.
