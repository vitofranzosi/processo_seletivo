"""FR-016 a FR-018 da 003: produção não sobe insegura.

Cada pressuposto de segurança vira precondição de inicialização. O teste carrega o módulo de
produção com variáveis de ambiente controladas e verifica que a falta ou o valor inseguro de
cada uma impede o processo de iniciar, nomeando a variável a corrigir.
"""

import atexit
import importlib
import os
import pathlib
import sys
import tempfile
from unittest import mock

import pytest
from django.core.exceptions import ImproperlyConfigured


def _segredo_somente_leitura():
    """O segredo sintético do boot, fora da árvore e sem escrita para ninguém.

    Desde a revisão do #601 o boot aplica as regras de arquivo do provedor, que recusam segredo
    gravável. Este arquivo apontava para o próprio teste, que no contêiner montado do Docker Desktop
    aparece como 0777 e gravável — o ambiente mínimo deixaria de subir por razão do host.
    """
    descritor, caminho = tempfile.mkstemp(prefix="segredo-ldap-sintetico-")
    with os.fdopen(descritor, "w") as arquivo:
        arquivo.write("segredo-sintetico")
    os.chmod(caminho, 0o400)
    atexit.register(lambda: os.path.exists(caminho) and os.remove(caminho))
    return caminho


SEGREDO_SINTETICO = _segredo_somente_leitura()

CHAVE_VALIDA = "8f2a-Kq7!zR3wLpX9nB6vT1yU4sE0mHdC5gJiOaZrQ2fW.tYuNbVcXlPkMjHgFdSa"
AMBIENTE_MINIMO = {
    "DJANGO_SECRET_KEY": CHAVE_VALIDA,
    "DJANGO_ALLOWED_HOSTS": "processos.cefor.ifes.edu.br",
    # Classe real e importável: a barreira exige que exista, e um nome fictício aqui esconderia
    # justamente a falha que ela passou a detectar.
    "API_AUTHENTICATION_CLASSES": "rest_framework.authentication.RemoteUserAuthentication",
    "DB_RUNTIME_PASSWORD": "segredo-do-runtime",
    # A 009 acrescenta uma precondição de armazenamento: absoluta e fora da árvore do código.
    "ARQUIVOS_CANDIDATOS_RAIZ": "/var/lib/processo-seletivo/arquivos",
    # A 010 acrescenta o canal de e-mail. Sem mecanismo que entregue, o código de acesso do
    # candidato fica no log do servidor — e sem remetente ele não sai. Mecanismo real aqui porque
    # o ambiente mínimo é o que **deve** subir; os que não entregam são exercidos abaixo.
    "DJANGO_EMAIL_BACKEND": "django.core.mail.backends.smtp.EmailBackend",
    "DEFAULT_FROM_EMAIL": "nao-responda@cefor.ifes.edu.br",
    # O backend SMTP sem servidor subia e só falhava no primeiro envio (073, `FR-1660`).
    "EMAIL_HOST": "smtp.cefor.ifes.edu.br",
    # A topologia precisa ser declarada: nenhum padrão serve para as duas (ver `production.py`).
    "PORTAL_ATRAS_DE_PROXY": "true",
    # Duas telas mandam procurar o atendimento; sem esta variável elas não dizem qual.
    "PORTAL_ATENDIMENTO": "selecao@cefor.ifes.edu.br",
    # A 186 torna o LDAP direto a única entrada da gestão em produção. Estes valores são
    # estritamente sintéticos; o módulo só valida estrutura/arquivos e não abre rede no boot.
    "GESTAO_PROVEDOR_INSTITUCIONAL": (
        "processo_seletivo.seguranca.provedores.ldap_ifes.ProvedorLDAPIfes"
    ),
    "LDAP_IFES_URIS": "ldaps://ldap.example.test",
    "LDAP_IFES_MODO_TLS": "ldaps",
    "LDAP_IFES_CA_ARQUIVO": str(pathlib.Path(__file__).resolve()),
    "LDAP_IFES_BASE_DN": "dc=example,dc=test",
    "LDAP_IFES_FILTRO_CONTA": "(uid=%s)",
    "LDAP_IFES_ATRIBUTO_IDENTIFICADOR": "objectGUID",
    "LDAP_IFES_ATRIBUTO_NOME": "displayName",
    "LDAP_IFES_ATRIBUTO_EMAIL": "mail",
    "LDAP_IFES_BIND_DN": "cn=servico,dc=example,dc=test",
    "LDAP_IFES_BIND_SENHA_ARQUIVO": SEGREDO_SINTETICO,
    "LDAP_IFES_TIMEOUT_CONEXAO_SEGUNDOS": "3",
    "LDAP_IFES_TIMEOUT_OPERACAO_SEGUNDOS": "3",
    "LDAP_IFES_LIMITE_LOGIN": "5",
    "LDAP_IFES_LIMITE_ORIGEM": "30",
    "LDAP_IFES_JANELA_SEGUNDOS": "900",
    "GESTAO_SESSAO_DURACAO_MAXIMA_MINUTOS": "480",
    "GESTAO_SESSAO_INATIVIDADE_MINUTOS": "30",
}
RAIZ_DO_CODIGO = pathlib.Path(__file__).resolve().parents[1]
ADAPTADOR_PROVISORIO = (
    "processo_seletivo.seguranca.api.authentication.InstitutionalBearerAuthentication"
)
INSTITUCIONAL = "rest_framework.authentication.RemoteUserAuthentication"


# Os prazos da sessão institucional que produção exige com provedor (107, `FR-3124`). Os valores
# são quaisquer: o que se prova aqui é a exigência, e não a decisão, que é do usuário.
PRAZOS_DECLARADOS = {
    "GESTAO_SESSAO_DURACAO_MAXIMA_MINUTOS": "480",
    "GESTAO_SESSAO_INATIVIDADE_MINUTOS": "30",
}


def _carregar(**alteracoes):
    """Recarrega a configuração de produção sob o ambiente informado.

    `base` precisa ser recarregado antes: `production` a importa do `sys.modules` e leria os
    valores da carga anterior, não os deste cenário.
    """
    ambiente = {**AMBIENTE_MINIMO, **alteracoes}
    ambiente = {chave: valor for chave, valor in ambiente.items() if valor is not None}
    with mock.patch.dict(os.environ, ambiente, clear=True):
        importlib.reload(importlib.import_module("config.settings.base"))
        return importlib.reload(importlib.import_module("config.settings.production"))


@pytest.fixture(autouse=True)
def restaurar_configuracao():
    """Devolve os módulos ao ambiente real do processo, para não contaminar os demais testes."""
    yield
    importlib.reload(importlib.import_module("config.settings.base"))


def test_ambiente_completo_carrega_com_transporte_seguro():
    producao = _carregar()
    assert producao.DEBUG is False
    assert producao.ALLOWED_HOSTS == ["processos.cefor.ifes.edu.br"]
    # O link do lembrete e do comprovante da convocação, que nascem sem requisição (213).
    assert producao.ENDERECO_DO_PORTAL == "https://processos.cefor.ifes.edu.br"
    assert producao.SECURE_SSL_REDIRECT is True
    assert producao.SECURE_HSTS_SECONDS >= 31536000
    assert producao.SESSION_COOKIE_SECURE is True
    assert producao.CSRF_COOKIE_SECURE is True
    assert producao.X_FRAME_OPTIONS == "DENY"
    assert producao.REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"] == [INSTITUCIONAL]
    # A marca que `seed_demo` consulta antes de gravar Edital fictício (auditoria de 30/10). Só a
    # produção a liga; a base a declara desligada, para que desenvolvimento e teste não precisem.
    assert producao.AMBIENTE_DE_PRODUCAO is True
    assert importlib.import_module("config.settings.base").AMBIENTE_DE_PRODUCAO is False


def test_producao_nasce_sem_a_fonte_de_demonstracao():
    """Sem variável nenhuma, a fonte de demonstração está fora do vocabulário (046, `FR-757`).

    O padrão é o que decide, e não a recusa: se a base nascesse com ela ligada, produção só subiria
    com uma variável a mais declarando o contrário — e a barreira viraria uma armadilha de
    implantação em vez de uma garantia.
    """
    assert _carregar().SORTEIO_FONTE_DE_DEMONSTRACAO is False


def test_os_cenarios_de_treinamento_vem_desligados_por_padrao():
    """A chave dos cenários (134, FR-4601) nasce desligada, pela mesma razão da fonte acima."""
    assert _carregar().CENARIOS_DE_TREINAMENTO is False


def test_os_comunicados_e_a_suspensao_vem_ligados_em_producao():
    """As chaves da 192 (FR-9481) e da 194 (FR-9692), ligadas em produção desde 17/12.

    Até ali o padrão de produção era o inverso, e era a condição de liberação feita verificável. O
    registro de L-1 e L-2 em `doc/liberacao-dos-comunicados-2026-12-16.md` virou o padrão; desligar
    continua sendo ato explícito de quem implanta.
    """
    configuracao = _carregar()
    assert configuracao.COMUNICADOS_DO_EDITAL is True
    assert configuracao.SUSPENSAO_DAS_INSCRICOES is True
    desligada = _carregar(COMUNICADOS_DO_EDITAL="false", SUSPENSAO_DAS_INSCRICOES="false")
    assert desligada.COMUNICADOS_DO_EDITAL is False
    assert desligada.SUSPENSAO_DAS_INSCRICOES is False


def test_a_renuncia_a_vaga_vem_desligada_e_so_liga_com_a_referencia_das_validacoes():
    """A chave da 208 (FR-11280, FR-11281, SC-5010)."""
    assert _carregar().RENUNCIA_A_VAGA is False
    with pytest.raises(ImproperlyConfigured, match="RENUNCIA_A_VAGA_VALIDACAO"):
        _carregar(RENUNCIA_A_VAGA="true")
    with pytest.raises(ImproperlyConfigured, match="RENUNCIA_A_VAGA_VALIDACAO"):
        _carregar(RENUNCIA_A_VAGA="true", RENUNCIA_A_VAGA_VALIDACAO="   ")
    ligada = _carregar(RENUNCIA_A_VAGA="true", RENUNCIA_A_VAGA_VALIDACAO="Parecer 1/2027")
    assert ligada.RENUNCIA_A_VAGA is True


def test_a_central_de_captacao_vem_desligada_e_a_meta_comeca_em_duas_por_vaga():
    """As chaves da 232 (FR-13405, FR-13413)."""
    assert _carregar().CENTRAL_DE_CAPTACAO is False
    ligada = _carregar(CENTRAL_DE_CAPTACAO="true")
    assert (ligada.CENTRAL_DE_CAPTACAO, ligada.CENTRAL_DE_CAPTACAO_INSCRICOES_POR_VAGA) == (True, 4)
    with pytest.raises(ImproperlyConfigured, match="CENTRAL_DE_CAPTACAO_INSCRICOES_POR_VAGA"):
        _carregar(CENTRAL_DE_CAPTACAO="true", CENTRAL_DE_CAPTACAO_INSCRICOES_POR_VAGA="1")


def test_a_central_ligada_exige_o_nome_publico_do_portal():
    """O link do convite (233, FR-13503) não abriria fora do servidor."""
    interno = {"DJANGO_ALLOWED_HOSTS": "gps.intranet.local", "AVISOS_AOS_CANDIDATOS": "false"}
    assert _carregar(**interno).ENDERECO_DO_PORTAL == ""
    with pytest.raises(ImproperlyConfigured, match="DJANGO_ALLOWED_HOSTS"):
        _carregar(CENTRAL_DE_CAPTACAO="true", **interno)


def test_a_chave_da_televisao_e_conferida_na_subida(tmp_path):
    """FR-13444: só quando a central está ligada e há arquivo apontado."""
    arquivo = tmp_path / "central.chave"
    com = {"CENTRAL_DE_CAPTACAO_CHAVE_ARQUIVO": str(arquivo)}
    assert _carregar(**com).CENTRAL_DE_CAPTACAO is False
    for conteudo in (None, "curta"):
        if conteudo is not None:
            arquivo.write_text(conteudo, encoding="utf-8")
        with pytest.raises(ImproperlyConfigured, match="CENTRAL_DE_CAPTACAO_CHAVE_ARQUIVO"):
            _carregar(CENTRAL_DE_CAPTACAO="true", **com)
    arquivo.write_text("c" * 64, encoding="utf-8")
    assert _carregar(CENTRAL_DE_CAPTACAO="true", **com).CENTRAL_DE_CAPTACAO is True


def _integracao_ifes_ads(tmp_path, **alteracoes):
    segredo = tmp_path / "integracao-ifes-ads.segredo"
    segredo.write_text("s" * 48, encoding="utf-8")
    return {
        "INTEGRACAO_IFES_ADS": "true",
        "INTEGRACAO_IFES_ADS_URL": "https://ads.ifes.edu.br/api/v1/processo-seletivo/eventos/",
        "INTEGRACAO_IFES_ADS_SEGREDO_ARQUIVO": str(segredo),
        "INTEGRACAO_IFES_ADS_DESDE": "2027-01-04T00:00:00-03:00",
        **alteracoes,
    }


def test_a_integracao_com_o_ifes_ads_vem_desligada_e_liga_com_os_tres_itens(tmp_path):
    """A chave da 210 (FR-11421, FR-11422): desligada por padrão, e ligada só com o que precisa."""
    assert _carregar().INTEGRACAO_IFES_ADS is False
    ligada = _carregar(**_integracao_ifes_ads(tmp_path))
    assert ligada.INTEGRACAO_IFES_ADS is True
    assert (
        ligada.INTEGRACAO_IFES_ADS_URL
        == "https://ads.ifes.edu.br/api/v1/processo-seletivo/eventos/"
    )


@pytest.mark.parametrize(
    ("alteracoes", "variavel"),
    [
        ({"INTEGRACAO_IFES_ADS_URL": None}, "INTEGRACAO_IFES_ADS_URL"),
        ({"INTEGRACAO_IFES_ADS_URL": "http://ads.ifes.edu.br/"}, "INTEGRACAO_IFES_ADS_URL"),
        ({"INTEGRACAO_IFES_ADS_URL": "https://u:s@ads.ifes.edu.br/"}, "INTEGRACAO_IFES_ADS_URL"),
        ({"INTEGRACAO_IFES_ADS_URL": "https://ads.ifes.edu.br/?k=1"}, "INTEGRACAO_IFES_ADS_URL"),
        ({"INTEGRACAO_IFES_ADS_SEGREDO_ARQUIVO": None}, "INTEGRACAO_IFES_ADS_SEGREDO_ARQUIVO"),
        (
            {"INTEGRACAO_IFES_ADS_SEGREDO_ARQUIVO": "/nao/existe/segredo"},
            "INTEGRACAO_IFES_ADS_SEGREDO_ARQUIVO",
        ),
        ({"INTEGRACAO_IFES_ADS_DESDE": None}, "INTEGRACAO_IFES_ADS_DESDE"),
        ({"INTEGRACAO_IFES_ADS_DESDE": "amanhã"}, "INTEGRACAO_IFES_ADS_DESDE"),
        ({"INTEGRACAO_IFES_ADS_DESDE": "2027-01-04T00:00:00"}, "INTEGRACAO_IFES_ADS_DESDE"),
    ],
)
def test_a_integracao_com_o_ifes_ads_ligada_e_incompleta_impede_a_inicializacao(
    tmp_path, alteracoes, variavel
):
    with pytest.raises(ImproperlyConfigured, match=variavel):
        _carregar(**_integracao_ifes_ads(tmp_path, **alteracoes))


def test_o_segredo_vazio_do_ifes_ads_impede_a_inicializacao(tmp_path):
    vazio = tmp_path / "vazio"
    vazio.write_text("", encoding="utf-8")
    with pytest.raises(ImproperlyConfigured, match="INTEGRACAO_IFES_ADS_SEGREDO_ARQUIVO") as recusa:
        _carregar(**_integracao_ifes_ads(tmp_path, INTEGRACAO_IFES_ADS_SEGREDO_ARQUIVO=str(vazio)))
    assert "s" * 48 not in str(recusa.value)


def test_o_aviso_do_desfecho_vem_ligado_em_producao_e_se_desliga_sozinho():
    """156, FR-6437, emendada em 26/12/2026 por decisão do usuário."""
    assert _carregar().AVISOS_DE_DESFECHO is True
    desligada = _carregar(AVISOS_DE_DESFECHO="false")
    assert (desligada.AVISOS_DE_DESFECHO, desligada.AVISOS_AOS_CANDIDATOS) == (False, True)


@pytest.mark.parametrize(
    "hosts",
    [
        "selecoes.ifes.edu.br,localhost",
        "localhost,127.0.0.1,selecoes.ifes.edu.br",
        "10.0.0.7,.ifes.edu.br,gps.localhost,app,selecoes.ifes.edu.br,outro.ifes.edu.br",
        "vm.interno,gps.localdomain,APP.LOCALHOST,gps.lan,SELECOES.ifes.edu.br",
    ],
)
def test_o_link_dos_e_mails_automaticos_usa_o_primeiro_nome_publico(hosts):
    producao = _carregar(DJANGO_ALLOWED_HOSTS=hosts)
    assert producao.ENDERECO_DO_PORTAL == "https://selecoes.ifes.edu.br"


def test_com_os_avisos_desligados_o_nome_publico_nao_se_exige():
    _carregar(DJANGO_ALLOWED_HOSTS="localhost,127.0.0.1", AVISOS_AOS_CANDIDATOS="false")


@pytest.mark.parametrize(
    ("alteracoes", "variavel"),
    [
        ({"DJANGO_SECRET_KEY": None}, "DJANGO_SECRET_KEY"),
        ({"DJANGO_SECRET_KEY": "unsafe-development-key"}, "DJANGO_SECRET_KEY"),
        ({"DJANGO_SECRET_KEY": "curta-demais"}, "DJANGO_SECRET_KEY"),
        ({"DJANGO_SECRET_KEY": "a" * 60}, "DJANGO_SECRET_KEY"),
        ({"DJANGO_SECRET_KEY": f"django-insecure-{CHAVE_VALIDA}"}, "DJANGO_SECRET_KEY"),
        ({"DJANGO_ALLOWED_HOSTS": None}, "DJANGO_ALLOWED_HOSTS"),
        ({"DJANGO_ALLOWED_HOSTS": "*"}, "DJANGO_ALLOWED_HOSTS"),
        # Sem nome público, o link dos e-mails automáticos não abriria para ninguém (213).
        ({"DJANGO_ALLOWED_HOSTS": "localhost,127.0.0.1,10.0.0.7"}, "DJANGO_ALLOWED_HOSTS"),
        ({"DJANGO_ALLOWED_HOSTS": "vm.interno,app.internal,ps.local"}, "DJANGO_ALLOWED_HOSTS"),
        ({"API_AUTHENTICATION_CLASSES": None}, "API_AUTHENTICATION_CLASSES"),
        ({"API_AUTHENTICATION_CLASSES": ADAPTADOR_PROVISORIO}, "API_AUTHENTICATION_CLASSES"),
        (
            {"API_AUTHENTICATION_CLASSES": "rest_framework.authentication.BasicAuthentication"},
            "API_AUTHENTICATION_CLASSES",
        ),
        (
            {"API_AUTHENTICATION_CLASSES": "rest_framework.authentication.SessionAuthentication"},
            "API_AUTHENTICATION_CLASSES",
        ),
        (
            {"API_AUTHENTICATION_CLASSES": "processo_seletivo.seguranca.nao.Existe"},
            "API_AUTHENTICATION_CLASSES",
        ),
        ({"INTERFACE_SELETOR_IDENTIDADE": "true"}, "INTERFACE_SELETOR_IDENTIDADE"),
        # Os dois eixos de identidade têm a mesma barreira, e o do candidato não é menos grave:
        # uma inscrição atribuída a quem se declarou candidato não vale nada.
        ({"PORTAL_IDENTIDADE_DEMO": "true"}, "PORTAL_IDENTIDADE_DEMO"),
        # A terceira demonstração (046, `FR-758`): a fonte do sorteio de semente fixa. Um sorteio
        # publicado com ela teria o resultado conhecido antes da extração.
        ({"SORTEIO_FONTE_DE_DEMONSTRACAO": "true"}, "SORTEIO_FONTE_DE_DEMONSTRACAO"),
        # Os cenários de treinamento (134, FR-4601): publicam Editais fictícios, irreversíveis.
        ({"CENARIOS_DE_TREINAMENTO": "true"}, "CENARIOS_DE_TREINAMENTO"),
        ({"ARQUIVOS_CANDIDATOS_RAIZ": None}, "ARQUIVOS_CANDIDATOS_RAIZ"),
        ({"ARQUIVOS_CANDIDATOS_RAIZ": "arquivos-dos-candidatos"}, "ARQUIVOS_CANDIDATOS_RAIZ"),
        (
            {"ARQUIVOS_CANDIDATOS_RAIZ": str(RAIZ_DO_CODIGO / "arquivos")},
            "ARQUIVOS_CANDIDATOS_RAIZ",
        ),
        ({"DB_RUNTIME_PASSWORD": None}, "DB_RUNTIME_PASSWORD"),
        ({"DJANGO_SECURE_SSL_REDIRECT": "false"}, "DJANGO_SECURE_SSL_REDIRECT"),
        ({"DJANGO_SECURE_HSTS_SECONDS": "60"}, "DJANGO_SECURE_HSTS_SECONDS"),
        # A 010: cada mecanismo que se sabe não entregar, um a um. Não é excesso — a lista é a
        # barreira, e um mecanismo que entrasse na plataforma sem entrar aqui passaria calado.
        (
            {"DJANGO_EMAIL_BACKEND": "django.core.mail.backends.console.EmailBackend"},
            "DJANGO_EMAIL_BACKEND",
        ),
        (
            {"DJANGO_EMAIL_BACKEND": "django.core.mail.backends.dummy.EmailBackend"},
            "DJANGO_EMAIL_BACKEND",
        ),
        (
            {"DJANGO_EMAIL_BACKEND": "django.core.mail.backends.locmem.EmailBackend"},
            "DJANGO_EMAIL_BACKEND",
        ),
        (
            {"DJANGO_EMAIL_BACKEND": "django.core.mail.backends.filebased.EmailBackend"},
            "DJANGO_EMAIL_BACKEND",
        ),
        # O correio de homologação entrega de verdade só a uma lista: em produção, candidato fora
        # dela ficaria sem código de acesso.
        (
            {
                "DJANGO_EMAIL_BACKEND": (
                    "processo_seletivo.shared.correio_de_homologacao.EmailBackend"
                ),
                "CORREIO_COLETOR_HOST": "correio",
            },
            "DJANGO_EMAIL_BACKEND",
        ),
        ({"DEFAULT_FROM_EMAIL": None}, "DEFAULT_FROM_EMAIL"),
        ({"DEFAULT_FROM_EMAIL": "   "}, "DEFAULT_FROM_EMAIL"),
        # A 073: o backend SMTP sem servidor. O primeiro envio falhava com "please run connect()
        # first", que não diz qual variável faltava.
        ({"EMAIL_HOST": None}, "EMAIL_HOST"),
        ({"EMAIL_HOST": "   "}, "EMAIL_HOST"),
        # Não declarar é o caso perigoso, e é o padrão de quem não sabe que precisa declarar.
        ({"PORTAL_ATRAS_DE_PROXY": None}, "PORTAL_ATRAS_DE_PROXY"),
        ({"PORTAL_ATRAS_DE_PROXY": "sim"}, "PORTAL_ATRAS_DE_PROXY"),
        ({"PORTAL_ATRAS_DE_PROXY": ""}, "PORTAL_ATRAS_DE_PROXY"),
        # Sem canal de atendimento declarado, duas telas do candidato viram beco sem saída.
        ({"PORTAL_ATENDIMENTO": None}, "PORTAL_ATENDIMENTO"),
        ({"PORTAL_ATENDIMENTO": "   "}, "PORTAL_ATENDIMENTO"),
        ({"GESTAO_PROVEDOR_INSTITUCIONAL": None}, "GESTAO_PROVEDOR_INSTITUCIONAL"),
        ({"LDAP_IFES_URIS": None}, "LDAP_IFES_URIS"),
        ({"LDAP_IFES_URIS": "ldap://ldap.example.test"}, "LDAP_IFES_URIS"),
        ({"LDAP_IFES_URIS": "ldaps://usuario@ldap.example.test"}, "LDAP_IFES_URIS"),
        ({"LDAP_IFES_MODO_TLS": "claro"}, "LDAP_IFES_MODO_TLS"),
        ({"LDAP_IFES_CA_ARQUIVO": None}, "LDAP_IFES_CA_ARQUIVO"),
        ({"LDAP_IFES_CA_ARQUIVO": "/nao/existe/ca.pem"}, "LDAP_IFES_CA_ARQUIVO"),
        ({"LDAP_IFES_BASE_DN": None}, "LDAP_IFES_BASE_DN"),
        ({"LDAP_IFES_FILTRO_CONTA": "(uid=fixo)"}, "LDAP_IFES_FILTRO_CONTA"),
        ({"LDAP_IFES_FILTRO_CONTA": "(|(uid=%s)(mail=%s))"}, "LDAP_IFES_FILTRO_CONTA"),
        ({"LDAP_IFES_ATRIBUTO_IDENTIFICADOR": "uid"}, "LDAP_IFES_ATRIBUTO_IDENTIFICADOR"),
        ({"LDAP_IFES_ATRIBUTO_NOME": None}, "LDAP_IFES_ATRIBUTO_NOME"),
        ({"LDAP_IFES_ATRIBUTO_EMAIL": None}, "LDAP_IFES_ATRIBUTO_EMAIL"),
        ({"LDAP_IFES_BIND_DN": None}, "LDAP_IFES_BIND_DN"),
        ({"LDAP_IFES_BIND_SENHA_ARQUIVO": None}, "LDAP_IFES_BIND_SENHA_ARQUIVO"),
        ({"LDAP_IFES_TIMEOUT_CONEXAO_SEGUNDOS": "0"}, "LDAP_IFES_TIMEOUT_CONEXAO_SEGUNDOS"),
        ({"LDAP_IFES_TIMEOUT_OPERACAO_SEGUNDOS": "11"}, "LDAP_IFES_TIMEOUT_OPERACAO_SEGUNDOS"),
        ({"LDAP_IFES_LIMITE_LOGIN": "0"}, "LDAP_IFES_LIMITE_LOGIN"),
        ({"LDAP_IFES_LIMITE_ORIGEM": "5"}, "LDAP_IFES_LIMITE_ORIGEM"),
        ({"LDAP_IFES_JANELA_SEGUNDOS": "0"}, "LDAP_IFES_JANELA_SEGUNDOS"),
        # Revisão do #601: o que o provedor recusaria em toda entrada não sobe mais em silêncio.
        ({"LDAP_IFES_URIS": "ldaps://ldap.example.test/dc=example"}, "LDAP_IFES_URIS"),
        ({"LDAP_IFES_URIS": "ldaps://ldap.example.test:porta"}, "LDAP_IFES_URIS"),
        ({"LDAP_IFES_ATRIBUTO_NOME": "display name"}, "LDAP_IFES_ATRIBUTO_NOME"),
        ({"LDAP_IFES_ATRIBUTO_EMAIL": "mail;binary"}, "LDAP_IFES_ATRIBUTO_EMAIL"),
        # O assistente (071): em produção, só com o serviço local, e com o tempo-limite abaixo do
        # servidor de aplicação (`FR-1503`, `FR-1500`) — **desde a 170, com o piloto desligado**:
        # basta o serviço declarado, porque a decisão de ligar está na interface (FR-7505).
        ({"ASSISTENTE_SERVICO": "openrouter"}, "ASSISTENTE_SERVICO"),
        (
            {"ASSISTENTE_SERVICO": "ollama", "ASSISTENTE_TEMPO_LIMITE_SEGUNDOS": "115"},
            "ASSISTENTE_TEMPO_LIMITE_SEGUNDOS",
        ),
        # O atalho de demonstração do piloto (170, FR-7506): em produção, o piloto se liga pelo ato.
        ({"ASSISTENTE_PILOTO": "true", "ASSISTENTE_SERVICO": "ollama"}, "ASSISTENTE_PILOTO"),
        # O assistente na página pública é só do desenvolvimento local (074, `FR-1683`).
        ({"ASSISTENTE_NA_PAGINA_DO_EDITAL": "true"}, "ASSISTENTE_NA_PAGINA_DO_EDITAL"),
        # A verificação por vídeo é só do desenvolvimento (166, `FR-7101`, SC-2376): a porta do
        # piloto é um PR revisado, depois da P-0, e não uma variável.
        ({"VERIFICACAO_POR_VIDEO": "true"}, "VERIFICACAO_POR_VIDEO"),
        # A detecção do giro tem recusa própria (176, `FR-8021`): ela não cai sozinha no dia em que
        # a do vídeo for liberada, porque depende também da P-13.
        ({"VERIFICACAO_DETECCAO_DO_GIRO": "true"}, "VERIFICACAO_DETECCAO_DO_GIRO"),
    ],
)
def test_configuracao_insegura_impede_a_inicializacao(alteracoes, variavel):
    with pytest.raises(ImproperlyConfigured) as recusa:
        _carregar(**alteracoes)
    assert variavel in str(recusa.value)


def test_sem_python_ldap_producao_nao_sobe():
    """Revisão do #601: `find_spec` provava só o adaptador, e a biblioteca podia faltar."""
    with (
        mock.patch.dict(sys.modules, {"ldap": None}),
        pytest.raises(ImproperlyConfigured) as recusa,
    ):
        _carregar()
    assert "python-ldap" in str(recusa.value)


@pytest.mark.skipif(os.name == "nt", reason="a permissão de escrita por bits é de POSIX")
def test_segredo_gravavel_impede_a_inicializacao(tmp_path):
    gravavel = tmp_path / "segredo-gravavel"
    gravavel.write_text("segredo-sintetico")
    gravavel.chmod(0o666)
    with pytest.raises(ImproperlyConfigured) as recusa:
        _carregar(LDAP_IFES_BIND_SENHA_ARQUIVO=str(gravavel))
    assert "LDAP_IFES_BIND_SENHA_ARQUIVO" in str(recusa.value)


# A entrada institucional da gestão (106, `FR-3026`, `FR-3027`). Sem provedor, produção sobe e a
# gestão fica bloqueada; com um provedor que não é implantável, não sobe.
@pytest.mark.parametrize(
    "provedor",
    [
        # O simulado da suíte: código de teste, recusado pelo pacote antes de ser importado.
        "tests.fixtures.provedor_simulado.ProvedorSimulado",
        # A subclasse de homologação da 110 (`D-018`), recusada pela mesma razão: o ambiente de
        # validação roda com as settings de desenvolvimento, e nunca com estas.
        "tests.homologacao.provedor.ProvedorDeHomologacao",
        # Nome que não se importa falharia só na primeira entrada, com 500.
        "processo_seletivo.seguranca.provedores.Inexistente",
    ],
)
def test_provedor_institucional_nao_implantavel_impede_a_inicializacao(provedor):
    with pytest.raises(ImproperlyConfigured) as recusa:
        _carregar(GESTAO_PROVEDOR_INSTITUCIONAL=provedor)
    assert "GESTAO_PROVEDOR_INSTITUCIONAL" in str(recusa.value)


def test_provedor_que_se_declara_de_teste_impede_a_inicializacao():
    """A segunda recusa: copiado para fora de `tests.`, o simulado ainda se declara de teste."""
    import sys
    import types

    from tests.fixtures.provedor_simulado import ProvedorSimulado

    modulo = types.ModuleType("provedor_copiado")
    modulo.Provedor = ProvedorSimulado
    sys.modules["provedor_copiado"] = modulo
    try:
        with pytest.raises(ImproperlyConfigured) as recusa:
            _carregar(GESTAO_PROVEDOR_INSTITUCIONAL="provedor_copiado.Provedor")
    finally:
        del sys.modules["provedor_copiado"]
    assert "GESTAO_PROVEDOR_INSTITUCIONAL" in str(recusa.value)


def test_o_provedor_de_homologacao_copiado_para_fora_de_tests_ainda_e_recusado():
    """A segunda recusa vale para a subclasse da 110 pela herança, sem linha nova de proteção."""
    import sys
    import types

    from tests.homologacao.provedor import ProvedorDeHomologacao

    modulo = types.ModuleType("homologacao_copiada")
    modulo.Provedor = ProvedorDeHomologacao
    sys.modules["homologacao_copiada"] = modulo
    try:
        with pytest.raises(ImproperlyConfigured) as recusa:
            _carregar(GESTAO_PROVEDOR_INSTITUCIONAL="homologacao_copiada.Provedor")
    finally:
        del sys.modules["homologacao_copiada"]
    assert "GESTAO_PROVEDOR_INSTITUCIONAL" in str(recusa.value)


def test_producao_sem_provedor_recusa_inicializar():
    with pytest.raises(ImproperlyConfigured) as recusa:
        _carregar(GESTAO_PROVEDOR_INSTITUCIONAL=None)
    assert "GESTAO_PROVEDOR_INSTITUCIONAL" in str(recusa.value)


def test_seletor_ao_lado_do_provedor_continua_recusado():
    """Ter a entrada institucional não legitima o seletor: produção continua recusando-o."""
    with pytest.raises(ImproperlyConfigured) as recusa:
        _carregar(INTERFACE_SELETOR_IDENTIDADE="true")
    assert "INTERFACE_SELETOR_IDENTIDADE" in str(recusa.value)


def test_o_adaptador_provisorio_nao_e_admitido_nem_acompanhado():
    """Declarar a autenticação institucional ao lado do adaptador não vale: ele continua aceito."""
    with pytest.raises(ImproperlyConfigured):
        _carregar(API_AUTHENTICATION_CLASSES=f"{INSTITUCIONAL},{ADAPTADOR_PROVISORIO}")


def test_a_barreira_recusa_o_modulo_de_desenvolvimento_inteiro():
    """Não é uma classe na lista negra: é o módulo, para que um adaptador novo herde a recusa."""
    with pytest.raises(ImproperlyConfigured) as recusa:
        _carregar(
            API_AUTHENTICATION_CLASSES=(
                "processo_seletivo.seguranca.api.authentication.QualquerOutroAdaptador"
            )
        )
    assert "diretório institucional" in str(recusa.value)


def test_deploy_check_nao_aponta_nada_no_modulo_de_producao():
    """FR-018/SC-004: a régua é o comando real, num processo com o módulo de produção.

    Recarregar o módulo em memória não exercita os checks do Django; só o comando exercita.
    """
    import subprocess
    import sys

    resultado = subprocess.run(
        [sys.executable, "manage.py", "check", "--deploy"],
        cwd=pathlib.Path(__file__).resolve().parents[1],
        # **O ambiente do subprocesso é montado, e não herdado.** `_carregar` usa `clear=True`
        # justamente para que o cenário seja o declarado aqui; este caminho herdava `os.environ`
        # inteiro e desfazia a promessa do módulo. Quem copiasse o `.env.example` — que é o que o
        # README manda — subia com `INTERFACE_SELETOR_IDENTIDADE=true`, e `production.py` recusa
        # iniciar com ele: o teste reprovava na máquina de quem seguiu a instrução e passava no CI,
        # onde não existe `.env`. Herdar variável é herdar a configuração de desenvolvimento de
        # quem roda a suíte, e o defeito volta com a próxima variável nova.
        env={
            **{
                chave: os.environ[chave]
                # O mínimo para que um Python nasça e ache o que precisa: caminho de busca,
                # diretório da pessoa e localidade. Nada disso é configuração da aplicação.
                for chave in ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR")
                if chave in os.environ
            },
            **AMBIENTE_MINIMO,
            "DJANGO_SETTINGS_MODULE": "config.settings.production",
        },
        capture_output=True,
        text=True,
    )
    assert resultado.returncode == 0, resultado.stderr
    assert "no issues" in resultado.stdout + resultado.stderr


# --- RC-124 · o padrão de `wsgi` e `asgi` é a produção ----------------------------------------


def _processo(argumentos, **ambiente):
    """Um Python novo, com o ambiente **montado** — a razão é a de `test_deploy_check_...`, acima.

    Sem `DJANGO_SETTINGS_MODULE` de propósito: é a falta dela que estes casos exercitam.
    """
    import subprocess
    import sys

    return subprocess.run(
        [sys.executable, *argumentos],
        cwd=RAIZ_DO_CODIGO,
        env={
            **{
                chave: os.environ[chave]
                for chave in ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR")
                if chave in os.environ
            },
            **ambiente,
        },
        capture_output=True,
        text=True,
    )


_QUAL_MODULO = "from django.conf import settings; print(settings.SETTINGS_MODULE, settings.DEBUG)"


@pytest.mark.parametrize("modulo", ["config.wsgi", "config.asgi"])
def test_sem_a_variavel_o_servidor_carrega_a_producao(modulo):
    """`FR-016` e RC-124: sem a variável, o servidor sobe em produção, e não em `development`."""
    resultado = _processo(["-c", f"import {modulo}; {_QUAL_MODULO}"], **AMBIENTE_MINIMO)

    assert resultado.returncode == 0, resultado.stderr
    assert resultado.stdout.split() == ["config.settings.production", "False"]


@pytest.mark.parametrize("modulo", ["config.wsgi", "config.asgi"])
def test_sem_a_variavel_e_mal_configurado_o_servidor_recusa_subir(modulo):
    """A contraprova: era aqui que ele subia em `development`, com `DEBUG` e sem barreira alguma."""
    resultado = _processo(["-c", f"import {modulo}"])

    assert resultado.returncode != 0
    # A recusa lista todas as faltas (225, FR-12705): a da chave é uma delas.
    assert "django.core.exceptions.ImproperlyConfigured: " in resultado.stderr
    assert "- DJANGO_SECRET_KEY: " in resultado.stderr


def test_manage_py_continua_em_desenvolvimento():
    """O ambiente local não muda: quem roda `manage.py` sem a variável continua em `development`."""
    resultado = _processo(["manage.py", "shell", "--verbosity", "0", "-c", _QUAL_MODULO])

    assert resultado.returncode == 0, resultado.stderr
    assert resultado.stdout.split() == ["config.settings.development", "True"]


def test_o_servico_local_em_producao_sobe_sem_o_atalho():
    """071, 170: o Ollama com o tempo-limite padrão sobe (`FR-1503`), e o atalho fica desligado —
    o piloto se liga pelo ato na administração institucional (FR-7506)."""
    configuracao = _carregar(ASSISTENTE_SERVICO="ollama")
    assert configuracao.ASSISTENTE_SERVICO == "ollama"
    assert configuracao.ASSISTENTE_PILOTO is False
    assert configuracao.AMBIENTE_DE_PRODUCAO is True


@pytest.fixture
def provedor_implantavel():
    yield "processo_seletivo.seguranca.provedores.ldap_ifes.ProvedorLDAPIfes"


@pytest.mark.parametrize(
    "prazo", ["GESTAO_SESSAO_DURACAO_MAXIMA_MINUTOS", "GESTAO_SESSAO_INATIVIDADE_MINUTOS"]
)
@pytest.mark.parametrize("valor", [None, "", "0", "-5", "oito horas"])
def test_com_provedor_producao_exige_os_dois_prazos_da_sessao(provedor_implantavel, prazo, valor):
    """`FR-3124` da 107: a decisão de 30/10 manda declarar os prazos em produção, e o padrão da base
    não vira valor de produção por omissão."""
    with pytest.raises(ImproperlyConfigured) as recusa:
        _carregar(
            GESTAO_PROVEDOR_INSTITUCIONAL=provedor_implantavel,
            **{**PRAZOS_DECLARADOS, prazo: valor},
        )
    assert prazo in str(recusa.value)


def test_com_provedor_e_prazos_declarados_producao_sobe(provedor_implantavel):
    producao = _carregar(
        GESTAO_PROVEDOR_INSTITUCIONAL=provedor_implantavel,
        GESTAO_SESSAO_DURACAO_MAXIMA_MINUTOS="240",
        GESTAO_SESSAO_INATIVIDADE_MINUTOS="15",
    )
    assert (
        producao.GESTAO_SESSAO_DURACAO_MAXIMA_MINUTOS,
        producao.GESTAO_SESSAO_INATIVIDADE_MINUTOS,
    ) == (
        240,
        15,
    )


def test_sem_provedor_producao_nao_inicializa():
    with pytest.raises(ImproperlyConfigured):
        _carregar(GESTAO_PROVEDOR_INSTITUCIONAL=None)


def test_o_ambiente_vazio_lista_todas_as_faltas_de_uma_vez():
    """225, FR-12705: eram vinte rodadas de `check`, uma variável por vez."""
    # Os prazos do LDAP têm padrão na base; o resto do ambiente mínimo é exigido.
    com_padrao = {
        "LDAP_IFES_MODO_TLS",
        "LDAP_IFES_FILTRO_CONTA",
        "LDAP_IFES_ATRIBUTO_IDENTIFICADOR",
        "LDAP_IFES_TIMEOUT_CONEXAO_SEGUNDOS",
        "LDAP_IFES_TIMEOUT_OPERACAO_SEGUNDOS",
        "LDAP_IFES_LIMITE_LOGIN",
        "LDAP_IFES_LIMITE_ORIGEM",
        "LDAP_IFES_JANELA_SEGUNDOS",
    }

    with pytest.raises(ImproperlyConfigured) as recusa:
        _carregar(**dict.fromkeys(AMBIENTE_MINIMO))

    texto = str(recusa.value)
    faltando = {variavel for variavel in AMBIENTE_MINIMO if f"\n- {variavel}: " not in texto}
    assert faltando == com_padrao


def test_a_falta_sozinha_continua_dita_sem_lista():
    with pytest.raises(ImproperlyConfigured) as recusa:
        _carregar(PORTAL_ATENDIMENTO=None)

    assert str(recusa.value).startswith("PORTAL_ATENDIMENTO: ")


def test_nenhuma_exigencia_vem_depois_da_recusa():
    """A recusa é a última instrução do módulo: exigência escrita abaixo dela seria ignorada."""
    texto = (RAIZ_DO_CODIGO / "config" / "settings" / "production.py").read_text(encoding="utf-8")

    assert texto.rindex("_exigir(") < texto.rindex("\nif _faltas:")
    assert texto.rstrip().endswith(")")
