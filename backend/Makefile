# O `.env` não é carregado por ninguém em execução nativa: o projeto não usa `python-dotenv`, e
# `manage.py` lê só o que estiver exportado no ambiente. Era por isso que a instrução "copie o
# `.env.example` e ajuste" não tinha efeito nenhum — o arquivo era escrito e nunca lido. Os alvos
# abaixo o carregam; um `manage.py` chamado à mão fora do `make` continua sem enxergá-lo.
# Dentro do container as variáveis já chegam prontas pelo `env_file` do compose, e três delas são
# deliberadamente diferentes das do arquivo: o banco atende em `db`, não em `localhost`. Como
# `include` **sobrepõe** variável de ambiente, carregar o `.env` aqui desfaria exatamente essas
# três — e a suíte rodada de dentro do container tentaria conectar no host errado. Daí a guarda.
ifndef EM_CONTAINER
ifneq (,$(wildcard .env))
include .env
export
endif
endif

.PHONY: install check lint test test-pg test-navegador contract preparar provisionar migrate unidades runserver seed ceps ceps-situacao

install:
	uv sync --extra dev

check:
	uv run python manage.py check
	uv run python manage.py makemigrations --check --dry-run

# Os **dois** passos que o CI roda, e nessa ordem. Rodar só `ruff check` declarava verde local e
# quebrava no CI mesmo assim — foi o que aconteceu com a leva da `015`, que passou por quatro
# checkpoints "verdes" e morreu no primeiro passo do pipeline, antes de o pytest sequer rodar
# (015, T123).
lint:
	uv run ruff check .
	uv run ruff format --check .

# O comando que qualquer um tenta primeiro é a suíte de verdade (225, FR-12708). Até ali ele rodava em
# SQLite, em que parte dos casos falha em vez de ser pulada, e recebia quem chegava com dezenas de
# erros que não são do produto. Esse modo continua em `uv run pytest`, sem variável nenhuma; as
# contagens e as causas estão no `AGENTS.md`.
test: test-pg

# A suíte contra o PostgreSQL, conectando com o superusuário porque criar o banco de teste é privilégio que a role de runtime
# não tem.
# `DB_RUNTIME_USER` é o que precisa ser sobrescrito, e não `DB_USER`: as settings preferem o
# primeiro, e mexer só no segundo não muda conexão nenhuma.
#
# **Em paralelo, e com `worksteal`.** Cada worker tem o seu banco, `test_<DB_NAME>_gwN`, com os seus
# gatilhos e privilégios: nenhuma garantia deixa de ser provada. A distribuição decide mais que o
# número de workers — com a padrão, três de quatro ficavam ~6 minutos ociosos esperando o quarto
# (1057s, contra 600s com `worksteal` e 1441s em série). Mais de 4 quase não rende, porque o WAL e o
# disco do cluster são um só. `PYTEST_WORKERS=0` volta ao serial, para o caso que só falha em
# companhia. As medições estão em `doc/estudo-paralelizacao-da-suite.md`.
PYTEST_WORKERS ?= 4

test-pg:
	TEST_DB_ENGINE=postgresql \
	DB_RUNTIME_USER='$(POSTGRES_USER)' DB_RUNTIME_PASSWORD='$(POSTGRES_PASSWORD)' \
	uv run pytest -n $(PYTEST_WORKERS) --dist worksteal

# As jornadas da gestão de acessos num navegador **visível** (107, `FR-3132`): o servidor da suíte, a
# página do provedor simulado e um Chromium, preparados pelos testes; quem roda assiste aos cliques.
# Em série, porque uma janela por worker é ilegível. Pede o grupo opcional e o navegador:
# `uv sync --extra dev --extra navegador` e `uv run playwright install chromium`. Sem
# `NAVEGADOR_VISIVEL=1` é o mesmo teste que o `test-pg` roda, sem janela. `NAVEGADOR_CAPTURAS=<pasta>`
# grava uma captura em cada passo marcado.
NAVEGADOR_VISIVEL ?= 1

test-navegador:
	TEST_DB_ENGINE=postgresql \
	DB_RUNTIME_USER='$(POSTGRES_USER)' DB_RUNTIME_PASSWORD='$(POSTGRES_PASSWORD)' \
	NAVEGADOR_VISIVEL='$(NAVEGADOR_VISIVEL)' \
	uv run pytest tests/navegador -p no:xdist

contract:
	uv run pytest -m contract

# Preparação do banco na execução nativa. A ordem — provisionar, migrar, provisionar de novo — é a
# que `provisionar_papeis` documenta: papel e privilégio padrão antes de qualquer tabela, e
# privilégio sobre tabela só depois que ela existe. Todos os três são idempotentes.
#
# `provisionar` precisa de um papel que possa criar papéis. `DB_RUNTIME_USER` é sobrescrito na
# linha de comando para que a **conexão** use o superusuário enquanto os papéis criados continuam
# sendo os do `.env`.
# Sub-make em cada linha, e não `preparar: provisionar migrate provisionar`, porque o make executa
# cada alvo **uma vez por invocação**: a segunda passada — a que tranca as tabelas — seria
# silenciosamente descartada como já satisfeita, e o banco subiria com metade da imutabilidade.
#
# A sincronização das Unidades vem por último, e com a role de runtime: é dado, e não esquema, e só
# depois da segunda passada a role tem privilégio sobre as tabelas que a migration criou (060).
preparar:
	$(MAKE) provisionar
	$(MAKE) migrate
	$(MAKE) provisionar
	$(MAKE) unidades

provisionar:
	DB_ROLE=runtime DB_RUNTIME_USER='$(POSTGRES_USER)' DB_RUNTIME_PASSWORD='$(POSTGRES_PASSWORD)' \
	uv run python manage.py provisionar_papeis \
		--migration-role '$(DB_MIGRATION_USER)' --migration-password '$(DB_MIGRATION_PASSWORD)' \
		--runtime-role '$(DB_RUNTIME_USER)' --runtime-password '$(DB_RUNTIME_PASSWORD)'

migrate:
	DB_ROLE=migration uv run python manage.py migrate

# A semente do registro de Unidades (110): num banco vazio, registra as de `unidades/unidades.json`
# e diz `Unidades: N semeadas.`; num banco com unidade, não lê o arquivo e diz que a semente não se
# aplica — o registro é da aplicação.
unidades:
	uv run python manage.py semear_unidades

# A carga inicial da base de referência de CEP (029). **Não entra no `preparar`**, e a ausência é
# decisão: `preparar` roda em toda máquina de desenvolvimento e em cada banco de teste, e 379 MB de
# CEPs não têm lugar ali. Quem instala pela primeira vez roda este alvo uma vez; a atualização é
# job mensal externo. O caminho do arquivo vem de `CEPS_ZIP`.
#
# `--se-mudou` torna a repetição barata: o alvo pode entrar num roteiro de implantação sem
# reimportar o que já está carregado.
ceps:
	@test -n "$(CEPS_ZIP)" || { echo "Defina CEPS_ZIP com o caminho do arquivo da base."; exit 1; }
	DB_ROLE=migration uv run python manage.py carregar_ceps '$(CEPS_ZIP)' --se-mudou

# O que o deploy comum roda: **confere e informa**, sem baixar nem reimportar nada. Sai com 1
# quando alguém precisa olhar — base ausente, carga falhada, ou base velha demais.
ceps-situacao:
	uv run python manage.py situacao_dos_ceps

runserver:
	uv run python manage.py runserver

seed:
	uv run python manage.py seed_demo
