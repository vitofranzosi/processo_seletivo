"""A homologação continua exatamente como hoje (106, US1; testes 1, 11 e 12 do pedido).

O teste 12 — os funcionais existentes continuam passando — é a suíte inteira, sem mudança de
resultado esperado; o que fica aqui é o que ela não afirmava por si.
"""

import ast
import pathlib

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from processo_seletivo.interface.identidade import CHAVE_SESSAO
from processo_seletivo.seguranca.models import IdentidadeExterna, Vinculo
from tests.interface.conftest import identificar
from tests.seguranca.apoio import ator_do_cliente, entrar, vincular

pytestmark = pytest.mark.django_db

RAIZ = pathlib.Path(__file__).resolve().parents[2] / "processo_seletivo"


# --- Teste 1: o acesso atual funciona em homologação controlada ----------------------------------


def test_o_seletor_identifica_como_antes(client, seletor_ligado):
    identificar(client, "ana.gestora", ["gestor", "auditor"])

    assert client.session[CHAVE_SESSAO] == {
        "subject": "ana.gestora",
        "escopo": "cefor",
        "papeis": ["gestor", "auditor"],
        "origem": "demonstracao",
    }
    assert client.get(reverse("interface:autoridades")).status_code == 200


def test_sem_provedor_a_pagina_de_acesso_e_a_de_antes(client, seletor_ligado):
    pagina = client.get(reverse("interface:identificar")).content.decode()

    assert "Acessar ambiente de demonstração" in pagina
    assert "A autenticação institucional ainda não foi integrada." in pagina
    assert "conta institucional" not in pagina


def test_com_provedor_o_seletor_continua_e_nao_cria_identidade(client, seletor_ligado, provedor):
    pagina = client.get(reverse("interface:identificar")).content.decode()
    assert "Entrar com a conta institucional" in pagina
    assert "Acessar ambiente de demonstração" in pagina

    identificar(client, "ana.gestora", ["gestor"])

    assert client.get(reverse("interface:autoridades")).status_code == 200
    assert not get_user_model().objects.exists()
    assert not Vinculo.objects.exists() and not IdentidadeExterna.objects.exists()


def test_a_identidade_de_demonstracao_nao_se_converte_em_institucional(
    client, seletor_ligado, provedor
):
    """O provedor que devolve o mesmo texto de um `subject` de demonstração cria outra pessoa."""
    identificar(client, "ana.gestora", ["gestor"])
    client.post(reverse("interface:sair"))

    entrar(client, "ana.gestora")

    criada = get_user_model().objects.get()
    assert criada.username != "ana.gestora"
    assert criada.username.startswith("pessoa-")


def test_so_com_a_entrada_institucional_o_envio_do_seletor_nao_vale(client, settings, provedor):
    settings.INTERFACE_SELETOR_IDENTIDADE = False
    resposta = client.post(
        reverse("interface:identificar"), {"subject": "ana.gestora", "papeis": ["gestor"]}
    )

    assert resposta.status_code == 503
    assert CHAVE_SESSAO not in client.session
    assert client.get(reverse("interface:identificar-demonstracao")).status_code == 503


def test_a_sessao_de_demonstracao_e_a_institucional_nao_se_misturam(
    client, seletor_ligado, provedor
):
    """Quem entra pelo provedor depois do seletor perde a identidade escolhida, e vice-versa."""
    from tests.seguranca.apoio import pessoa

    vincular(pessoa("ana-inst"), "cefor", "auditor")
    identificar(client, "ana.gestora", ["gestor"])

    entrar(client, "ana-inst")
    assert ator_do_cliente(client).permissions == {"auditoria:consultar"}

    identificar(client, "joao", ["elaborador"])
    ator = ator_do_cliente(client)
    assert (ator.subject, ator.institution_scope) == ("joao", "cefor")


# --- Teste 11: registros históricos e documentos íntegros ----------------------------------------


def _chamadas_da_migration():
    arvore = ast.parse((RAIZ / "seguranca" / "migrations" / "0001_initial.py").read_text())
    return [
        no.func.attr
        for no in ast.walk(arvore)
        if isinstance(no, ast.Call)
        and isinstance(no.func, ast.Attribute)
        and isinstance(no.func.value, ast.Name)
        and no.func.value.id == "migrations"
    ]


def test_a_migration_da_106_so_cria_tabelas_e_gatilhos():
    """Nenhuma alteração, remoção ou reescrita de tabela, linha ou documento (`FR-3030`)."""
    assert set(_chamadas_da_migration()) == {"CreateModel", "AddIndex", "RunPython"}
    from importlib import import_module

    migration = import_module("processo_seletivo.seguranca.migrations.0001_initial")
    sql = migration.PROTEGER.upper()
    for proibido in ("UPDATE ", "DELETE FROM", "INSERT ", "ALTER TABLE", "DROP TABLE", "TRUNCATE"):
        assert proibido not in sql.replace("BEFORE UPDATE", "").replace("OR DELETE", "")
    # As tabelas novas, e só a `auth_user` além delas — sem linha nenhuma a reescrever: os gatilhos
    # olham para a escrita futura.
    alvos = {
        linha.split(" ON ")[1].strip()
        for linha in migration.PROTEGER.splitlines()
        if " ON " in linha
    }
    assert alvos == {
        "seguranca_identidadeexterna",
        "seguranca_vinculo",
        "seguranca_revogacaodevinculo",
        "auth_user",
    }


def test_as_tabelas_append_only_anteriores_continuam_todas():
    from processo_seletivo.seguranca.papeis import TABELAS_APPEND_ONLY

    novas = ("seguranca_identidadeexterna", "seguranca_vinculo", "seguranca_revogacaodevinculo")
    # A 107 acrescentou duas depois das da 106 — a suspensão e a reativação —, e a contagem sobe
    # junto, que é o que este guardião existe para cobrar (`SC-1001`).
    da_107 = ("seguranca_suspensaodepessoa", "seguranca_reativacaodepessoa")
    # E a 115, as três dos documentos da convocação, depois das da 107.
    da_115 = (
        "convocacao_itemdalistadaconvocacao",
        "convocacao_apresentacaodedocumento",
        "convocacao_conferenciadedocumento",
    )
    # E a 117, as quatro da entrega documental à formalização, depois das da 115.
    da_117 = (
        "formalizacao_definicaodosdocumentosdaformalizacao",
        "formalizacao_designacaoparaformalizacao",
        "formalizacao_revogacaodadesignacao",
        "formalizacao_exportacaodeformalizacao",
    )
    # E a 149, as três da publicação de convocados, depois das da 117.
    da_149 = (
        "convocacao_publicacaodeconvocados",
        "convocacao_convocacaopublicada",
        "convocacao_documentodapublicacaodeconvocados",
    )
    # E a 155, a da vaga não preenchida, depois das da 149.
    da_155 = ("ocupacao_vaganaopreenchida",)
    # E a 165, os pareceres da deliberação e a exposição ao parecer, depois da da 155.
    da_165 = ("resultados_parecer_da_deliberacao", "avaliacoes_exposicao_ao_parecer")
    # E a 166, as quatro da verificação por vídeo, depois das da 165.
    da_166 = (
        "verificacao_video",
        "verificacao_abertura_do_video",
        "verificacao_encaminhamento",
        "verificacao_eliminacao_do_video",
    )
    # E a 170, a dos atos de habilitação do assistente, depois das da 166.
    da_170 = ("duvidas_habilitacao_do_assistente",)
    # E a 167, o ato da agenda, o horário publicado e o documento de cada ato, depois das da 170.
    da_167 = (
        "agendamento_atodaagenda",
        "agendamento_horariopublicado",
        "agendamento_documentodoatodaagenda",
    )
    # E a 184, a sequência de convocação, a história externa e a chamada externa, depois das da 167.
    da_184 = (
        "ocupacao_sequenciadeconvocacao",
        "ocupacao_historiaexternaregistrada",
        "convocacao_registrodechamadaexterna",
    )
    # E a 187, o início e as prorrogações da validade do processo seletivo, depois das da 184.
    da_187 = ("divulgacao_iniciodavalidade", "divulgacao_prorrogacaodavalidade")
    # E a 192, o comunicado do Edital publicado, depois das da 187.
    da_192 = ("comunicados_comunicado",)
    # E a 208, a renúncia à vaga e a decisão que a torna sem efeito, depois da da 192.
    da_208 = ("convocacao_renunciaavaga", "convocacao_renunciasemefeito")
    # E a 210, as seis da integração com o ifes-ads, depois das da 208.
    da_210 = (
        "integracao_ifes_ads_eventodeconversao",
        "integracao_ifes_ads_tentativadeentrega",
        "integracao_ifes_ads_resultadodaentrega",
        "integracao_ifes_ads_liberacaodeeventos",
        "integracao_ifes_ads_eventoliberado",
        "integracao_ifes_ads_sinaldealerta",
    )
    # E a 214, a orientação de atendimento da convocação, depois das da 210.
    da_214 = ("convocacao_orientacaodeatendimento",)
    # E a 212, a revisão do não atendimento, depois da da 214.
    da_212 = ("convocacao_revisaodonaoatendimento",)
    # E a 241, o texto da comissão para depois da vaga confirmada, depois da da 212.
    da_241 = ("convocacao_textodepoisdavaga",)
    # E a 249, a suspensão na unidade e a reversão dela, depois da da 241.
    da_249 = ("seguranca_suspensaonaunidade", "seguranca_reversaodesuspensaonaunidade")
    # E a 243, o histórico do nome social, depois das da 249.
    da_243 = ("identidade_nomesocialregistrado",)
    # E a 252, a configuração do serviço de IA, depois da da 243.
    da_252 = ("ia_configuracaodoservico",)
    assert TABELAS_APPEND_ONLY[-47:] == (
        novas
        + da_107
        + da_115
        + da_117
        + da_149
        + da_155
        + da_165
        + da_166
        + da_170
        + da_167
        + da_184
        + da_187
        + da_192
        + da_208
        + da_210
        + da_214
        + da_212
        + da_241
        + da_249
        + da_243
        + da_252
    )
    # A 190 acrescentou o ato de cancelamento junto das outras tabelas da inscrição, e não no fim:
    # a contagem sobe, e a fatia acima não muda.
    assert "inscricoes_cancelamentodainscricao" in TABELAS_APPEND_ONLY
    # A 194 fez o mesmo com a suspensão e a retomada das inscrições.
    assert "inscricoes_suspensaodasinscricoes" in TABELAS_APPEND_ONLY
    assert "inscricoes_retomadadasinscricoes" in TABELAS_APPEND_ONLY
    assert len(TABELAS_APPEND_ONLY) == 104
    assert len(set(TABELAS_APPEND_ONLY)) == 104
