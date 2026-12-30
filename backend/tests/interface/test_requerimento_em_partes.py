"""O Requerimento em partes: salvar, retomar, conferir e não perder nada no caminho (246)."""

import re
from datetime import timedelta
from types import SimpleNamespace

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.identidade.models import CandidateIdentity
from processo_seletivo.portal import requerimento as formulario
from processo_seletivo.portal import requerimento_em_partes as partes
from processo_seletivo.requerimentos.application import exigencia, preencher
from processo_seletivo.requerimentos.domain import nomes
from processo_seletivo.requerimentos.models import RequerimentoDeMatricula
from tests.fixtures import jornada_do_convocado as jornada
from tests.fixtures.requerimento import pronta_para_enviar
from tests.interface.test_portal_requerimento import entrar_como
from tests.interface.test_requerimento_na_jornada import (
    da_convocacao,
    da_inscricao,
    declaracao,
    endereco,
)

pytestmark = pytest.mark.django_db(transaction=True)
SEM_RECARREGAR = {"X-Sem-Recarregar": "1"}


@pytest.fixture
def inscricao(client, selecao_na_inscricao, candidatos_registrados):
    pronta = pronta_para_enviar(selecao_na_inscricao)
    entrar_como(client, pronta)
    client.get(endereco(pronta))
    return pronta


def revisao(inscricao):
    return str(exigencia.vigente_de(inscricao).revision)


def de(parte, campos):
    """Só as respostas de uma parte, como a página dela manda."""
    return {c.nome: campos[c.nome] for c in partes.POR_CHAVE[parte].campos if c.nome in campos}


def continuar(client, inscricao, parte, campos, *, headers=None, **mais):
    dados = {**campos, "parte": parte, "continuar": "1", "revisao": revisao(inscricao), **mais}
    return client.post(endereco(inscricao), dados, headers=headers or {})


def pagina(client, inscricao, **consulta):
    resposta = client.get(endereco(inscricao), consulta)
    assert resposta.status_code == 200
    return resposta.content.decode()


def titulo(corpo):
    return re.search(r'id="titulo-da-parte"[^>]*>([^<]*)<', corpo).group(1)


def controle(corpo, nome):
    return re.search(rf'<(?:input|select|textarea) [^>]*id="{nome}"[^>]*>', corpo).group(0)


def faltas(corpo):
    return re.findall(r'<span class="falta" id="erro-([a-z_]+)">Falta</span>', corpo)


class TestOCaminho:
    def test_uma_parte_por_vez_ate_a_conferencia(self, client, inscricao, campos_declarados):
        """FR-14800, FR-14801, FR-14804."""
        corpo = pagina(client, inscricao)
        assert titulo(corpo) == "Dados pessoais"
        assert 'id="cep"' not in corpo and 'id="aceite"' not in corpo

        for parte, seguinte in (
            ("pessoais", "contato"),
            ("contato", "renda"),
            ("renda", "conferir"),
        ):
            resposta = continuar(client, inscricao, parte, de(parte, campos_declarados))
            assert resposta["Location"] == f"{endereco(inscricao)}?parte={seguinte}"

        corpo = pagina(client, inscricao)
        assert titulo(corpo) == "Confira antes de enviar"
        assert "Brasileira" in corpo and "Vitória – ES" in corpo
        assert "BRASIL<" not in corpo, "o rótulo, e não o código"

    def test_a_conferencia_se_le_como_a_pessoa_leria(self, client, inscricao, campos_declarados):
        """UX-4177, UX-4172: o endereço inteiro, o branco no lugar dele, e nada de "concluído"."""
        for parte in ("pessoais", "contato", "renda"):
            campos = {**de(parte, campos_declarados), "bairro": "Jucutuquara"}
            campos.pop("nome_do_pai", None)
            continuar(client, inscricao, parte, campos)
        corpo = pagina(client, inscricao)
        assert titulo(corpo) == "Confira antes de enviar"
        endereco_lido = re.search(r"<dt>Endereço</dt><dd>(.*?)</dd>", corpo, re.S)[1]
        assert endereco_lido.split("<br>")[1:] == ["Jucutuquara, Vitória – ES", "CEP 29040-860"]
        assert '<dt>Nome do pai</dt><dd class="sem-resposta">Não informado</dd>' in corpo
        assert "Ainda não enviado." in corpo and "✓ Resp" not in corpo
        estados = re.findall(r'<li class="(concluida|atual|pendente)"', corpo)
        assert estados[-4:] == ["concluida"] * 3 + ["atual"]

    def test_o_que_falta_fica_na_parte_e_o_resto_ja_esta_salvo(
        self, client, inscricao, campos_declarados
    ):
        """FR-14803, FR-14806: incompleto também se salva, e só esta parte é cobrada."""
        campos = {**de("pessoais", campos_declarados), "estado_civil": "", "cor_raca": ""}
        resposta = continuar(client, inscricao, "pessoais", campos)

        assert resposta["Location"].endswith("?parte=pessoais")
        corpo = pagina(client, inscricao, parte="pessoais")
        assert faltas(corpo) == ["estado_civil", "cor_raca"]
        assert "Faltam 2 respostas." in corpo and "está salvo" in corpo
        assert "autofocus" in controle(corpo, "estado_civil")
        assert corpo.count("autofocus") == 1
        assert exigencia.vigente_de(inscricao).nome_da_mae == campos["nome_da_mae"]
        assert faltas(pagina(client, inscricao, parte="pessoais")) == [], "dito uma vez"

    def test_a_pagina_nova_nao_cobra_nada(self, client, inscricao):
        corpo = pagina(client, inscricao)
        assert faltas(corpo) == []
        assert "aria-invalid" not in corpo and "autofocus" not in corpo

    def test_voltar_salva_e_nao_cobra(self, client, inscricao, campos_declarados):
        continuar(client, inscricao, "pessoais", de("pessoais", campos_declarados))
        resposta = client.post(
            endereco(inscricao),
            {"telefone_celular": "(27) 98888-1111", "parte": "contato", "voltar": "1"},
        )
        assert resposta["Location"].endswith("?parte=pessoais")
        assert exigencia.vigente_de(inscricao).telefone_celular == "(27) 98888-1111"

    def test_retoma_na_primeira_parte_em_que_falta_algo(self, client, inscricao, campos_declarados):
        """FR-14802: de qualquer aparelho, porque sai do que está gravado."""
        continuar(client, inscricao, "pessoais", de("pessoais", campos_declarados))
        corpo = pagina(client, inscricao)
        assert titulo(corpo) == "Contato e endereço"
        assert "Respostas salvas às" in corpo
        assert titulo(pagina(client, inscricao, parte="conferir")) == "Contato e endereço"
        assert titulo(pagina(client, inscricao, parte="inventada")) == "Contato e endereço"

    def test_corrigir_uma_parte_volta_a_conferencia(self, client, inscricao, campos_declarados):
        """FR-14804."""
        client.post(endereco(inscricao), {**campos_declarados, "guardar": "1"})
        corpo = pagina(client, inscricao, parte="contato", conferindo="1")
        assert "Salvar e conferir" in corpo and "Etapa " not in corpo.split("titulo-da-parte")[1]
        resposta = continuar(client, inscricao, "contato", {"numero": "45"}, conferindo="1")
        assert resposta["Location"].endswith("?parte=conferir")
        assert ", 45" in pagina(client, inscricao)

    def test_ficar_menor_ao_corrigir_abre_a_parte_do_responsavel(
        self, client, inscricao, campos_declarados
    ):
        """242, FR-14450: a correção abriu outra pergunta, e a conferência espera por ela."""
        client.post(endereco(inscricao), {**campos_declarados, "guardar": "1"})
        menor = (timezone.localdate() - timedelta(days=16 * 366)).strftime("%d/%m/%Y")
        resposta = continuar(
            client, inscricao, "pessoais", {"data_de_nascimento": menor}, conferindo="1"
        )
        assert "parte=responsavel" in resposta["Location"]
        corpo = pagina(client, inscricao)
        assert titulo(corpo) == "Responsável legal"
        assert "Sou uma pessoa emancipada" in corpo


class TestOsCampos:
    def test_a_marca_de_opcional_e_a_do_envio(self, client, inscricao, campos_declarados):
        """FR-14807: nenhum exigido diz opcional, e nenhum dispensado se cala, salvo o número."""
        client.post(endereco(inscricao), {**campos_declarados, "guardar": "1"})
        corpo = "".join(
            pagina(client, inscricao, parte=p) for p in ("pessoais", "contato", "renda")
        )
        marcados = set(re.findall(r'<label for="(\w+)">[^<]*<span class="opcional">', corpo))
        todos = {campo.nome for campo in formulario.CAMPOS}
        assert marcados == todos - preencher.PODEM_SER_EXIGIDOS - {"numero"}

    def test_a_filiacao_fica_a_vista_e_os_documentos_recolhidos(self, client, inscricao):
        """FR-14808, D-006."""
        corpo = pagina(client, inscricao)
        antes, depois = corpo.split("documentos-recolhidos")
        assert 'id="nome_da_mae"' in antes and 'id="nome_do_pai"' in antes
        assert 'id="rg"' in depois and 'id="titulo_eleitoral"' in depois
        client.post(endereco(inscricao), {"rg": "123", "guardar": "1"})
        assert 'documentos-recolhidos" open>' in pagina(client, inscricao)

    def test_cada_assunto_tem_nome(self, client, inscricao):
        """UX-4174: quem ouve a tela sabe de que grupo é cada campo."""
        nomeados = {
            "pessoais": ["Identificação", "Nascimento", "Sobre você", "Filiação", "Documentos"],
            "contato": ["Contato", "Endereço"],
            "renda": ["Renda familiar", "Atendimento durante o curso"],
        }
        for parte, esperados in nomeados.items():
            corpo = pagina(client, inscricao, parte=parte)
            grupos = re.findall(r'role="group" aria-labelledby="([^"]+)"', corpo)
            titulos = [re.search(rf'<h3 id="{g}">([^<]+)', corpo)[1].strip() for g in grupos]
            assert titulos == esperados

    def test_o_municipio_do_cep_e_texto(self, client, inscricao, campos_declarados):
        """UX-4175: trancado, ele parecia um campo; achado o CEP, ele se lê."""

        def escondidos(corpo):
            caixas = re.findall(r"data-fecha-com-o-cep( hidden)?>", corpo)
            assert len(caixas) == 2
            return [bool(caixa) for caixa in caixas]

        antes = pagina(client, inscricao, parte="contato")
        assert escondidos(antes) == [False, False], "sem CEP, os campos se escrevem"
        assert re.search(r'id="municipio-do-cep" hidden', antes)
        continuar(client, inscricao, "contato", de("contato", campos_declarados))
        depois = pagina(client, inscricao, parte="contato")
        assert escondidos(depois) == [True, True]
        assert re.search(r'id="municipio-do-cep">.*?Vitória – ES', depois, re.S)
        assert 'value="29040-860"' in controle(depois, "cep"), "com o traço, como se escreve"

    def test_as_faixas_da_renda_ficam_a_vista(self, client, inscricao, campos_declarados):
        """UX-4176: sete opções à vista, com a conta ao lado e só o exemplo recolhido."""
        corpo = pagina(client, inscricao, parte="renda")
        faixas = re.findall(r'<input type="radio" name="renda_por_pessoa_faixa"[^>]*>', corpo)
        assert len(faixas) == 7 and not any(" checked" in faixa for faixa in faixas)
        assert "divida pelo número de pessoas" in corpo.split("<summary>Ver um exemplo")[0]
        assert "Conferir respostas</button>" in corpo, "o botão diz para onde leva"
        continuar(client, inscricao, "renda", de("renda", campos_declarados))
        corpo = pagina(client, inscricao, parte="renda")
        assert corpo.count('value="DE_0_5_A_1"') == 1
        assert re.search(r'value="DE_0_5_A_1"[^>]* checked', corpo)

    @pytest.mark.parametrize("em_dados", [False, True])
    @pytest.mark.parametrize(
        ("campo", "valor", "frase"),
        [
            ("data_de_nascimento", "31/02/1990", "Confira a data de nascimento"),
            ("rg_expedido_em", "1/2/99", "Confira a data de expedição do documento"),
            ("titulo_eleitoral", "123", "Confira o título de eleitor: são 12 dígitos."),
        ],
    )
    def test_o_valor_que_nao_se_le_volta_com_a_frase(
        self, client, inscricao, campos_declarados, em_dados, campo, valor, frase
    ):
        """FR-14806: nada foi gravado, e nada do que se digitou some."""
        campos = {**de("pessoais", campos_declarados), campo: valor}
        cabecalhos = SEM_RECARREGAR if em_dados else None
        resposta = continuar(client, inscricao, "pessoais", campos, headers=cabecalhos)
        if em_dados:
            assert resposta.status_code == 422
            assert resposta.json()["campo"] == campo and frase in resposta.json()["frase"]
        else:
            corpo = resposta.content.decode()
            assert f'value="{valor}"' in controle(corpo, campo)
            assert "autofocus" in controle(corpo, campo)
            assert frase in corpo.split(f'id="erro-{campo}">')[1][:200]
        assert not exigencia.vigente_de(inscricao).nome_da_mae

    @pytest.mark.parametrize("botao", ["continuar", "guardar"])
    def test_o_cep_pela_metade_volta_com_o_que_se_digitou(self, client, inscricao, botao):
        """FR-14806: gravado, ele viraria vazio, e a página diria só "Falta"."""
        campos = {"cep": "2904086", "logradouro": "Rua Nova", "parte": "contato", botao: "1"}
        corpo = client.post(endereco(inscricao), campos).content.decode()
        assert 'value="2904086"' in controle(corpo, "cep")
        assert "Confira o CEP: são 8 números." in corpo
        assert exigencia.vigente_de(inscricao).logradouro == ""

    def test_a_data_se_le_em_dia_mes_e_ano(self, client, inscricao):
        continuar(client, inscricao, "pessoais", {"data_de_nascimento": "7/3/1998"})
        assert exigencia.vigente_de(inscricao).data_de_nascimento.isoformat() == "1998-03-07"
        campo = controle(pagina(client, inscricao), "data_de_nascimento")
        assert 'value="07/03/1998"' in campo and "data-calendario" in campo

    def test_desmarcar_o_atendimento_apaga_o_que_havia(self, client, inscricao, campos_declarados):
        """D-005: a caixa é da página; para o servidor, texto vazio é não precisar."""
        client.post(
            endereco(inscricao),
            {**campos_declarados, "necessidade_especifica": "Libras", "guardar": "1"},
        )
        corpo = pagina(client, inscricao, parte="renda")
        assert " checked" in controle(corpo, "precisa-de-atendimento")
        assert " name=" not in controle(corpo, "precisa-de-atendimento"), "não é dado"
        continuar(client, inscricao, "renda", {"necessidade_especifica": ""})
        assert exigencia.vigente_de(inscricao).necessidade_especifica == ""


class TestDuasJanelas:
    """FR-14810: nada se sobrescreve sem a pessoa dizer."""

    @pytest.fixture
    def velha(self, client, inscricao, campos_declarados):
        """A revisão que uma janela aberta antes ainda exibe."""
        antiga = revisao(inscricao)
        client.post(endereco(inscricao), {**campos_declarados, "guardar": "1", "revisao": antiga})
        return antiga

    def test_a_janela_antiga_nao_sobrescreve_e_diz_por_que(self, client, inscricao, velha):
        resposta = client.post(
            endereco(inscricao),
            {"bairro": "Outro", "parte": "contato", "continuar": "1", "revisao": velha},
        )
        corpo = resposta.content.decode()
        assert "O requerimento mudou em outra janela" in corpo
        assert 'value="Outro"' in controle(corpo, "bairro"), "o que ela escreveu continua ali"
        assert exigencia.vigente_de(inscricao).bairro != "Outro"

    def test_em_dados_ela_recebe_a_revisao_para_decidir(self, client, inscricao, velha):
        dados = {"bairro": "Outro", "parte": "contato", "continuar": "1"}
        resposta = client.post(
            endereco(inscricao), {**dados, "revisao": velha}, headers=SEM_RECARREGAR
        )
        lido = resposta.json()
        assert resposta.status_code == 409 and lido["conflito"] is True
        assert str(lido["revisao"]) == revisao(inscricao)

        resposta = client.post(
            endereco(inscricao), {**dados, "revisao": lido["revisao"]}, headers=SEM_RECARREGAR
        )
        assert resposta.json()["ir"].endswith("?parte=renda")
        assert exigencia.vigente_de(inscricao).bairro == "Outro", "depois de ela dizer que sim"

    def test_repetir_o_que_ja_foi_gravado_nao_e_conflito(
        self, client, inscricao, velha, campos_declarados
    ):
        """O segundo clique, ou a nova tentativa depois de a resposta se perder."""
        resposta = client.post(
            endereco(inscricao),
            {**de("contato", campos_declarados), "parte": "contato", "continuar": "1"}
            | {"revisao": velha},
            headers=SEM_RECARREGAR,
        )
        assert resposta.json()["ir"].endswith("?parte=renda")

    @pytest.mark.parametrize("em_dados", [False, True])
    def test_continuar_o_que_outra_janela_ja_enviou_diz_isso(
        self, client, inscricao, velha, em_dados
    ):
        dados = {**declaracao(inscricao), "parte": "conferir", "enviar": "1", "aceite": "1"}
        client.post(endereco(inscricao), dados)
        assert exigencia.vigente_de(inscricao).status == nomes.ENVIADO
        resposta = client.post(
            endereco(inscricao),
            {"bairro": "Tarde demais", "parte": "contato", "continuar": "1"},
            headers=SEM_RECARREGAR if em_dados else {},
        )
        frase = "já foi enviado em outra janela, e o que está nesta tela não foi salvo"
        if em_dados:
            assert resposta.status_code == 409 and resposta.json()["ver"] is True
            assert frase in resposta.json()["frase"]
        else:
            assert frase in resposta.content.decode()

    def test_a_conferencia_antiga_nao_envia_o_que_ela_nao_mostrou(
        self, client, inscricao, velha, campos_declarados
    ):
        """FR-14804: a página que mudou por baixo se refaz, e nada é enviado."""
        aberta = revisao(inscricao)
        client.post(endereco(inscricao), {"bairro": "Trocado", "guardar": "1"})
        dados = {**declaracao(inscricao), "parte": "conferir", "enviar": "1", "aceite": "1"}
        resposta = client.post(endereco(inscricao), {**dados, "revisao": aberta})

        corpo = resposta.content.decode()
        assert "O requerimento mudou em outra janela" in corpo and "Trocado" in corpo
        assert exigencia.vigente_de(inscricao).status == nomes.RASCUNHO


class TestOEnvio:
    @pytest.fixture
    def pronto(self, client, inscricao, campos_declarados):
        client.post(endereco(inscricao), {**campos_declarados, "guardar": "1"})
        return inscricao

    def enviar(self, client, inscricao, *, aceite=True, headers=None, **mais):
        dados = {
            **declaracao(inscricao),
            "parte": "conferir",
            "enviar": "1",
            "revisao": revisao(inscricao),
            **mais,
        }
        if aceite:
            dados["aceite"] = "1"
        return client.post(endereco(inscricao), dados, headers=headers or {})

    def test_enviar_duas_vezes_e_um_envio_so(self, client, pronto):
        """FR-14812: a segunda vai para onde a primeira foi, sem erro e sem outro ato."""
        antes = revisao(pronto)
        for cabecalhos in ({}, {}, SEM_RECARREGAR):
            resposta = self.enviar(client, pronto, headers=cabecalhos, revisao=antes)
            destino = resposta.json()["ir"] if cabecalhos else resposta["Location"]
            assert destino == da_inscricao(pronto) + "#requerimento"
        assert exigencia.vigente_de(pronto).status == nomes.ENVIADO
        assert RegistroAuditoria.objects.filter(operation=nomes.OPERACAO_ENVIO).count() == 1

    def test_a_recusa_que_se_perdeu_nao_acusa_outra_janela(self, client, pronto):
        """Enviar sem respostas não muda nada, e a mesma página pode tentar de novo."""
        antes = revisao(pronto)
        self.enviar(client, pronto, aceite=False)
        assert revisao(pronto) == antes
        resposta = self.enviar(client, pronto, headers=SEM_RECARREGAR, revisao=antes)
        assert resposta.json()["ir"] == da_inscricao(pronto) + "#requerimento"

    def test_sem_aceite_a_caixa_recebe_a_marca(self, client, pronto):
        self.enviar(client, pronto, aceite=False)
        corpo = pagina(client, pronto)
        caixa = controle(corpo, "aceite")
        assert 'aria-invalid="true"' in caixa and "autofocus" in caixa and " checked" not in caixa
        assert "Marque a caixa para aceitar a declaração." in corpo
        em_dados = self.enviar(client, pronto, aceite=False, headers=SEM_RECARREGAR).json()
        assert "ir" in em_dados, "a página se refaz com a marca"

    def test_o_aceite_dado_continua_e_o_de_outra_versao_nao(self, client, pronto):
        """FR-14815."""
        client.post(endereco(pronto), {"estado_civil": "", "guardar": "1"})
        self.enviar(client, pronto)
        assert titulo(pagina(client, pronto)) == "Dados pessoais", "abre onde falta"
        outra = "00000000-0000-0000-0000-000000000000"
        client.post(endereco(pronto), {"estado_civil": "SOLTEIRO", "guardar": "1"})
        self.enviar(client, pronto, versao_exibida=outra)
        corpo = pagina(client, pronto)
        assert "Releia a declaração" in corpo and " checked" not in controle(corpo, "aceite")


class TestASessaoQueAcaba:
    """FR-14811."""

    def test_a_pagina_leva_ao_acesso_com_a_volta(self, client, inscricao):
        client.logout()
        client.cookies.clear()
        for resposta in (client.get(endereco(inscricao)), client.post(endereco(inscricao), {})):
            assert resposta.status_code == 302
            assert resposta["Location"].startswith(reverse("portal:acesso"))
            assert endereco(inscricao).replace("/", "%2F") in resposta["Location"]

    def test_o_script_recebe_a_noticia_e_a_pagina_fica(self, client, inscricao):
        client.cookies.clear()
        resposta = client.post(endereco(inscricao), {"parte": "contato"}, headers=SEM_RECARREGAR)
        assert resposta.status_code == 401
        assert resposta.json()["sessao"] is False
        assert resposta.json()["acesso"].startswith(reverse("portal:acesso"))

    @pytest.mark.parametrize("em_dados", [False, True])
    def test_o_prazo_que_vence_com_a_pagina_aberta_nao_apaga_nada(
        self, client, request, gestor, api_client, manager_headers, process_payload, em_dados
    ):
        """EC-3 da spec: recusa com a frase, e o que ela escreveu continua na tela."""
        request.getfixturevalue("raiz_de_arquivos")
        fx = jornada.Montagem(gestor, api_client, manager_headers, process_payload)
        cenario = jornada.montar("B", fx)
        pessoa = cenario.pessoa
        entrar_como(client, pessoa)
        client.get(endereco(pessoa))
        cenario.adiantar = timedelta(days=6)
        with cenario.relogio():
            entrar_como(client, pessoa)
            resposta = continuar(
                client,
                pessoa,
                "contato",
                {"bairro": "Escrito agora"},
                headers=SEM_RECARREGAR if em_dados else None,
            )
        if em_dados:
            assert resposta.status_code in (409, 422) and "ir" not in resposta.json()
            assert resposta.json()["frase"]
        else:
            assert resposta.status_code == 200
        assert exigencia.vigente_de(pessoa).bairro == ""

    def test_outra_pessoa_continua_sem_ver_nada(self, client, inscricao, campos_declarados):
        outro = CandidateIdentity.objects.create(subject="outra-pessoa", created_at=timezone.now())
        entrar_como(client, SimpleNamespace(identity_subject=outro.subject))
        assert client.get(endereco(inscricao)).status_code == 404
        conferir = reverse("portal:requerimento-conferir-mudanca", args=[inscricao.id])
        assert client.post(conferir, {"parte": "contato"}).status_code == 404


def test_a_renda_antiga_se_le_como_soma_da_familia():
    """242, FR-14432: a conferência e o enviado não chamam de "por pessoa" o que se declarou somado."""

    def renda(**declarado):
        requerimento = RequerimentoDeMatricula(**declarado)
        lida = partes.leitura(requerimento, menor=False)[-1]["linhas"]
        return [(linha["rotulo"], linha["valor"]) for linha in lida[:-1]]

    faixa = "De meio a 1 salário mínimo"
    assert renda(renda_familiar_faixa="DE_0_5_A_1") == [("Faixa de renda somada da família", faixa)]
    assert renda(renda_por_pessoa_faixa="DE_0_5_A_1") == [("Renda da família, por pessoa", faixa)]
    assert renda() == [("Renda da família, por pessoa", "")]


class TestAAtualizacao:
    """FR-14813: nada se grava antes do ato final, e a pessoa confere o que mudou."""

    @pytest.fixture
    def pessoa(
        self, client, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
    ):
        fx = jornada.Montagem(gestor, api_client, manager_headers, process_payload)
        montada = jornada.montar("B2", fx).pessoa
        entrar_como(client, montada)
        return montada

    def conferir(self, client, pessoa, campos, **mais):
        rota = reverse("portal:requerimento-conferir-mudanca", args=[pessoa.id])
        return client.post(rota, {**campos, "parte": "contato", **mais})

    def test_abre_na_conferencia_sem_etapas(self, client, pessoa):
        corpo = client.get(endereco(pessoa) + "?atualizando=1").content.decode()
        assert titulo(corpo) == "Confira e atualize"
        assert "Etapa " not in corpo
        assert corpo.count("data-edicao") == 4, "todas as respostas viajam juntas"
        assert "até você enviar a atualização, vale o que já enviou" in corpo

    def test_mostra_o_valor_de_antes_e_nao_grava(self, client, pessoa, campos_declarados):
        antes = exigencia.vigente_de(pessoa)
        lido = self.conferir(client, pessoa, {**campos_declarados, "numero": "9999"}).json()
        assert lido["mudou"] is True and lido["faltas"]["contato"] == []
        assert ", 9999" in lido["partes"]["contato"]
        assert f"Alterado. Antes: {antes.logradouro}" in lido["partes"]["contato"]
        assert "Alterado" not in lido["partes"]["renda"]
        depois = exigencia.vigente_de(pessoa)
        assert (depois.id, depois.revision) == (antes.id, antes.revision)

    def test_diz_o_que_falta_e_o_que_nao_se_le(self, client, pessoa, campos_declarados):
        lido = self.conferir(client, pessoa, {**campos_declarados, "cep": "123"}).json()
        assert lido["faltas"]["contato"] == ["cep"]
        torto = self.conferir(client, pessoa, {**campos_declarados, "data_de_nascimento": "99"})
        assert torto.status_code == 422 and torto.json()["campo"] == "data_de_nascimento"

    def test_mandar_de_novo_a_mesma_atualizacao_nao_e_conflito(
        self, client, pessoa, campos_declarados
    ):
        """FR-14812: a resposta se perdeu, e a pessoa tocou outra vez."""
        dados = {
            **campos_declarados,
            **declaracao(pessoa),
            "numero": "9999",
            "atualizando": "1",
            "enviar": "1",
            "aceite": "1",
            "anterior_exibido": str(exigencia.vigente_de(pessoa).id),
        }
        for _ in range(2):
            resposta = client.post(endereco(pessoa), dados, headers=SEM_RECARREGAR)
            assert resposta.json() == {"ir": da_convocacao(pessoa)}
        assert pessoa.requerimentos.count() == 2
        outra = client.post(endereco(pessoa), {**dados, "numero": "1"}, headers=SEM_RECARREGAR)
        assert outra.status_code == 409, "resposta diferente continua sendo conflito"
