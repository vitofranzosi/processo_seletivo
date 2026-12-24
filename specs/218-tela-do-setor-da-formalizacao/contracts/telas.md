# Contrato: as telas do setor (218)

## A página do Edital — `GET /gestao/formalizacao/editais/<edital>`

| Parâmetro | Valores | Efeito |
|---|---|---|
| `grupo` | `a_exportar`, `ja_exportadas`, `sem_documento`, `deixaram` | o grupo aberto; outro valor é ignorado |
| `perfil` | id de Perfil do alcance | recorte; fora do alcance, 404 |
| `pacote` | id de exportação | a confirmação, só a quem a gerou |

`POST` no mesmo endereço, com `q`, é a busca (D-004): responde 200 e nada grava.

Ordem de leitura:

1. título, Edital, *Ver o Edital publicado*;
2. com quem falar: a presidência;
3. avisos do Edital: encerrado; Requerimento por outra porta; definição ausente;
4. a confirmação do pacote, quando houver;
5. os grupos;
6. quem deixou de ser apto depois de exportado;
7. a busca e o Perfil;
8. os botões de exportar, e o aviso de ninguém marcado;
9. a relação;
10. o histórico, recolhido.

| Situação | Botão principal |
|---|---|
| *a exportar* | *Verificar e exportar a 1 pessoa a exportar* · *as N pessoas a exportar* |
| *já exportadas* | *Verificar e exportar de novo a 1 pessoa* · *as N pessoas* |
| *sem documento*, *deixaram* | nenhum |
| busca | só *Verificar e exportar as marcadas* |

## A verificação — `POST …/verificar`

| `alcance` | Alcança |
|---|---|
| `grupo` | as pessoas do `grupo` enviado, no `perfil` enviado, naquele instante |
| `selecao` | as `pessoa` marcadas |
| `todos` | o recorte inteiro, como na `117` |

Sem ninguém: 422, e a resposta é a página do Edital com o aviso junto da relação.

## A página da pessoa — `GET …/pessoas/<inscricao>`

`grupo` e `perfil`, como acima, dizem a relação de onde se veio; sem eles, a vizinhança é a de todas as aptas do alcance.
`pacote`, como acima.

## O arquivo — `GET …/pessoas/<inscricao>/documentos/<origem>/<id>`

Ganha `painel=1`: muda só a forma da recusa. A resposta passa a ser emoldurável pela própria origem.

## Os sinais

| Situação do documento | Sinal |
|---|---|
| disponível, conferido | ✓ *Conforme* |
| disponível, da inscrição | ↑ *Sem conferência* |
| não apresentado | ○ *Não apresentado* |
| não conferido | ? *Não conferido* |
| não se aplica; após análise | — *Não se aplica*; — *Não se aplica, após análise* |
| fora do portal | ↗ *Fora do portal* |

## A definição — `POST /gestao/editais/<edital>/formalizacao`

| Campo | Efeito |
|---|---|
| `atalho=convocacao` | devolve a tela com os documentos da convocação marcados; nada grava |
| `pessoa`, `perfil` | na primeira vez, designa no mesmo envio (FR-12245) |
