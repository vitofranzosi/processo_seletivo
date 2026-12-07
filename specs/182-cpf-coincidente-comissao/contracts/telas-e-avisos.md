# Contract: telas, arquivos e avisos

## Portal do candidato

### Confirmação da Inscrição

Começa com “Inscrição enviada”. Quando houver solicitação própria, mostra um bloco separado “Falta
uma ação sua”, prazo e ação para identificação. Não menciona CPF coincidente, outra pessoa, Perfil ou
protocolo alheio.

### Minhas inscrições / detalhe

Mostra somente a solicitação ligada à sessão: estado, prazo, instruções, próprios arquivos,
comprovante e próprio efeito após decisão. O acesso é sempre derivado de Inscrição própria; caso ou
arquivo de outra identidade responde como inexistente.

### Envio de evidência

`GET|POST` autenticado, CSRF, PDF e limite vigente. Erro mantém a página e não altera a Inscrição.
Sucesso registra evidência e comprovante. Reenvio cria nova evidência preservando a anterior.

## Gestão da comissão

### Fila por Edital

Página em `/gestao/` com filtros de estado e Perfil, paginação 50, ordenação pelo próximo marco e
contagem. Linhas mostram estado operacional, prazo, Perfis envolvidos, falha de aviso e próxima
ação; CPF apenas mascarado.

### Dossiê

Reúne integrantes, nome/CPF/nascimento congelados, evidências por identidade, acessos, consulta
cadastral, avisos, manifestações, decisões e efeitos. Documento só abre após nova autorização e
registra finalidade.

### Prévia e confirmação

Na mesma página, sem esconder alcance em paginação: todas as inscrições, ordem, Perfil, conclusão e
efeito. Motivo obrigatório, versão/assinatura oculta no formulário e consequência inequívoca. Estado
obsoleto volta ao dossiê com recusa, sem gravar decisão.

### Estados aplicáveis

- `loading`: envio/decisão em progresso sem duplo clique;
- `empty`: nenhum caso, com explicação de que a fila está em dia;
- `error`: recusa segura com próximo passo;
- `disabled`: ação sem pré-condição, com motivo visível;
- foco, teclado, 375 px e leitor de tela; urgência nunca somente por cor.

## Avisos

- origem `COINCIDENCIA`, despachada por `despachar_avisos`;
- assunto e corpo neutros, sem CPF, nascimento, documento, token ou dado alheio;
- orienta entrada normal e informa prazo/canal;
- decisão informa somente efeito próprio e revisão;
- falha e tentativas ficam no dossiê; reenvio exige motivo e é idempotente;
- falha não muda prazo nem libera/bloqueia gate adicional.

## Design visual

Reusar a composição centrada e componentes atuais. Gestão usa cartões, selos, tabelas e confirmação
do design system migrado; portal usa a coluna da jornada da `177`. Qualquer regra específica fica em
folha externa, sem `style`, `<style>`, `<script>` ou manipulador inline.
