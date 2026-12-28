"""Configuração de produção que se recusa a subir insegura (FR-016 a FR-018 da 003).

A segurança de um sistema que publica atos normativos não pode depender de alguém lembrar de
exportar uma variável. Este módulo transforma cada pressuposto em precondição de inicialização:
falta de segredo, hosts abertos, HTTPS desligado, banco sem senha, seletor de identidade ligado
ou adaptador provisório de autenticação impedem o processo de iniciar, com mensagem que nomeia
a variável a corrigir.

O adaptador `InstitutionalBearerAuthentication` aceita `subject|escopo|permissões` sem assinatura:
qualquer cliente declara a própria identidade e as próprias permissões. Enquanto a integração com
o diretório institucional não existir, esta barreira é o que impede implantar sem fronteira de
segurança alguma.

Sobre o alcance dessa barreira, para que ninguém a leia como mais do que é: ela **recusa o que
sabe ser inseguro** — o módulo de autenticação de desenvolvimento e os esquemas do DRF que não
carregam identidade institucional — e exige que a classe escolhida exista e seja importável. Ela
**não prova** que a classe declarada fale com o diretório do Ifes; nenhuma configuração pode
provar isso. Quem implanta continua respondendo pela escolha; o que o módulo garante é que a
escolha seja explícita, exista, e não seja um dos caminhos conhecidamente inseguros.
"""

import importlib.util
import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.utils.module_loading import import_string

from processo_seletivo.shared.http import endereco_publico

from .base import *  # noqa: F403
from .base import (
    ARQUIVOS_CANDIDATOS_RAIZ,
    ASSISTENTE_NA_PAGINA_DO_EDITAL,
    ASSISTENTE_PILOTO,
    ASSISTENTE_SERVICO,
    ASSISTENTE_TEMPO_LIMITE_SEGUNDOS,
    AVISOS_AOS_CANDIDATOS,
    BASE_DIR,
    CENARIOS_DE_TREINAMENTO,
    DATABASES,
    DEFAULT_FROM_EMAIL,
    EMAIL_BACKEND,
    EMAIL_HOST,
    INTERFACE_SELETOR_IDENTIDADE,
    PORTAL_IDENTIDADE_DEMO,
    REST_FRAMEWORK,
    SECRET_KEY,
    SORTEIO_FONTE_DE_DEMONSTRACAO,
    VERIFICACAO_DETECCAO_DO_GIRO,
    VERIFICACAO_POR_VIDEO,
)

# Módulo inteiro, não uma classe: qualquer adaptador de desenvolvimento que nasça ao lado do
# atual herdaria a mesma recusa sem precisar lembrar de atualizar esta lista.
MODULO_DE_DESENVOLVIMENTO = "processo_seletivo.seguranca.api.authentication."
# Esquemas do DRF que autenticam, mas não contra o diretório institucional: senha no cabeçalho,
# sessão do próprio Django e token emitido por esta aplicação não são identidade do Ifes.
ESQUEMAS_NAO_INSTITUCIONAIS = frozenset(
    {
        "rest_framework.authentication.BasicAuthentication",
        "rest_framework.authentication.SessionAuthentication",
        "rest_framework.authentication.TokenAuthentication",
    }
)
SEGREDOS_INADMISSIVEIS = frozenset({"", "unsafe-development-key", "change-me"})

DEBUG = False
AMBIENTE_DE_PRODUCAO = True


# Cada recusa se junta às outras, e o módulo levanta uma vez só, no fim (225, FR-12705). Levantar na
# primeira custava vinte rodadas de `check` num servidor novo, sem ninguém ver o tamanho do que
# faltava. **A última instrução do módulo é a que recusa**: exigência escrita depois dela não vale.
_faltas = []


def _exigir(condicao, variavel, motivo):
    if not condicao:
        _faltas.append((variavel, motivo))


def _sem_falta_em(prefixo):
    """Se nada do prefixo faltou até aqui: a conferência que depende dele só confundiria."""
    return not any(variavel.startswith(prefixo) for variavel, _ in _faltas)


def _booleano(nome, padrao="true"):
    return os.getenv(nome, padrao).lower() == "true"


# Os mesmos limites que `check --deploy` fiscaliza (security.W009), aplicados antes de subir:
# descobrir a chave fraca por aviso de comando é descobrir tarde demais.
_exigir(
    SECRET_KEY not in SEGREDOS_INADMISSIVEIS
    and len(SECRET_KEY) >= 50
    and len(set(SECRET_KEY)) >= 5
    and not SECRET_KEY.startswith("django-insecure-"),
    "DJANGO_SECRET_KEY",
    "é obrigatória em produção, com ao menos 50 caracteres e 5 caracteres distintos, e não pode "
    "ser o valor de desenvolvimento nem uma chave gerada com o prefixo 'django-insecure-'.",
)

ALLOWED_HOSTS = [v.strip() for v in os.getenv("DJANGO_ALLOWED_HOSTS", "").split(",") if v.strip()]
_exigir(
    ALLOWED_HOSTS and "*" not in ALLOWED_HOSTS,
    "DJANGO_ALLOWED_HOSTS",
    "deve listar explicitamente os hosts institucionais; vazio ou '*' não é admissível.",
)
# O link do lembrete e do comprovante da convocação (213, D-007): o domínio publicado, por HTTPS.
# Sem nome público, a mensagem sairia com um endereço que só abre no servidor.
ENDERECO_DO_PORTAL = endereco_publico(ALLOWED_HOSTS, "https")
if _sem_falta_em("DJANGO_ALLOWED_HOSTS"):
    _exigir(
        bool(ENDERECO_DO_PORTAL) or not AVISOS_AOS_CANDIDATOS,
        "DJANGO_ALLOWED_HOSTS",
        "com os avisos aos candidatos ligados, precisa trazer o nome público do portal: é ele que "
        "vai no link dos e-mails. Só há nomes locais, IPs ou curingas.",
    )
    # O convite para acompanhar as inscrições (233) leva o mesmo endereço, e não segue aquela chave.
    _exigir(
        bool(ENDERECO_DO_PORTAL) or not _booleano("CENTRAL_DE_CAPTACAO", "false"),
        "DJANGO_ALLOWED_HOSTS",
        "com a central de captação ligada, precisa trazer o nome público do portal: é ele que vai "
        "no link do convite. Só há nomes locais, IPs ou curingas.",
    )

_exigir(
    not INTERFACE_SELETOR_IDENTIDADE,
    "INTERFACE_SELETOR_IDENTIDADE",
    "o seletor de identidade permite escolher quem se é e não pode existir em produção.",
)

# A mesma barreira, para o outro eixo de identidade (FR-024 da 009). O provedor de demonstração
# do portal deixa qualquer pessoa dizer quem é; em produção, uma inscrição atribuída assim não
# vale nada — e não seria descoberta por quem a recebe.
#
# **A 010 apagou o caminho que esta guarda vigiava, e mesmo assim ela fica** (FR-048). A
# identificação por declaração não existe mais: quem entra prova o controle de um endereço. A
# variável continua definida e continua recusando o boot como armadilha — se o caminho voltar,
# por descuido ou por atalho de alguém com pressa, produção não sobe.
_exigir(
    not PORTAL_IDENTIDADE_DEMO,
    "PORTAL_IDENTIDADE_DEMO",
    "o provedor de identidade de demonstração deixa qualquer pessoa declarar-se candidato e não "
    "pode existir em produção.",
)

# A terceira barreira de demonstração (046, `FR-758`). A fonte de demonstração do sorteio tem
# semente fixa: um Edital que a declarasse publicaria um sorteio cujo resultado se conhece antes
# da extração. Em produção ela não pertence ao vocabulário de fontes, e esta guarda impede que uma
# variável de ambiente a traga de volta.
_exigir(
    not SORTEIO_FONTE_DE_DEMONSTRACAO,
    "SORTEIO_FONTE_DE_DEMONSTRACAO",
    "a fonte de demonstração do sorteio tem semente fixa, e um sorteio publicado com ela seria "
    "previsível; ela não pode existir em produção.",
)

# Os cenários de treinamento (134, FR-4601): publicam Editais fictícios, que não se desfazem.
_exigir(
    not CENARIOS_DE_TREINAMENTO,
    "CENARIOS_DE_TREINAMENTO",
    "os cenários de treinamento publicam Editais fictícios, e publicação é ato imutável; eles "
    "não podem existir em produção.",
)

# Onde os documentos do candidato ficam (FR-051 da 009). Três exigências, e cada uma cobre um
# jeito conhecido de vazar arquivo: declarada, porque o padrão vazio significa "esta máquina não
# recebe arquivo" e em produção ela recebe; absoluta, porque relativa depende do diretório de
# onde o processo subiu; e fora da árvore do código, porque é ali que mora o que o servidor web
# publica sem perguntar a ninguém.
_raiz_de_arquivos = Path(ARQUIVOS_CANDIDATOS_RAIZ) if ARQUIVOS_CANDIDATOS_RAIZ else None
_exigir(
    _raiz_de_arquivos is not None
    and _raiz_de_arquivos.is_absolute()
    and not _raiz_de_arquivos.is_relative_to(Path(BASE_DIR)),
    "ARQUIVOS_CANDIDATOS_RAIZ",
    "deve declarar um diretório absoluto para os documentos do candidato, fora da árvore do "
    "código; documento de candidato não pode ser servido diretamente pelo servidor web.",
)

# O canal de e-mail (FR-081 da 010). Autenticar sem senha depende inteiramente de a mensagem
# chegar: com um mecanismo que não entrega, o código de acesso vai para o log do servidor e
# qualquer pessoa com acesso a ele entra como qualquer candidato. É pior do que não ter
# autenticação, porque parece ter.
#
# O alcance desta barreira é o mesmo que este módulo já declara sobre a autenticação
# institucional, e a redação segue a mesma honestidade: ela **recusa o que sabe não entregar**, e
# **não prova** que um servidor configurado entregue mensagem alguma. Nenhuma verificação de
# inicialização pode provar isso.
MECANISMOS_QUE_NAO_ENTREGAM = frozenset(
    {
        "django.core.mail.backends.console.EmailBackend",
        "django.core.mail.backends.dummy.EmailBackend",
        "django.core.mail.backends.locmem.EmailBackend",
        "django.core.mail.backends.filebased.EmailBackend",
    }
)
_exigir(
    EMAIL_BACKEND not in MECANISMOS_QUE_NAO_ENTREGAM,
    "DJANGO_EMAIL_BACKEND",
    "o mecanismo de envio configurado não entrega mensagem alguma; em produção o código de "
    "acesso do candidato iria para o log do servidor, e autenticação que não sai da máquina não "
    "é autenticação.",
)
_exigir(
    bool(DEFAULT_FROM_EMAIL.strip()),
    "DEFAULT_FROM_EMAIL",
    "sem remetente declarado a mensagem com o código de acesso não é enviada, e o candidato "
    "fica sem caminho para entrar.",
)
# **O backend SMTP sem servidor subia**, e só o primeiro envio acusava, com um "please run
# connect() first" que não diz qual variável falta (073, `FR-1660`). A regra vale só para ele: é o
# único backend que lê `EMAIL_HOST`, e um de terceiros, que o projeto não tem, poderia não precisar.
# Com um mecanismo que não entrega, já recusado acima, ele falta do mesmo jeito: dizê-lo só depois
# da troca seria mais uma rodada (225, FR-12705).
_exigir(
    EMAIL_BACKEND
    not in MECANISMOS_QUE_NAO_ENTREGAM | {"django.core.mail.backends.smtp.EmailBackend"}
    or bool(EMAIL_HOST.strip()),
    "EMAIL_HOST",
    "com o envio por SMTP, declare o servidor de correio que o setor de correio forneceu; vazio, "
    "o serviço sobe e o primeiro código de acesso não sai.",
)
# O correio da homologação entrega de verdade só a uma lista, e o resto fica no coletor. Em
# produção isso seria candidato sem código de acesso: lá todo e-mail vai ao SMTP institucional
# (195, FR-9733).
_exigir(
    EMAIL_BACKEND != "processo_seletivo.shared.correio_de_homologacao.EmailBackend",
    "DJANGO_EMAIL_BACKEND",
    "o correio de homologação entrega de verdade só aos destinatários permitidos e manda o resto "
    "ao coletor; em produção, use django.core.mail.backends.smtp.EmailBackend.",
)

# Há proxy à frente? (FR-030 da 010) A pergunta precisa ser **respondida**, e não assumida.
#
# O limite por origem existe para conter quem varre endereços. Atrás de um proxy, `REMOTE_ADDR` é
# o mesmo para todo mundo — e sem declarar isso, o teto de trinta pedidos por hora deixa de valer
# por origem e passa a valer para a instituição inteira. No último dia do prazo, isso recusa
# candidato legítimo em bloco, com a mesma mensagem neutra de sempre, e ninguém entende por quê.
#
# Não há padrão seguro para adivinhar: confiar no cabeçalho sem proxy torna o limite contornável
# com um valor aleatório por requisição; não confiar com proxy transforma o limite em teto global.
# Quem implanta sabe qual é a topologia, e é essa a única resposta que serve.
_atras_de_proxy = os.getenv("PORTAL_ATRAS_DE_PROXY", "").strip().lower()
_exigir(
    _atras_de_proxy in {"true", "false"},
    "PORTAL_ATRAS_DE_PROXY",
    "declare 'true' quando houver proxy ou balanceador à frente da aplicação, e 'false' quando ela "
    "receber a conexão diretamente. Sem a declaração, o limite de solicitações por origem ou é "
    "contornável por cabeçalho forjado, ou recusa candidatos legítimos em bloco — e qual dos dois "
    "depende da topologia, que só quem implanta conhece.",
)

# Sem canal de atendimento declarado, duas telas do candidato viram beco sem saída: o CPF congelado
# depois da primeira inscrição enviada só se corrige por ato institucional, e a participação
# anterior que a pessoa não conseguiu confirmar só se recupera por atendimento. Mandar "procure o
# atendimento" sem dizer qual é abandonar quem já está travado.
PORTAL_ATENDIMENTO = os.getenv("PORTAL_ATENDIMENTO", "").strip()
_exigir(
    bool(PORTAL_ATENDIMENTO),
    "PORTAL_ATENDIMENTO",
    "declare o canal de atendimento ao candidato — um e-mail, um telefone ou o endereço de uma "
    "página. Duas telas mandam procurá-lo, e são os dois pontos em que o sistema não resolve "
    "sozinho: CPF congelado e participação anterior não confirmada.",
)

# O assistente (071), em produção, só com o serviço local: a pergunta não sai da rede institucional
# (`FR-1503`). E com o tempo-limite abaixo do gunicorn do guia de implantação (§12.1), que não é
# versionado e não se lê daqui. **Desde a 170, sempre que houver serviço declarado** (FR-7505): a
# decisão de ligar passou para a administração institucional, e um serviço configurado é o que a
# interface permite habilitar — a recusa não pode mais esperar uma chave que produção não aceita.
_exigir(
    not ASSISTENTE_SERVICO or ASSISTENTE_SERVICO == "ollama",
    "ASSISTENTE_SERVICO",
    "o assistente, em produção, só fala com o serviço local; o OpenRouter é para a "
    "avaliação na máquina da equipe, com perguntas sintéticas.",
)
_exigir(
    not ASSISTENTE_SERVICO or ASSISTENTE_TEMPO_LIMITE_SEGUNDOS <= 110,
    "ASSISTENTE_TEMPO_LIMITE_SEGUNDOS",
    "o tempo-limite da inferência precisa ficar abaixo dos 120 s do servidor de aplicação, para "
    "que a pessoa receba 'tempo esgotado', e não um erro do servidor.",
)
# O atalho de demonstração do piloto (170, FR-7506). Em produção, o piloto se liga pelo ato do
# Administrador institucional, com motivo e trilha; a chave ligada aqui seria uma segunda decisão,
# sem autor, que a interface não mostraria.
_exigir(
    not ASSISTENTE_PILOTO,
    "ASSISTENTE_PILOTO",
    "a chave é o atalho de demonstração local; em produção, o piloto do assistente se habilita na "
    'página "Assistente do Edital" da administração institucional, com motivo.',
)

# O painel na página pública (074) deixa qualquer visitante conversar com o modelo, sem
# autenticação nem os requisitos da abertura ao público, que são da implantação (`FR-1684`). Como o
# seletor de identidade, ele existe só na máquina de desenvolvimento. A habilitação pela interface
# (170) também não abre a página aqui: a regra lê `AMBIENTE_DE_PRODUCAO` (FR-7519).
_exigir(
    not ASSISTENTE_NA_PAGINA_DO_EDITAL,
    "ASSISTENTE_NA_PAGINA_DO_EDITAL",
    "o assistente na página pública da seleção é só do desenvolvimento local; a abertura ao "
    "público depende dos requisitos da implantação.",
)

# A verificação da autodeclaração por vídeo (166, `FR-7101`). Nenhuma norma do Ifes autoriza hoje o
# vídeo assíncrono: a Res. CS 61/2019 prevê entrevista presencial, e o Ofício MEC 3/2025 pede
# entrevista síncrona. **Esta recusa só sai por PR revisado, depois do ato do Conselho Superior, do
# protocolo da CPVA e do Edital que o cite** (`doc/verificacao-por-video-porta-do-piloto.md`).
_exigir(
    not VERIFICACAO_POR_VIDEO,
    "VERIFICACAO_POR_VIDEO",
    "a verificação da autodeclaração por vídeo é só do desenvolvimento; o vídeo assíncrono depende "
    "de ato do Conselho Superior, de protocolo da CPVA e de Edital que o cite (P-0).",
)

# A detecção do giro do rosto (176, `FR-8021`): a do vídeo já é recusada, e esta tem pendência
# própria — a validação do tratamento no aparelho com a CPVA e o encarregado de dados, e o registro
# no relatório de impacto (P-13). A recusa é própria para não cair sozinha no dia em que a do vídeo
# for liberada.
_exigir(
    not VERIFICACAO_DETECCAO_DO_GIRO,
    "VERIFICACAO_DETECCAO_DO_GIRO",
    "a detecção do giro do rosto é só do desenvolvimento; depende da porta do piloto do vídeo "
    "(P-0) e da validação do tratamento no aparelho com a CPVA e o encarregado de dados (P-13).",
)

# A entrada institucional da gestão (106, `D-009`). **Sem provedor, a gestão continua bloqueada**:
# a página de acesso responde 503 e não oferece nada, e nenhum caminho cai para a demonstração
# (`FR-3027`). Com provedor, três recusas, cada uma nomeando a variável (`FR-3026`):
#
# - o código de teste não é implantável: o provedor simulado mora em `tests.` e responde a quem a
#   suíte mandar, sem rede e sem provedor nenhum por trás;
# - a classe que se declara de teste (`apenas_para_testes`) também não, more onde morar;
# - nome que não se importa falharia só na primeira entrada, com 500.
#
# O alcance é o mesmo que este módulo declara para a API: recusa o que sabe ser inseguro, e **não
# prova** que a classe declarada fale com o provedor do Ifes. O adaptador não deve importar modelos
# no topo do módulo, porque é importado aqui, antes de os apps existirem.
GESTAO_PROVEDOR_INSTITUCIONAL = os.getenv("GESTAO_PROVEDOR_INSTITUCIONAL", "").strip()
_CAMINHO_LDAP = "processo_seletivo.seguranca.provedores.ldap_ifes.ProvedorLDAPIfes"
_exigir(
    GESTAO_PROVEDOR_INSTITUCIONAL == _CAMINHO_LDAP,
    "GESTAO_PROVEDOR_INSTITUCIONAL",
    "produção admite somente o provedor LDAP institucional aprovado; vazio, demonstração, teste "
    "ou outra classe não constituem autenticação institucional.",
)
_modulo_ldap, _, _classe_ldap = _CAMINHO_LDAP.rpartition(".")
_exigir(
    bool(_classe_ldap and importlib.util.find_spec(_modulo_ldap)),
    "GESTAO_PROVEDOR_INSTITUCIONAL",
    "o módulo do provedor LDAP aprovado não está disponível.",
)


def _arquivo_ldap(nome):
    caminho = str(globals().get(nome, "") or "").strip()
    alvo = Path(caminho) if caminho else None
    _exigir(
        bool(alvo and alvo.is_file() and alvo.stat().st_size > 0),
        nome,
        "deve apontar para arquivo regular, legível e não vazio, montado fora do repositório.",
    )


for _nome in (
    "LDAP_IFES_CA_ARQUIVO",
    "LDAP_IFES_BIND_SENHA_ARQUIVO",
):
    _arquivo_ldap(_nome)

_ldap_uris = tuple(globals().get("LDAP_IFES_URIS", ()))
_ldap_modo_tls = globals().get("LDAP_IFES_MODO_TLS", "")
_ldap_filtro = globals().get("LDAP_IFES_FILTRO_CONTA", "")
_ldap_identificador = globals().get("LDAP_IFES_ATRIBUTO_IDENTIFICADOR", "")
_ldap_limite_login = globals().get("LDAP_IFES_LIMITE_LOGIN", 0)
_ldap_limite_origem = globals().get("LDAP_IFES_LIMITE_ORIGEM", 0)
_ldap_janela = globals().get("LDAP_IFES_JANELA_SEGUNDOS", 0)

_exigir(bool(_ldap_uris), "LDAP_IFES_URIS", "declare ao menos um endpoint protegido.")
_exigir(
    _ldap_modo_tls in {"ldaps", "starttls"},
    "LDAP_IFES_MODO_TLS",
    "use somente ldaps ou starttls.",
)
_esquema = "ldaps://" if _ldap_modo_tls == "ldaps" else "ldap://"
_exigir(
    all(
        uri.startswith(_esquema) and "@" not in uri and "?" not in uri and "#" not in uri
        for uri in _ldap_uris
    ),
    "LDAP_IFES_URIS",
    "os endpoints devem concordar com o modo TLS e não conter credencial, consulta ou fragmento.",
)
for _nome in (
    "LDAP_IFES_BASE_DN",
    "LDAP_IFES_BIND_DN",
    "LDAP_IFES_ATRIBUTO_NOME",
    "LDAP_IFES_ATRIBUTO_EMAIL",
):
    _exigir(
        bool(os.getenv(_nome, "").strip()),
        _nome,
        "deve ser declarado explicitamente com o LDAP institucional.",
    )
_exigir(
    _ldap_filtro.count("%s") == 1,
    "LDAP_IFES_FILTRO_CONTA",
    "o filtro deve conter exatamente um marcador %s para o login escapado.",
)
_exigir(
    _ldap_identificador == "objectGUID",
    "LDAP_IFES_ATRIBUTO_IDENTIFICADOR",
    "produção aceita somente o candidato aprovado pela spec; a ativação continua bloqueada até "
    "o teste guiado.",
)
for _nome in ("LDAP_IFES_TIMEOUT_CONEXAO_SEGUNDOS", "LDAP_IFES_TIMEOUT_OPERACAO_SEGUNDOS"):
    _valor = float(globals()[_nome])
    _exigir(0 < _valor <= 10, _nome, "deve ser positivo e não superar o deadline global de 10 s.")
_exigir(
    _ldap_limite_login > 0,
    "LDAP_IFES_LIMITE_LOGIN",
    "deve ser inteiro positivo e inferior ao lockout homologado.",
)
_exigir(
    _ldap_limite_origem > _ldap_limite_login,
    "LDAP_IFES_LIMITE_ORIGEM",
    "deve ser positivo e maior que o limite por login.",
)
_exigir(
    _ldap_janela > 0,
    "LDAP_IFES_JANELA_SEGUNDOS",
    "deve ser inteiro positivo e alinhado à política institucional.",
)

# As mesmas regras que o provedor aplica a cada entrada (revisão do #601). As barreiras acima dão a
# mensagem específica dos casos mais prováveis; esta fecha o resto — URI com caminho, nome de
# atributo inválido, segredo gravável —, que antes passava no boot e era recusado em toda entrada,
# com a gestão indisponível e nenhuma mensagem na inicialização (FR-8819).
# Sem Django nem model: o módulo foi escrito para rodar enquanto as settings ainda carregam.
from processo_seletivo.seguranca.provedores import configuracao_ldap as _regras_ldap  # noqa: E402

# Só com as barreiras do LDAP satisfeitas: com alguma em falta, esta repetiria a mesma variável.
try:
    _configuracao_ldap = _sem_falta_em("LDAP_") and _regras_ldap.ConfiguracaoLDAP(
        uris=_ldap_uris,
        modo_tls=str(_ldap_modo_tls),
        ca_arquivo=str(globals().get("LDAP_IFES_CA_ARQUIVO", "")),
        base_dn=str(globals().get("LDAP_IFES_BASE_DN", "")),
        filtro_conta=str(_ldap_filtro),
        atributo_identificador=str(_ldap_identificador),
        atributo_nome=str(globals().get("LDAP_IFES_ATRIBUTO_NOME", "")),
        atributo_email=str(globals().get("LDAP_IFES_ATRIBUTO_EMAIL", "")),
        bind_dn=str(globals().get("LDAP_IFES_BIND_DN", "")),
        bind_senha_arquivo=str(globals().get("LDAP_IFES_BIND_SENHA_ARQUIVO", "")),
        timeout_conexao=float(globals()["LDAP_IFES_TIMEOUT_CONEXAO_SEGUNDOS"]),
        timeout_operacao=float(globals()["LDAP_IFES_TIMEOUT_OPERACAO_SEGUNDOS"]),
    )
    if _configuracao_ldap:
        _regras_ldap.validar_configuracao(_configuracao_ldap)
        _regras_ldap.validar_arquivos(_configuracao_ldap)
except _regras_ldap.ConfiguracaoRecusada as _recusa:
    _exigir(
        False,
        _recusa.variavel,
        "o provedor LDAP recusaria esta configuração em toda entrada; corrija-a antes de subir.",
    )

# `find_spec` acima só prova o módulo do adaptador. Sem a biblioteca — ou com ela quebrada, sem a
# libldap do sistema —, toda entrada terminaria em `configuracao_recusada`.
try:
    importlib.import_module("ldap")
except ImportError:
    _exigir(
        False,
        "GESTAO_PROVEDOR_INSTITUCIONAL",
        "a biblioteca python-ldap não carrega nesta imagem; o provedor LDAP não funcionaria.",
    )

# Os prazos da sessão são decisão do usuário, e não padrão do código (107, `D-010`): a de 30/10
# é 480 e 30 minutos **declarados expressamente** em produção (P4), e por isso, com provedor,
# produção não sobe sem os dois — o padrão da base não vira valor de produção por omissão.
for _prazo in ("GESTAO_SESSAO_DURACAO_MAXIMA_MINUTOS", "GESTAO_SESSAO_INATIVIDADE_MINUTOS"):
    _valor = os.getenv(_prazo, "").strip()
    _exigir(
        _valor.isdigit() and int(_valor) > 0,
        _prazo,
        "com a entrada institucional, o prazo da sessão precisa ser declarado, em minutos "
        "inteiros e positivos (a decisão de 30/10/2026 é 480 e 30).",
    )

# O *backend* de autenticação é só o institucional (`D-008`). A base já o declara assim; a guarda é
# para quem acrescentar o `ModelBackend` — usuário e senha nesta aplicação — ou o
# `RemoteUserBackend`, que confia num cabeçalho que o cliente pode enviar.
AUTHENTICATION_BACKENDS = ["processo_seletivo.seguranca.autenticacao.BackendInstitucional"]

# A autenticação institucional é incremento próprio; até lá, produção não sobe.
API_AUTHENTICATION_CLASSES = [
    v.strip() for v in os.getenv("API_AUTHENTICATION_CLASSES", "").split(",") if v.strip()
]
_exigir(
    bool(API_AUTHENTICATION_CLASSES),
    "API_AUTHENTICATION_CLASSES",
    "deve declarar explicitamente a autenticação institucional; sem ela não há fronteira de "
    "segurança e o backend autoriza contra permissões que o próprio cliente declara.",
)
_recusadas = [
    classe
    for classe in API_AUTHENTICATION_CLASSES
    if classe.startswith(MODULO_DE_DESENVOLVIMENTO) or classe in ESQUEMAS_NAO_INSTITUCIONAIS
]
_exigir(
    not _recusadas,
    "API_AUTHENTICATION_CLASSES",
    f"{', '.join(_recusadas)} não autentica contra o diretório institucional. O adaptador de "
    "desenvolvimento aceita identidade e permissões declaradas pelo próprio cliente; os esquemas "
    "do DRF autenticam contra esta aplicação, não contra o Ifes.",
)
for _classe in API_AUTHENTICATION_CLASSES:
    if _classe in _recusadas:
        continue
    # Nome inexistente falharia só na primeira requisição autenticada, em produção, com 500.
    try:
        import_string(_classe)
    except ImportError as _erro:
        _exigir(False, "API_AUTHENTICATION_CLASSES", f"{_classe} não pôde ser importada ({_erro}).")
REST_FRAMEWORK = {**REST_FRAMEWORK, "DEFAULT_AUTHENTICATION_CLASSES": API_AUTHENTICATION_CLASSES}

_exigir(
    DATABASES["default"]["PASSWORD"],
    "DB_RUNTIME_PASSWORD",
    "o usuário de runtime do banco precisa de senha em produção.",
)

# Transporte: o SecurityMiddleware já está na cadeia; aqui só se liga o que ele fiscaliza.
SECURE_SSL_REDIRECT = _booleano("DJANGO_SECURE_SSL_REDIRECT")
SECURE_HSTS_SECONDS = int(os.getenv("DJANGO_SECURE_HSTS_SECONDS", "31536000"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = _booleano("DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS")
SECURE_HSTS_PRELOAD = _booleano("DJANGO_SECURE_HSTS_PRELOAD")
SECURE_CONTENT_TYPE_NOSNIFF = True
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = "Lax"
X_FRAME_OPTIONS = "DENY"

_exigir(
    SECURE_SSL_REDIRECT and SECURE_HSTS_SECONDS >= 31536000,
    "DJANGO_SECURE_SSL_REDIRECT/DJANGO_SECURE_HSTS_SECONDS",
    "produção exige HTTPS obrigatório e HSTS de ao menos um ano; desligá-los é decisão "
    "explícita de quem opera, não padrão.",
)

# Atrás de proxy institucional, o cabeçalho é a única evidência de que a origem foi HTTPS.
if os.getenv("DJANGO_TRUST_PROXY_SSL_HEADER", "false").lower() == "true":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Os comunicados do Edital (192, FR-9480, FR-9481) e a suspensão e a retomada das inscrições (194,
# FR-9692): **ligados em produção desde 17/12/2026**, por decisão do usuário registrada em
# `doc/liberacao-dos-comunicados-2026-12-16.md`. Até ali o padrão daqui era `false`, à espera da L-1
# (a suspensão real, que a 194 trouxe) e da L-2 (o risco da G-2, aceito por escrito, e estendido ao
# motivo da suspensão). A variável continua: desligar é ato de quem implanta, e desligada a
# suspensão some só da gestão — a já publicada continua parando o recebimento (FR-9693).
COMUNICADOS_DO_EDITAL = _booleano("COMUNICADOS_DO_EDITAL", "true")
SUSPENSAO_DAS_INSCRICOES = _booleano("SUSPENSAO_DAS_INSCRICOES", "true")

# A renúncia à vaga (208, FR-11280, FR-11281): **desligada em produção** até a Procuradoria e o
# Cefor responderem às perguntas marcadas com ● na spec. Ligar é ato de quem implanta, e exige citar
# o registro das respostas: uma variável só se ligaria por engano, e o ato que ela libera é
# definitivo para a pessoa.
RENUNCIA_A_VAGA = _booleano("RENUNCIA_A_VAGA", "false")
RENUNCIA_A_VAGA_VALIDACAO = os.getenv("RENUNCIA_A_VAGA_VALIDACAO", "").strip()
_exigir(
    not RENUNCIA_A_VAGA or bool(RENUNCIA_A_VAGA_VALIDACAO),
    "RENUNCIA_A_VAGA_VALIDACAO",
    "ligar a renúncia à vaga em produção exige a referência do registro das validações "
    "institucionais (PN-1 a PN-4 e PN-6 da spec 208).",
)

# A central de captação (232, FR-13413): **desligada em produção** até o Ifes responder se a meta é
# oficial, se a procura pode ficar à vista durante as inscrições e se os municípios podem ir à
# televisão. A meta de uma por vaga se confundiria com o marco anterior a ela.
CENTRAL_DE_CAPTACAO = _booleano("CENTRAL_DE_CAPTACAO", "false")
_exigir(
    not CENTRAL_DE_CAPTACAO or CENTRAL_DE_CAPTACAO_INSCRICOES_POR_VAGA > 1,  # noqa: F405
    "CENTRAL_DE_CAPTACAO_INSCRICOES_POR_VAGA",
    "a meta da central de captação é um número inteiro a partir de 2.",
)
_chave_da_central = CENTRAL_DE_CAPTACAO_CHAVE_ARQUIVO if CENTRAL_DE_CAPTACAO else ""  # noqa: F405
if _chave_da_central:
    try:
        _chave_lida = Path(_chave_da_central).read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError):
        _chave_lida = ""
    _exigir(
        len(_chave_lida) >= 32,
        "CENTRAL_DE_CAPTACAO_CHAVE_ARQUIVO",
        "deve apontar para arquivo legível, fora do repositório, com 32 caracteres ou mais.",
    )

# A integração com o ifes-ads (210, D-011). **Desligada por padrão**, como na base, e nada é exigido
# enquanto estiver. Ligada, a configuração errada aparece na subida, e não no primeiro minuto do
# timer: endereço `https://` sem credencial, arquivo do segredo regular e não vazio, fora do
# repositório, e marco ISO 8601 com fuso. Ligar em produção espera a menção na política de
# privacidade institucional do Ifes (FR-11427), que a configuração não tem como conferir.
INTEGRACAO_IFES_ADS = _booleano("INTEGRACAO_IFES_ADS", "false")
if INTEGRACAO_IFES_ADS:
    from datetime import datetime as _datetime

    _url_ifes_ads = os.getenv("INTEGRACAO_IFES_ADS_URL", "").strip()
    _exigir(
        _url_ifes_ads.startswith("https://")
        and "@" not in _url_ifes_ads
        and "?" not in _url_ifes_ads
        and "#" not in _url_ifes_ads,
        "INTEGRACAO_IFES_ADS_URL",
        "ligar a integração com o ifes-ads exige o endereço https:// do endpoint, sem credencial, "
        "consulta ou fragmento.",
    )
    _segredo_ifes_ads = os.getenv("INTEGRACAO_IFES_ADS_SEGREDO_ARQUIVO", "").strip()
    _alvo_ifes_ads = Path(_segredo_ifes_ads) if _segredo_ifes_ads else None
    _exigir(
        bool(_alvo_ifes_ads and _alvo_ifes_ads.is_file() and _alvo_ifes_ads.stat().st_size > 0),
        "INTEGRACAO_IFES_ADS_SEGREDO_ARQUIVO",
        "deve apontar para arquivo regular, legível e não vazio, montado fora do repositório.",
    )
    try:
        _desde_ifes_ads = _datetime.fromisoformat(
            os.getenv("INTEGRACAO_IFES_ADS_DESDE", "").strip()
        )
    except ValueError:
        _desde_ifes_ads = None
    _exigir(
        _desde_ifes_ads is not None and _desde_ifes_ads.tzinfo is not None,
        "INTEGRACAO_IFES_ADS_DESDE",
        "declare o marco de início em ISO 8601 com fuso, anterior à primeira publicação.",
    )

if _faltas:
    _linhas = [f"{variavel}: {motivo}" for variavel, motivo in _faltas]
    raise ImproperlyConfigured(
        _linhas[0]
        if len(_linhas) == 1
        else f"{len(_linhas)} faltas de configuração:\n- " + "\n- ".join(_linhas)
    )
