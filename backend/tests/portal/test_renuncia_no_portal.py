"""A renúncia à vaga pelo portal, pela sessão da pessoa convocada (208, US2).

O caminho inteiro: a página da convocação oferece no fim; as consequências não alteram nada; o
código vai ao e-mail principal; a confirmação exige código, declaração e o botão; e o que fica
depois diz a mesma situação na página da renúncia, na da convocação, em "Minhas inscrições" e no
acompanhamento.
"""

import re
from datetime import timedelta

import pytest
from django.core import mail
from django.test import RequestFactory
from django.urls import reverse
from django.utils import timezone
from django.utils.html import escape

from processo_seletivo.convocacao.application import renuncia as nucleo
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import (
    Convocacao,
    DesfechoDaConvocacao,
    RenunciaAVaga,
)
from processo_seletivo.identidade.application.associacao import associar_credencial
from processo_seletivo.identidade.models import DesafioDeAcesso
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.portal.renuncia import dados_do_comprovante
from tests.fixtures import jornada_do_convocado as jornada
from tests.fixtures.candidato import identificar
from tests.fixtures.duas_listas import montar_duas_listas
from tests.fixtures.jornada_do_convocado import encerrar_o_processo
from tests.fixtures.renuncia import (
    identidade_de,
    registrar_a_renuncia,
    renuncia_de,
    tornar_sem_efeito,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

CODIGO_NO_EMAIL = re.compile(r"^\s{4}(\d+)\s*$", re.MULTILINE)


@pytest.fixture
def cenario(gestor, api_client, manager_headers, process_payload):
    montado = montar_duas_listas(gestor, api_client, manager_headers, process_payload)
    montado.publicar(*montado.chamar_nas_duas())
    return montado


@pytest.fixture
def sessao(client, cenario):
    identificar(client, identidade_de(cenario.pessoa))
    mail.outbox.clear()
    return client


def url(nome, cenario, *extra):
    return reverse(f"portal:{nome}", args=[cenario.pessoa, *extra])


def ler(client, destino, status=200):
    resposta = client.get(destino)
    assert resposta.status_code == status, resposta
    return resposta.content.decode()


def leitura_de(pagina):
    return re.search(r'name="leitura" value="([^"]*)"', pagina).group(1)


def pedir_codigo(client, cenario):
    pagina = ler(client, url("renunciar-a-vaga", cenario))
    resposta = client.post(url("renunciar-a-vaga", cenario), {"leitura": leitura_de(pagina)})
    assert resposta["Location"] == url("confirmar-renuncia", cenario)
    return CODIGO_NO_EMAIL.search(mail.outbox[-1].body).group(1)


def confirmar(client, cenario, **campos):
    return client.post(url("confirmar-renuncia", cenario), campos)


class TestAOferta:
    def test_a_pagina_da_convocacao_oferece_no_fim(self, sessao, cenario):
        pagina = ler(sessao, url("convocacao", cenario))

        assert "Não vou ocupar esta vaga" in pagina
        assert url("renunciar-a-vaga", cenario) in pagina
        # Discreta: a página existe para quem vai ocupar a vaga (UX-2900).
        assert re.search(r'class="secundario acao-de-cancelar"[^>]*>Desistir desta vaga', pagina)

    def test_a_oferta_vem_recolhida(self, sessao, cenario):
        """UX-2900: aberta, na convocação sem documento, ela seria o único botão da página."""
        pagina = ler(sessao, url("convocacao", cenario))
        bloco = pagina.split('<details class="desistencia">')[1].split("</details>")[0]

        assert "Desistir desta vaga" in bloco
        assert "Precisa de ajuda com os documentos ou com o prazo?" in bloco
        assert pagina.count("Desistir desta vaga") == 1

    def test_com_a_chave_desligada_a_pagina_nao_fala_disso(self, sessao, cenario, settings):
        settings.RENUNCIA_A_VAGA = False

        assert "Não vou ocupar esta vaga" not in ler(sessao, url("convocacao", cenario))
        resposta = sessao.get(url("renunciar-a-vaga", cenario))
        assert resposta["Location"] == url("convocacao", cenario)

    def test_quem_e_menor_le_com_quem_falar_e_nao_ve_botao(self, sessao, cenario):
        from datetime import timedelta

        from django.utils import timezone

        # A coluna é da Inscrição enviada, que o banco não deixa alterar: a leitura é que se troca.
        from processo_seletivo.convocacao.application import renuncia as nucleo

        hoje = timezone.localdate()
        original = nucleo.dominio.e_menor
        try:
            nucleo.dominio.e_menor = lambda nascimento, dia: original(
                hoje - timedelta(days=17 * 365), dia
            )
            pagina = ler(sessao, url("convocacao", cenario))
        finally:
            nucleo.dominio.e_menor = original

        assert "Não vou ocupar esta vaga" in pagina
        assert "é tratada diretamente com" in pagina
        assert "Desistir desta vaga" not in pagina

    def test_com_o_processo_encerrado_nada_se_oferece(self, sessao, cenario):
        encerrar_o_processo(cenario.edital)

        assert "Não vou ocupar esta vaga" not in ler(sessao, url("convocacao", cenario))


class TestAAlternativaNaConsequencia:
    """UX-2906: quem não quer a vaga acha o caminho onde lê o que acontece se não agir."""

    @pytest.fixture
    def com_documento(self, client, gestor, api_client, manager_headers, process_payload):
        fx = jornada.Montagem(gestor, api_client, manager_headers, process_payload)
        pessoa = jornada.montar("A", fx).pessoa
        identificar(client, identidade_de(pessoa))
        return reverse("portal:convocacao", args=[pessoa.pk]), pessoa

    def test_vem_depois_da_acao_principal_e_nao_e_botao(self, client, com_documento):
        destino, pessoa = com_documento
        pagina = ler(client, destino)
        frase = re.search(r'<p class="consequencia">(.*?)</p>', pagina, re.S).group(1)

        assert "Se não quiser a vaga, você pode" in frase
        assert f'<a href="{reverse("portal:renunciar-a-vaga", args=[pessoa.pk])}">' in frase
        assert "class=" not in frase
        assert pagina.index('class="acao-da-chamada"') < pagina.index('class="consequencia"')

    def test_a_quem_nao_pode_pelo_portal_a_frase_nao_oferece(
        self, client, com_documento, monkeypatch
    ):
        monkeypatch.setattr(nucleo.dominio, "e_menor", lambda nascimento, dia: True)
        pagina = ler(client, com_documento[0])

        assert 'class="consequencia"' in pagina
        assert "Se não quiser a vaga" not in pagina
        assert "é tratada diretamente com" in pagina

    def test_sem_documento_nem_prazo_ela_esta_em_o_que_fazer(
        self, sessao, cenario, sem_contato_declarado
    ):
        """Sem prazo não há frase de consequência, e o bloco recolhido seria o único caminho."""
        pagina = ler(sessao, url("convocacao", cenario))
        o_que_fazer = pagina.split('class="o-que-fazer"')[1].split("</section>")[0]

        assert 'class="consequencia"' not in pagina
        assert "Se não quiser a vaga, você pode" in o_que_fazer
        assert f'<a href="{url("renunciar-a-vaga", cenario)}">' in o_que_fazer
        assert o_que_fazer.index('class="acao-da-chamada"') < o_que_fazer.index("Se não quiser")
        assert pagina.count("Se não quiser a vaga") == 1

    def test_com_aceite_em_outra_lista_a_frase_nao_convida(self, sessao, cenario):
        """A renúncia alcança a vaga já aceita, e "a vaga" seria lida como a desta convocação."""
        na_ampla = Convocacao.objects.get(inscricao_id=cenario.pessoa, lista_id=None)
        cenario.desfechar(na_ampla.id, nomes.ACEITE, chave="208-aceite-ampla")

        pagina = ler(sessao, url("convocacao", cenario))

        # A página mostra a outra, em aberto; o caminho continua no bloco do fim, que diz do aceite.
        assert '<h2 id="o-que-fazer-titulo">' in pagina
        assert "Se não quiser a vaga" not in pagina
        assert "Você já aceitou esta vaga e ainda pode desistir dela." in pagina

    def test_com_documento_a_pedir_e_aceite_em_outra_lista_tambem_nao(
        self, client, com_documento, monkeypatch
    ):
        monkeypatch.setattr(nucleo.Admissao, "com_aceite", True)
        pagina = ler(client, com_documento[0])

        assert 'class="consequencia"' in pagina
        assert "Se não quiser a vaga" not in pagina

    def test_com_a_chave_desligada_a_frase_e_a_de_antes(self, client, com_documento, settings):
        settings.RENUNCIA_A_VAGA = False
        pagina = ler(client, com_documento[0])

        assert 'class="consequencia"' in pagina
        assert "Se não quiser a vaga" not in pagina
        assert "desistencia" not in pagina


class TestAsConsequencias:
    def test_dizem_o_que_muda_e_nao_alteram_nada(self, sessao, cenario):
        pagina = ler(sessao, url("renunciar-a-vaga", cenario))

        assert "Nada foi registrado ainda." in pagina
        assert "em todas as listas desta inscrição" in pagina
        assert "Você não poderá desfazer a renúncia." in pagina
        assert re.search(r'class="principal"[^>]*>Voltar sem renunciar', pagina)
        assert mail.outbox == []
        assert not RenunciaAVaga.objects.exists()

    def test_as_listas_ditas_sao_as_dela(self, sessao, cenario):
        """Ampla e PPI; a de PcD, em que ela não concorre, não se diz."""
        pagina = ler(sessao, url("renunciar-a-vaga", cenario))
        bloco = pagina.split("<dt>Convocações que se encerram</dt>")[1].split("</dd>")[0]

        assert "Ampla concorrência" in bloco
        assert "PPI" in bloco
        assert "PCD" not in bloco.upper()
        # Convocada nas duas, a linha das listas repetiria a das convocações.
        assert "<dt>Listas</dt>" not in pagina

    def test_o_email_aparece_mascarado(self, sessao, cenario):
        email = identidade_de(cenario.pessoa).email

        pagina = ler(sessao, url("renunciar-a-vaga", cenario))

        assert f"{email[:2]}•••@" in pagina
        assert email not in pagina
        assert "Sem ele, nada é registrado." in pagina

    def test_outra_pessoa_le_inexistente(self, client, cenario):
        identificar(client, identidade_de(cenario.titular))

        for nome in ("renunciar-a-vaga", "confirmar-renuncia", "renuncia"):
            assert client.get(url(nome, cenario)).status_code == 404

    def test_sem_sessao_vai_ao_acesso(self, client, cenario):
        assert client.get(url("renunciar-a-vaga", cenario)).status_code == 302
        assert not RenunciaAVaga.objects.exists()

    def test_o_que_mudou_desde_a_leitura_volta_a_ser_lido(self, sessao, cenario):
        resposta = sessao.post(url("renunciar-a-vaga", cenario), {"leitura": "outra"})

        assert resposta.status_code == 409
        assert "Leia de novo o que acontece" in resposta.content.decode()
        assert mail.outbox == []


class TestAConfirmacao:
    def test_a_confirmacao_sem_ter_lido_volta_as_consequencias(self, sessao, cenario):
        resposta = sessao.get(url("confirmar-renuncia", cenario))

        assert resposta["Location"] == url("renunciar-a-vaga", cenario)

    @pytest.mark.django_db(transaction=True)
    def test_o_caminho_inteiro(self, sessao, cenario):
        """Transacional: o recibo sai depois do commit e **antes** da resposta, como no servidor."""
        codigo = pedir_codigo(sessao, cenario)
        pagina = ler(sessao, url("confirmar-renuncia", cenario))
        assert ">Confirmar minha renúncia à vaga</button>" in pagina
        assert "Declaro que renuncio, de forma definitiva" in pagina

        resposta = confirmar(sessao, cenario, codigo=codigo, ciente="sim")

        assert resposta["Location"] == url("renuncia", cenario)
        ato = RenunciaAVaga.objects.get()
        pagina = ler(sessao, url("renuncia", cenario))
        assert "Você renunciou a esta vaga" in pagina
        assert ato.protocolo in pagina
        assert "Sua renúncia está confirmada." in pagina
        assert "Você não precisa fazer mais nada." in pagina
        assert "Enviamos um recibo para os e-mails da sua conta." in pagina

    @pytest.mark.parametrize(
        ("campos", "frase"),
        [
            ({"codigo": "000000", "ciente": "sim"}, "Código incorreto."),
            ({"codigo": "", "ciente": "sim"}, "Digite o código que enviamos"),
            ({"codigo": "123456"}, "Marque a declaração"),
        ],
    )
    def test_a_recusa_diz_o_que_falta_e_que_nada_foi_registrado(
        self, sessao, cenario, campos, frase
    ):
        pedir_codigo(sessao, cenario)

        resposta = confirmar(sessao, cenario, **campos)

        pagina = resposta.content.decode()
        assert resposta.status_code == 422
        assert frase in pagina
        assert "Nada foi registrado." in pagina
        assert 'role="alert" tabindex="-1" data-recusa' in pagina
        assert not RenunciaAVaga.objects.exists()

    def test_outro_codigo_e_dito_na_tela(self, sessao, cenario):
        """UX-2910. O pedido mora ao lado do campo, e a página dizia o mesmo com e sem ele."""
        pedir_codigo(sessao, cenario)
        pagina = ler(sessao, url("confirmar-renuncia", cenario))
        assert "Enviamos outro código" not in pagina
        assert re.search(r'form="outro-codigo">peça outro código</button>', pagina)
        # A espera entre dois envios não é o que se mede aqui.
        DesafioDeAcesso.objects.update(criado_em=timezone.now() - timedelta(minutes=2))

        sessao.post(
            url("renunciar-a-vaga", cenario), {"leitura": leitura_de(pagina), "outro": "sim"}
        )

        assert "Enviamos outro código. Use o mais recente." in ler(
            sessao, url("confirmar-renuncia", cenario)
        )

    @pytest.mark.django_db(transaction=True)
    def test_com_o_correio_fora_a_renuncia_vale_e_a_pagina_diz_que_o_recibo_nao_saiu(
        self, sessao, cenario, monkeypatch
    ):
        """UX-2910. Transacional, como o caminho inteiro: a falha é sabida antes da resposta."""
        codigo = pedir_codigo(sessao, cenario)

        def fora_do_ar(**_):
            raise OSError("sem correio")

        monkeypatch.setattr(
            "processo_seletivo.inscricoes.application.mensagem.entregar", fora_do_ar
        )
        confirmar(sessao, cenario, codigo=codigo, ciente="sim")

        assert RenunciaAVaga.objects.count() == 1
        pagina = ler(sessao, url("renuncia", cenario))
        assert "Enviamos um recibo" not in pagina
        assert "O recibo por e-mail não saiu. Baixe o comprovante e guarde-o." in pagina

    def test_quem_ja_renunciou_ve_a_renuncia_em_qualquer_passo(self, sessao, cenario):
        renuncia_de(cenario.pessoa)

        for nome in ("renunciar-a-vaga", "confirmar-renuncia"):
            assert sessao.get(url(nome, cenario))["Location"] == url("renuncia", cenario)


class TestORecibo:
    def test_vai_a_toda_credencial_sem_dado_pessoal(
        self, sessao, cenario, django_capture_on_commit_callbacks
    ):
        pessoa = identidade_de(cenario.pessoa)
        associar_credencial(identificar(sessao, pessoa), "outra-caixa@ex.br", "outra-caixa@ex.br")
        codigo = pedir_codigo(sessao, cenario)
        mail.outbox.clear()

        with django_capture_on_commit_callbacks(execute=True):
            confirmar(sessao, cenario, codigo=codigo, ciente="sim")

        recibos = [m for m in mail.outbox if m.subject.startswith("Você renunciou à vaga")]
        assert {m.to[0] for m in recibos} == {pessoa.email, "outra-caixa@ex.br"}
        corpo = recibos[0].body
        assert RenunciaAVaga.objects.get().protocolo in corpo
        assert url("renuncia", cenario) in corpo
        assert "Se não foi você" in corpo
        assert "Sua renúncia à vaga está confirmada." in corpo
        assert "Perfil de Vaga: " in corpo
        for proibido in (pessoa.nome, pessoa.cpf):
            assert proibido not in corpo


class TestDepois:
    def test_a_convocacao_diz_a_renuncia_no_lugar_do_prazo(self, sessao, cenario):
        ato = renuncia_de(cenario.pessoa)

        pagina = ler(sessao, url("convocacao", cenario))

        assert "Você renunciou a esta vaga" in pagina
        assert ato.protocolo in pagina
        assert "Não vou ocupar esta vaga" not in pagina
        assert "Prazo" not in pagina.split('id="titulo-da-chamada"')[1].split("</main>")[0]
        assert "desistir dela" not in pagina
        # O comprovante está aqui mesmo, e não noutra página que repete a frase (UX-2907).
        assert url("comprovante-de-renuncia", cenario, ato.pk) in pagina

    def test_a_pagina_da_renuncia_e_a_da_convocacao_dizem_o_mesmo(self, sessao, cenario, gestor):
        """UX-2907, UX-2908: uma composição só, com a parte da pessoa separada da comissão."""
        ato = renuncia_de(cenario.pessoa)

        def composicoes():
            for nome in ("renuncia", "convocacao"):
                pagina = ler(sessao, url(nome, cenario))
                yield pagina.split('class="conclusao-da-renuncia')[1].split('class="nao-foi-voce"')[
                    0
                ]

        da_renuncia, da_convocacao = composicoes()
        assert da_renuncia == da_convocacao
        assert "À espera" in da_renuncia
        assert 'aria-current="step"' in da_renuncia

        registrar_a_renuncia(gestor, ato)

        da_renuncia, da_convocacao = composicoes()
        assert da_renuncia == da_convocacao
        assert "A comissão registrou a sua renúncia." in da_renuncia
        assert "À espera" not in da_renuncia
        assert "aria-current" not in da_renuncia

    def test_a_tela_identifica_a_vaga_como_o_comprovante(self, sessao, cenario):
        """UX-2909: os mesmos valores, e lidos do mesmo ato."""
        ato = renuncia_de(cenario.pessoa)
        pagina = ler(sessao, url("renuncia", cenario))
        campos = dict(dados_do_comprovante(RequestFactory().get("/"), ato)["campos"])

        for rotulo, no_comprovante in (
            ("Perfil de Vaga", "Perfil de Vaga"),
            ("Listas", "Listas alcançadas"),
            ("Renúncia confirmada em", "Renúncia confirmada em"),
        ):
            assert f"<dt>{rotulo}</dt><dd>{escape(campos[no_comprovante])}</dd>" in pagina

    def test_a_lista_e_o_acompanhamento_dizem_a_mesma_situacao(self, sessao, cenario, gestor):
        ato = renuncia_de(cenario.pessoa)
        lista = reverse("portal:inscricoes")
        for pagina in (ler(sessao, lista), ler(sessao, url("acompanhamento", cenario))):
            assert "Renúncia à vaga confirmada" in pagina
            assert "Convocação aberta" not in pagina

        registrar_a_renuncia(gestor, ato)

        for pagina in (ler(sessao, lista), ler(sessao, url("acompanhamento", cenario))):
            assert "Renúncia à vaga registrada" in pagina
        assert "Renúncia registrada" in ler(sessao, url("renuncia", cenario))

    def test_encerrado_o_processo_sem_registro_a_pagina_diz_isso(self, sessao, cenario):
        renuncia_de(cenario.pessoa)
        encerrar_o_processo(cenario.edital)

        pagina = ler(sessao, url("renuncia", cenario))
        assert "foi encerrado antes do registro pela comissão" in pagina
        assert "Não foi feito" in pagina
        # Nada de promessa nem de marca de conclusão no que não aconteceu.
        assert "À espera" not in pagina
        assert 'class="conclusao-da-renuncia encerrada"' in pagina

    def test_sem_efeito_a_convocacao_volta_com_o_motivo(self, sessao, cenario, gestor):
        ato = renuncia_de(cenario.pessoa)
        tornar_sem_efeito(gestor, ato, motivo="A pessoa informou que não fez o pedido.")

        pagina = ler(sessao, url("convocacao", cenario))
        assert "A sua convocação voltou a valer" in pagina
        assert "Não vou ocupar esta vaga" in pagina
        decisao = ler(sessao, url("renuncia", cenario))
        assert "A pessoa informou que não fez o pedido." in decisao
        assert "Renúncia à vaga" not in ler(sessao, reverse("portal:inscricoes"))

    def test_nada_no_portal_desfaz_a_renuncia(self, sessao, cenario):
        renuncia_de(cenario.pessoa)

        pagina = ler(sessao, url("renuncia", cenario)).split('id="conteudo"')[-1]

        for palavra in ("Desfazer", "Cancelar a renúncia", "Pedir revisão"):
            assert palavra not in pagina
        assert Inscricao.objects.get(pk=cenario.pessoa).status == Inscricao.Status.SUBMETIDA


class TestOComprovante:
    def test_e_o_mesmo_arquivo_antes_e_depois_do_registro(self, sessao, cenario, gestor):
        """D-017: descreve a renúncia, e nunca o andamento dela."""
        ato = renuncia_de(cenario.pessoa)
        destino = url("comprovante-de-renuncia", cenario, ato.pk)

        antes = sessao.get(destino)
        registrar_a_renuncia(gestor, ato)
        depois = sessao.get(destino)

        assert antes["Content-Type"] == "application/pdf"
        assert ato.protocolo in antes["Content-Disposition"]
        assert antes.content == depois.content
        assert DesfechoDaConvocacao.objects.filter(renuncia=ato).exists()

    def test_outra_pessoa_nao_o_baixa(self, client, cenario):
        ato = renuncia_de(cenario.pessoa)
        identificar(client, identidade_de(cenario.titular))

        assert client.get(url("comprovante-de-renuncia", cenario, ato.pk)).status_code == 404
        do_outro = reverse("portal:comprovante-de-renuncia", args=[cenario.titular, ato.pk])
        assert client.get(do_outro).status_code == 404
