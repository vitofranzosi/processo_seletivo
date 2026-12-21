# 7. Como disponibilizar a biblioteca em outra instalação do GPS

*16/12/2026. Três caminhos, do que funciona hoje em qualquer instalação ao que só serve a um banco
local. Nenhum altera o produto. Em 21/12, um quarto caminho, que altera: o modelo do GPS (spec 201).*

## O que é possível hoje, e o que não é

Um Modelo de Edital, na biblioteca da `188`, é a referência a uma **versão publicada de um Edital
daquela instalação**. Não há exportação nem importação de biblioteca: está fora do escopo da `188`
("exportação, portabilidade entre instituições, modelos distribuídos com o GPS"). O que viaja entre
instalações é o **arquivo de configuração** da `183`.

| Caminho | Onde serve | O que entrega | O que falta |
|---|---|---|---|
| A. Importar o arquivo-modelo num Edital novo | Qualquer instalação, inclusive produção | Perfis, listas, quadro, cronograma, Etapas, barema, documentos, seções, teto e validade | A Classificação, que se compõe com a ficha do modelo |
| B. Publicar o Edital e pedir a curadoria | A instalação em que o Edital for ofertado | O modelo nativo, com a Classificação, para todas as Unidades | Um certame de verdade: o Edital é publicado e recebe inscrições |
| C. Reconstruir a biblioteca por roteiro | Banco local ou de testes | Os oito modelos nativos, como neste trabalho | Não serve a produção: publica Editais-base |
| D. O modelo do GPS, em toda instalação *(acrescentado em 21/12, spec 201)* | Toda instalação, logo depois do deploy, produção inclusive | O modelo inteiro, com a Classificação, na seção "Modelos do GPS" da biblioteca, sem Edital publicado e sem gravação no banco | Cada modelo entra no código só depois da conferência das limitações e da revisão de domínio dele, num PR próprio |

## Caminho D — o modelo do GPS, versionado com o código (spec 201, 21/12)

*Acrescentado em 21/12/2026; o restante deste documento é o trabalho de 16/12, como estava.*

A spec [201](../../specs/201-modelos-de-referencia-do-gps/spec.md) responde ao achado B-1
([06-lacunas-do-gps.md](06-lacunas-do-gps.md), seção 4) por outro caminho: o modelo de referência
mora no código, é igual em toda instalação e aparece na biblioteca logo depois do deploy, sem publicar
Edital nenhum. Ele traz o conteúdo canônico — com a Classificação, que o arquivo do caminho A não
leva —, e o Cronograma se calcula a partir da data em que as inscrições abrem, informada ao aplicar.

Os modelos 1, 2, 3, 5 e 8 deste catálogo são a primeira leva (Q-MR-3 da 201). **Nenhum entrou
ainda**: cada um entra num PR próprio, depois de as limitações serem conferidas na versão atual do GPS
e de a revisão de domínio dele se encerrar — o roteiro guiado do modelo 1 está em
[doc/revisao-de-dominio-dos-modelos-de-referencia/](../revisao-de-dominio-dos-modelos-de-referencia/ingresso-por-sorteio-sem-reserva.md).
Os formulários que os editais anexam não vêm com o modelo (Q-MR-5, decidida em 21/12): aparecem como
anexos que a Unidade acrescenta.

## Caminho A — o arquivo-modelo, pela importação

É o caminho para uma instalação que quer **usar** um modelo agora.

1. O Gestor cria o Processo e o Edital, com o número, o ano e o título da oferta.
2. O Elaborador abre a composição, na etapa Identificação, com o Edital ainda vazio, e escolhe
   **Partir de um arquivo de configuração**.
3. Envia o arquivo de `modelos/` (por exemplo, `ingresso-por-sorteio-com-reserva.json`).
4. Na conferência, o GPS mostra o que entra, o que não entra e pede as decisões. As respostas que
   este trabalho deu estão na ficha do modelo, no [catálogo](catalogo.md): a hora dos Eventos, o
   cadastro de reserva e o caráter de cada Etapa. **Troque as datas depois**, no Cronograma: as do
   arquivo são de referência.
5. Depois de gravar, a composição mostra as pendências da extração. As "fora do escopo" dizem o que
   configurar na etapa **Classificação**; a tabela "O que foi decidido além do arquivo", na ficha do
   modelo, diz o valor de cada campo e a cláusula que o sustenta.
6. O Edital segue o fluxo de sempre: submissão, homologação e publicação.

O GPS avisa que a identificação do arquivo não é a do Edital (o título é o nome do modelo) e que o
arquivo traz informações próprias do produtor (`extensoes.biblioteca_de_modelos`, que ele ignora e
lista). Os dois avisos são esperados.

## Caminho B — o modelo nativo, pela curadoria

É o caminho para uma instalação que quer **ter a biblioteca**. Ele não se antecipa: o modelo nasce
de um Edital que a instituição publicou.

1. Na primeira oferta de uma família, componha o Edital pelo caminho A e publique-o.
2. Com o Edital publicado, o Administrador institucional abre **Modelos de Edital**, escolhe
   **Disponibilizar modelo**, procura o Edital e dá nome, finalidade e categoria. O nome e a
   finalidade de cada modelo deste trabalho estão no [catálogo](catalogo.md) e em
   `scripts/catalogo.py`.
3. A partir daí, qualquer Unidade parte do modelo por **Partir de um modelo da instituição**, com a
   Classificação inteira e a lista do que revisar.
4. Quando a oferta seguinte for publicada, o curador pode disponibilizar um modelo novo a partir
   dela; **Atualizar versão** só acompanha Retificações do mesmo Edital-base.

**Por que não publicar um "Edital-base" em produção.** Edital publicado aparece na vitrine pública e
abre inscrições na data do Cronograma. Um Edital publicado só para servir de base seria um processo
seletivo que ninguém conduz, com aparência de oferta — o que este trabalho evitou e o que a decisão
de 25/09/2026 (sem carga retroativa) já descartava.

## Caminho C — reconstruir a biblioteca num banco local ou de testes

É o que este trabalho fez, e o que serve para demonstrar, treinar e avaliar os modelos. Tudo o que
os roteiros gravam passa pelos comandos da aplicação, e todo Edital-base se diz base de modelo.

Pré-requisitos: PostgreSQL local, `uv`, o grupo de desenvolvimento (`uv sync --extra dev`) e acesso à
internet para a conferência do concurso da Loteria Federal na Caixa, que a publicação faz.

```bash
cd backend
```

```bash
createdb ps_modelos
```

```bash
DB_NAME=ps_modelos DB_ROLE=migration DB_MIGRATION_USER=$USER uv run python manage.py migrate
```

```bash
DB_NAME=ps_modelos DB_RUNTIME_USER=$USER uv run python manage.py semear_unidades
```

Os três roteiros exigem `BIBLIOTECA_BANCO` igual ao banco conectado e recusam produção:

```bash
BIBLIOTECA_BANCO=ps_modelos DB_NAME=ps_modelos DB_RUNTIME_USER=$USER uv run python ../doc/biblioteca-de-modelos-2026-12-16/scripts/preparar_banco.py
```

```bash
BIBLIOTECA_BANCO=ps_modelos DB_NAME=ps_modelos DB_RUNTIME_USER=$USER uv run python ../doc/biblioteca-de-modelos-2026-12-16/scripts/construir_biblioteca.py
```

```bash
BIBLIOTECA_BANCO=ps_modelos DB_NAME=ps_modelos DB_RUNTIME_USER=$USER uv run python ../doc/biblioteca-de-modelos-2026-12-16/scripts/validar_biblioteca.py
```

O primeiro cadastra a autoridade fictícia e a Unidade de teste; o segundo constrói e publica os oito
Editais-base e disponibiliza os modelos; o terceiro aplica cada um a um Edital novo da Unidade de
teste e grava as evidências. Um modelo já disponível é pulado: para reconstruir, recrie o banco.

**Para ver na tela.** A entrada `biblioteca-de-modelos` do `.claude/launch.json` sobe o servidor
local sobre `ps_modelos`, com o provedor de homologação. A curadoria é do Administrador
institucional, que o seletor de demonstração não oferece; concede-se uma vez, com o mesmo ambiente da
entrada:

```bash
DB_NAME=ps_modelos DB_RUNTIME_USER=$USER GESTAO_PROVEDOR_INSTITUCIONAL=tests.homologacao.provedor.ProvedorDeHomologacao uv run python manage.py conceder_administracao_institucional --provedor homologacao --identificador curadoria --nome "Curadoria da Biblioteca (fictícia)" --motivo "Curadoria local da biblioteca de modelos."
```

Depois, em `/gestao/`: "Entrar com a conta institucional" para a curadoria, ou "Acessar ambiente de
demonstração" → Elaborador, para aplicar um modelo a um Edital vazio do Cefor.

**Dois cuidados**, que já custaram sessões inteiras neste repositório: não prepare o banco enquanto
uma suíte de testes roda no mesmo cluster; e no macOS com PostgreSQL do Homebrew, exporte `LC_ALL`
antes do `createdb`.

## Para refazer o trabalho inteiro, do portal aos modelos

| Passo | Comando (em `scripts/`) | Precisa de |
|---|---|---|
| Coletar o portal | `python3 coletar_acervo.py <cache> ../inventario/publicacoes-do-portal.json` | internet |
| Classificar | `python3 classificar_acervo.py ../inventario/publicacoes-do-portal.json ../inventario` | — |
| Baixar e perfilar os editais | `python3 perfilar_editais.py ../inventario/acervo.json <pdfs> ../inventario/perfil-dos-editais.json` | internet, poppler |
| Consolidar o inventário e a matriz | `python3 consolidar_inventario.py` | as fichas em `matriz/leituras.json` |
| Montar a fonte de uma extração | `python3 preparar_fonte.py ../inventario/acervo.json <fontes> <área> <número> <ano> [anexos…]` | internet, poppler |
| Extrair | a skill oficial do GPS, com o PDF da fonte | uma ferramenta de IA à escolha |
| Validar um arquivo | `uv run python …/validar_arquivo.py <arquivo>` (de `backend/`) | — |
| Aplicar as correções da verificação | `python3 corrigir_extracoes.py` | — |
| Gerar os arquivos-modelo | `python3 transformar.py` | — |
| Construir e validar a biblioteca | caminho C | PostgreSQL, internet |
| Gerar o catálogo | `python3 gerar_catalogo.py` | as evidências |

A leitura dos editais (as fichas da matriz) e a extração são trabalho de leitura, feito com
ferramenta de IA e conferido por um segundo leitor; os roteiros não as refazem sozinhos. O GPS não
usa IA em nenhum passo.
