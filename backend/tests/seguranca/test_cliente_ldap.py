from contextlib import contextmanager

import pytest
from django.test import override_settings

from processo_seletivo.seguranca.provedores import ldap_ifes
from processo_seletivo.seguranca.provedores.ldap_ifes import CategoriaLDAP, ProvedorLDAPIfes


class LDAPError(Exception):
    pass


class INVALID_CREDENTIALS(LDAPError):
    pass


class SERVER_DOWN(LDAPError):
    pass


class TIMEOUT(LDAPError):
    pass


class CONNECT_ERROR(LDAPError):
    pass


class SIZELIMIT_EXCEEDED(LDAPError):
    pass


SONDAGEM_REAL = ldap_ifes._sondar_tls


@pytest.fixture(autouse=True)
def sondagem_sem_rede(monkeypatch):
    """A sondagem TLS do LDAPS abriria socket de verdade; aqui ela responde "rede fora", e os casos
    que a exercitam trocam a resposta."""
    monkeypatch.setattr(
        ldap_ifes, "_sondar_tls", lambda uri, configuracao, deadline: CategoriaLDAP.INDISPONIVEL
    )


class Conexao:
    def __init__(self, *, linhas=None, erro_bind=None):
        self.linhas = linhas or []
        self.erro_bind = erro_bind
        self.opcoes = []
        self.binds = []
        self.buscas = []
        self.fechada = False

    def set_option(self, opcao, valor):
        self.opcoes.append((opcao, valor))

    def start_tls_s(self):
        self.starttls = True

    def simple_bind_s(self, dn, senha):
        self.binds.append((dn, senha))
        if self.erro_bind:
            raise self.erro_bind()

    def simple_bind(self, dn, senha):
        self.binds.append((dn, senha))
        return len(self.binds)

    def result3(self, mensagem, **opcoes):
        if self.erro_bind:
            raise self.erro_bind()
        return (None, None, mensagem, opcoes)

    def search_ext_s(self, base, escopo, filtro, atributos, **opcoes):
        self.buscas.append((base, escopo, filtro, atributos, opcoes))
        return self.linhas

    def unbind_s(self):
        self.fechada = True


class Biblioteca:
    LDAPError = LDAPError
    INVALID_CREDENTIALS = INVALID_CREDENTIALS
    SERVER_DOWN = SERVER_DOWN
    TIMEOUT = TIMEOUT
    CONNECT_ERROR = CONNECT_ERROR
    SIZELIMIT_EXCEEDED = SIZELIMIT_EXCEEDED
    OPT_TIMEOUT = 10
    OPT_PROTOCOL_VERSION = 1
    VERSION3 = 3
    OPT_REFERRALS = 2
    OPT_NETWORK_TIMEOUT = 3
    OPT_X_TLS_CACERTFILE = 4
    OPT_X_TLS_REQUIRE_CERT = 5
    OPT_X_TLS_DEMAND = 6
    OPT_X_TLS_NEWCTX = 7
    SCOPE_SUBTREE = 8
    SCOPE_BASE = 9

    def __init__(self, conexoes):
        self.conexoes = list(conexoes)
        self.uris = []

    def initialize(self, uri, bytes_mode=False):
        self.uris.append(uri)
        proxima = self.conexoes.pop(0)
        if isinstance(proxima, type) and issubclass(proxima, Exception):
            raise proxima()
        return proxima


@contextmanager
def configuracao(tmp_path):
    ca = tmp_path / "ca.pem"
    segredo = tmp_path / "senha"
    ca.write_text("ca")
    segredo.write_text("segredo-tecnico")
    segredo.chmod(0o600)
    with override_settings(
        LDAP_IFES_URIS=("ldaps://ldap.example.test",),
        LDAP_IFES_MODO_TLS="ldaps",
        LDAP_IFES_CA_ARQUIVO=str(ca),
        LDAP_IFES_BASE_DN="dc=example,dc=test",
        LDAP_IFES_FILTRO_CONTA="(uid=%s)",
        LDAP_IFES_ATRIBUTO_IDENTIFICADOR="objectGUID",
        LDAP_IFES_ATRIBUTO_NOME="displayName",
        LDAP_IFES_ATRIBUTO_EMAIL="mail",
        LDAP_IFES_BIND_DN="cn=servico,dc=example,dc=test",
        LDAP_IFES_BIND_SENHA_ARQUIVO=str(segredo),
        LDAP_IFES_TIMEOUT_CONEXAO_SEGUNDOS=3,
        LDAP_IFES_TIMEOUT_OPERACAO_SEGUNDOS=3,
    ):
        yield


def _linha():
    return (
        "uid=ana,dc=example,dc=test",
        {
            "objectGUID": [bytes(range(16))],
            "displayName": [b"Ana"],
            "mail": [b"ana@example.test"],
        },
    )


def test_busca_escapa_login_pede_so_atributos_minimos_e_prova_a_senha(tmp_path, monkeypatch):
    tecnica = Conexao(linhas=[_linha()])
    pessoa = Conexao()
    biblioteca = Biblioteca([tecnica, pessoa])
    filtros = []

    def filtro(modelo, valores):
        filtros.append((modelo, valores))
        return "(uid=ana\\2a)"

    monkeypatch.setattr(ldap_ifes, "_biblioteca", lambda: (biblioteca, filtro))
    with configuracao(tmp_path):
        resultado = ProvedorLDAPIfes().autenticar(login="ana*", senha="senha-da-pessoa")

    assert resultado.categoria == CategoriaLDAP.AUTENTICADA
    assert resultado.identidade.identificador == "AAECAwQFBgcICQoLDA0ODw"
    assert filtros == [("(uid=%s)", ["ana*"])]
    assert tecnica.buscas[0][3] == ["objectGUID", "displayName", "mail"]
    assert tecnica.binds == [("cn=servico,dc=example,dc=test", "segredo-tecnico")]
    assert pessoa.binds == [("uid=ana,dc=example,dc=test", "senha-da-pessoa")]
    assert tecnica.fechada and pessoa.fechada


def test_senha_incorreta_nao_repete_o_bind_da_pessoa(tmp_path, monkeypatch):
    tecnica = Conexao(linhas=[_linha()])
    pessoa = Conexao(erro_bind=INVALID_CREDENTIALS)
    biblioteca = Biblioteca([tecnica, pessoa])
    monkeypatch.setattr(
        ldap_ifes, "_biblioteca", lambda: (biblioteca, lambda modelo, valores: "(uid=ana)")
    )
    with configuracao(tmp_path):
        resultado = ProvedorLDAPIfes().autenticar(login="ana", senha="incorreta")
    assert resultado.categoria == CategoriaLDAP.RECUSADA
    assert len(pessoa.binds) == 1
    assert biblioteca.uris == ["ldaps://ldap.example.test", "ldaps://ldap.example.test"]


def test_atributo_ausente_recusa_sem_bind_da_pessoa(tmp_path, monkeypatch):
    linha = ("uid=ana,dc=example,dc=test", {"displayName": [b"Ana"], "mail": [b"a@b"]})
    tecnica = Conexao(linhas=[linha])
    biblioteca = Biblioteca([tecnica])
    monkeypatch.setattr(
        ldap_ifes, "_biblioteca", lambda: (biblioteca, lambda modelo, valores: "(uid=ana)")
    )
    with configuracao(tmp_path):
        resultado = ProvedorLDAPIfes().autenticar(login="ana", senha="senha")
    assert resultado.categoria == CategoriaLDAP.RECUSADA
    assert len(biblioteca.uris) == 1


@pytest.mark.parametrize(
    "atributos",
    [
        {
            "objectGUID": [bytes(range(16)), bytes(range(16))],
            "displayName": [b"Ana"],
            "mail": [b"ana@example.test"],
        },
        {
            "objectGUID": [b"curto"],
            "displayName": [b"Ana"],
            "mail": [b"ana@example.test"],
        },
        {
            "objectGUID": [bytes(range(16))],
            "displayName": [b"Ana\xff"],
            "mail": [b"ana@example.test"],
        },
        {
            "objectGUID": [bytes(range(16))],
            "displayName": [b"Ana"],
            "mail": [b"email-invalido"],
        },
    ],
)
def test_atributo_ambiguo_ou_malformado_recusa(tmp_path, monkeypatch, atributos):
    tecnica = Conexao(linhas=[("uid=ana,dc=example,dc=test", atributos)])
    biblioteca = Biblioteca([tecnica])
    monkeypatch.setattr(
        ldap_ifes, "_biblioteca", lambda: (biblioteca, lambda modelo, valores: "(uid=ana)")
    )
    with configuracao(tmp_path):
        resultado = ProvedorLDAPIfes().autenticar(login="ana", senha="senha")
    assert resultado.categoria == CategoriaLDAP.RECUSADA
    assert len(biblioteca.uris) == 1


def test_endpoints_indisponiveis_sao_tentados_antes_de_usar_a_senha(
    tmp_path, monkeypatch, settings
):
    settings.LDAP_IFES_URIS = ("ldaps://um.example.test", "ldaps://dois.example.test")
    biblioteca = Biblioteca([SERVER_DOWN, SERVER_DOWN])
    monkeypatch.setattr(
        ldap_ifes, "_biblioteca", lambda: (biblioteca, lambda modelo, valores: "(uid=ana)")
    )
    with configuracao(tmp_path):
        # O contexto redefine as URIs; repomos as duas dentro dele.
        settings.LDAP_IFES_URIS = ("ldaps://um.example.test", "ldaps://dois.example.test")
        resultado = ProvedorLDAPIfes().autenticar(login="ana", senha="nao-usada")
    assert resultado.categoria == CategoriaLDAP.INDISPONIVEL
    assert biblioteca.uris == ["ldaps://um.example.test", "ldaps://dois.example.test"]


def test_deadline_de_dez_segundos_e_compartilhado_por_todos_os_endpoints(
    tmp_path, monkeypatch, settings
):
    relogio = {"agora": 100.0}
    timeouts = []

    class ConexaoSemResposta(Conexao):
        def result3(self, mensagem, **opcoes):
            timeout = opcoes["timeout"]
            timeouts.append(timeout)
            relogio["agora"] += timeout
            raise SERVER_DOWN()

    uris = tuple(f"ldaps://ldap-{indice}.example.test" for indice in range(4))
    conexoes = [ConexaoSemResposta() for _ in uris]
    biblioteca = Biblioteca(conexoes)
    monkeypatch.setattr(ldap_ifes.time, "monotonic", lambda: relogio["agora"])
    monkeypatch.setattr(
        ldap_ifes, "_biblioteca", lambda: (biblioteca, lambda modelo, valores: "(uid=ana)")
    )
    with configuracao(tmp_path):
        settings.LDAP_IFES_URIS = uris
        resultado = ProvedorLDAPIfes().autenticar(login="ana", senha="nao-usada")

    assert resultado.categoria == CategoriaLDAP.INDISPONIVEL
    assert relogio["agora"] == 110.0
    assert timeouts == [3.0, 3.0, 3.0, 1.0]
    assert biblioteca.uris == list(uris)
    assert all(conexao.fechada for conexao in conexoes)


class ConexaoQueFalhaNoStartTLS(Conexao):
    def __init__(self, erro):
        super().__init__()
        self.erro = erro

    def start_tls_s(self):
        raise self.erro()


# A-186-01, da validação guiada de 14/12: com o endpoint inalcançável, o StartTLS levantava
# `SERVER_DOWN` e o log dizia `confianca_recusada` — o operador ia atrás de certificado numa queda.
CATEGORIAS_DO_STARTTLS = [
    (SERVER_DOWN, CategoriaLDAP.INDISPONIVEL),
    (TIMEOUT, CategoriaLDAP.INDISPONIVEL),
    (CONNECT_ERROR, CategoriaLDAP.CONFIANCA_RECUSADA),
    (LDAPError, CategoriaLDAP.CONFIANCA_RECUSADA),
]


@pytest.mark.parametrize(("erro", "categoria"), CATEGORIAS_DO_STARTTLS)
def test_starttls_separa_rede_que_nao_responde_de_tls_que_recusa(
    tmp_path, monkeypatch, settings, erro, categoria
):
    conexao = ConexaoQueFalhaNoStartTLS(erro)
    biblioteca = Biblioteca([conexao])
    monkeypatch.setattr(
        ldap_ifes, "_biblioteca", lambda: (biblioteca, lambda modelo, valores: "(uid=ana)")
    )
    # O logger do projeto escreve JSON no próprio handler e não propaga ao `caplog`; o que importa
    # aqui é o `code` que o operador lê, e ele sai do `extra` de cada chamada.
    codigos = []
    monkeypatch.setattr(
        ldap_ifes.logger, "warning", lambda mensagem, extra: codigos.append(extra["code"])
    )
    with configuracao(tmp_path):
        settings.LDAP_IFES_URIS = ("ldap://ldap.example.test",)
        settings.LDAP_IFES_MODO_TLS = "starttls"
        resultado = ProvedorLDAPIfes().autenticar(login="ana", senha="nao-usada")

    assert resultado.categoria == categoria
    assert codigos and set(codigos) == {categoria.value}
    assert conexao.binds == []
    assert conexao.fechada


@pytest.mark.parametrize(("erro", "categoria"), CATEGORIAS_DO_STARTTLS)
def test_diagnostico_no_starttls_nomeia_a_causa_certa(
    tmp_path, monkeypatch, settings, erro, categoria
):
    biblioteca = Biblioteca([ConexaoQueFalhaNoStartTLS(erro)])
    monkeypatch.setattr(ldap_ifes, "_biblioteca", lambda: (biblioteca, None))
    with configuracao(tmp_path):
        settings.LDAP_IFES_URIS = ("ldap://ldap.example.test",)
        settings.LDAP_IFES_MODO_TLS = "starttls"
        resultado = ldap_ifes.verificar_endpoint(1, "ldap://ldap.example.test")

    assert resultado == ldap_ifes.ResultadoDiagnosticoLDAP(
        aprovado=False, etapa="tls", categoria=categoria
    )


def _biblioteca_com(monkeypatch, conexoes):
    biblioteca = Biblioteca(conexoes)
    monkeypatch.setattr(
        ldap_ifes, "_biblioteca", lambda: (biblioteca, lambda modelo, valores: "(uid=ana)")
    )
    return biblioteca


def test_starttls_recebe_prazo_antes_da_operacao_estendida(tmp_path, monkeypatch, settings):
    """Revisão do #601: sem `OPT_TIMEOUT`, o `start_tls_s` de um servidor mudo não voltava."""
    prazos = []

    class ConexaoQueConfereOPrazo(Conexao):
        def start_tls_s(self):
            prazos.extend(valor for opcao, valor in self.opcoes if opcao == Biblioteca.OPT_TIMEOUT)

    tecnica = ConexaoQueConfereOPrazo(linhas=[_linha()])
    pessoa = ConexaoQueConfereOPrazo()
    _biblioteca_com(monkeypatch, [tecnica, pessoa])
    with configuracao(tmp_path):
        settings.LDAP_IFES_URIS = ("ldap://ldap.example.test",)
        settings.LDAP_IFES_MODO_TLS = "starttls"
        resultado = ProvedorLDAPIfes().autenticar(login="ana", senha="senha")

    assert resultado.categoria == CategoriaLDAP.AUTENTICADA
    assert len(prazos) == 2
    assert all(0 < prazo <= 3 for prazo in prazos)


def test_tres_ou_mais_contas_para_o_login_e_recusa_e_nao_queda(tmp_path, monkeypatch, settings):
    """Revisão do #601: `SIZELIMIT_EXCEEDED` virava `indisponivel` e percorria os endpoints."""

    class ConexaoAmbigua(Conexao):
        def search_ext_s(self, *args, **opcoes):
            raise SIZELIMIT_EXCEEDED()

    biblioteca = _biblioteca_com(monkeypatch, [ConexaoAmbigua(), Conexao()])
    with configuracao(tmp_path):
        settings.LDAP_IFES_URIS = ("ldaps://um.example.test", "ldaps://dois.example.test")
        resultado = ProvedorLDAPIfes().autenticar(login="ana", senha="nao-usada")

    assert resultado.categoria == CategoriaLDAP.RECUSADA
    assert biblioteca.uris == ["ldaps://um.example.test"]


def test_nome_de_atributo_nao_distingue_caixa(tmp_path, monkeypatch, settings):
    """Revisão do #601: `displayname` configurado contra o `displayName` do AD recusava todos."""
    _biblioteca_com(monkeypatch, [Conexao(linhas=[_linha()]), Conexao()])
    with configuracao(tmp_path):
        settings.LDAP_IFES_ATRIBUTO_NOME = "displayname"
        settings.LDAP_IFES_ATRIBUTO_EMAIL = "MAIL"
        resultado = ProvedorLDAPIfes().autenticar(login="ana", senha="senha")

    assert resultado.categoria == CategoriaLDAP.AUTENTICADA
    assert (resultado.identidade.nome, resultado.identidade.email) == ("Ana", "ana@example.test")


@pytest.mark.parametrize(
    ("sondagem", "categoria"),
    [
        (CategoriaLDAP.CONFIANCA_RECUSADA, CategoriaLDAP.CONFIANCA_RECUSADA),
        (CategoriaLDAP.INDISPONIVEL, CategoriaLDAP.INDISPONIVEL),
        (None, CategoriaLDAP.INDISPONIVEL),
    ],
)
def test_ldaps_consulta_a_sondagem_quando_o_bind_nao_conecta(
    tmp_path, monkeypatch, sondagem, categoria
):
    """Revisão do #601: no LDAPS o handshake é no bind, e a CA errada saía como `indisponivel`."""
    sondados = []
    monkeypatch.setattr(
        ldap_ifes,
        "_sondar_tls",
        lambda uri, configuracao, deadline: sondados.append(uri) or sondagem,
    )
    _biblioteca_com(monkeypatch, [Conexao(erro_bind=SERVER_DOWN)])
    with configuracao(tmp_path):
        resultado = ProvedorLDAPIfes().autenticar(login="ana", senha="nao-usada")

    assert resultado.categoria == categoria
    assert sondados == ["ldaps://ldap.example.test"]


def test_starttls_nao_sonda_porque_o_handshake_ja_foi_classificado(tmp_path, monkeypatch, settings):
    sondados = []
    monkeypatch.setattr(
        ldap_ifes, "_sondar_tls", lambda uri, configuracao, deadline: sondados.append(uri)
    )
    _biblioteca_com(monkeypatch, [Conexao(erro_bind=SERVER_DOWN)])
    with configuracao(tmp_path):
        settings.LDAP_IFES_URIS = ("ldap://ldap.example.test",)
        settings.LDAP_IFES_MODO_TLS = "starttls"
        resultado = ProvedorLDAPIfes().autenticar(login="ana", senha="nao-usada")

    assert resultado.categoria == CategoriaLDAP.INDISPONIVEL
    assert sondados == []


def test_diagnostico_ldaps_so_diz_tls_valido_depois_do_handshake(tmp_path, monkeypatch):
    """Revisão do #601: no LDAPS nada conectava antes do bind, e o diagnóstico não via o TLS."""
    monkeypatch.setattr(
        ldap_ifes,
        "_sondar_tls",
        lambda uri, configuracao, deadline: CategoriaLDAP.CONFIANCA_RECUSADA,
    )
    conexao = Conexao()
    _biblioteca_com(monkeypatch, [conexao])
    with configuracao(tmp_path):
        resultado = ldap_ifes.verificar_endpoint(1, "ldaps://ldap.example.test")

    assert resultado == ldap_ifes.ResultadoDiagnosticoLDAP(
        aprovado=False, etapa="tls", categoria=CategoriaLDAP.CONFIANCA_RECUSADA
    )
    assert conexao.binds == []
    assert conexao.fechada


def test_sondagem_real_com_a_porta_fechada_e_indisponivel(tmp_path, settings):
    """Sem o dublê: socket de verdade contra uma porta local que ninguém escuta."""
    import socket
    import time

    with socket.socket() as reservado:
        reservado.bind(("127.0.0.1", 0))
        porta = reservado.getsockname()[1]
    with configuracao(tmp_path):
        configuracao_lida = ldap_ifes._configuracao()
        categoria = SONDAGEM_REAL(
            f"ldaps://127.0.0.1:{porta}", configuracao_lida, time.monotonic() + 5
        )

    assert categoria == CategoriaLDAP.INDISPONIVEL


def test_sessao_depende_da_declaracao_e_nao_dos_arquivos(tmp_path, settings):
    """Revisão do #601: a rotação do segredo não pode tirar o provedor das sessões abertas."""
    with configuracao(tmp_path):
        settings.LDAP_IFES_CA_ARQUIVO = str(tmp_path / "ausente.pem")
        assert ProvedorLDAPIfes().configuracao_admitida() is True
        assert (
            ProvedorLDAPIfes().autenticar(login="ana", senha="x").categoria
            == CategoriaLDAP.CONFIGURACAO_RECUSADA
        )
        settings.LDAP_IFES_URIS = ("ldaps://ldap.example.test/dc=example",)
        assert ProvedorLDAPIfes().configuracao_admitida() is False
