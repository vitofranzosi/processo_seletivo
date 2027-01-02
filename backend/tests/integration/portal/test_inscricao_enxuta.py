"""A inscrição diz o necessário, e o que protege a pessoa continua à vista (288)."""

import re

import pytest
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from tests.fixtures.candidato import (
    MARIA,
    MODALIDADE_AC,
    PERFIL_DOCENTE,
    PERFIL_TECNICO,
    identificar,
)
from tests.fixtures.publicacao import encerrar_inscricoes
from tests.fixtures.selecao import DOCUMENTO_DE_TODOS, DOCUMENTO_DO_PERFIL
from tests.integration.portal.test_rascunho_anexado import _anexar, _limpo, _resumo
from tests.integration.portal.test_teto_no_portal import _com_teto, _enviar, _pronta

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]
PRAZO = re.compile(r"Envie até \d\d/\d\d/\d{4} às \d\dh\d\d ?\.")
INSTRUCAO = "Frente e verso em arquivo único."


def _tela(client, inscricao, rota="portal:inscricao"):
    corpo = client.get(reverse(rota, args=[inscricao.pk])).content.decode()
    return corpo.split("<main", 1)[1]


def _sem_gavetas(html):
    """O que se lê sem tocar em nada: das gavetas, só o nome."""
    return re.sub(r"(</summary>).*?(</details>)", r"\1\2", html, flags=re.S)


def _requisito(html, requisito):
    return html.split(f'id="requisito-{requisito}"')[1].split("</li>\n")[0]


def test_situacao_prazo_e_pendencia_seguem_juntos_depois_de_cada_arquivo(
    client, inscricao_de_maria
):
    """FR-19401: no fragmento, o prazo sumia da caixa depois do primeiro arquivo."""
    identificar(client, MARIA)
    falta = ["Faltam 2 documentos", "Falta 1 documento", "Documentos completos."]
    corpos = [_tela(client, inscricao_de_maria)]
    corpos += [
        _anexar(client, inscricao_de_maria, requisito)
        for requisito in (DOCUMENTO_DE_TODOS, DOCUMENTO_DO_PERFIL)
    ]
    for corpo, frase in zip(corpos, falta, strict=True):
        caixa = _limpo(_resumo(corpo))
        assert "Inscrição ainda não enviada" in caixa
        assert PRAZO.search(caixa), caixa
        assert frase in caixa

    revisao = _limpo(_tela(client, inscricao_de_maria, "portal:revisao"))
    assert "Inscrição ainda não enviada" in revisao and PRAZO.search(revisao)


def test_a_regra_do_arquivo_aparece_uma_vez_e_descreve_cada_campo(client, inscricao_de_maria):
    """FR-19402."""
    identificar(client, MARIA)
    corpo = _tela(client, inscricao_de_maria)
    assert _limpo(corpo).count("Só PDF, até 10 MB cada.") == 1
    assert corpo.count('aria-describedby="regra-dos-arquivos"') == corpo.count(
        'type="file" id="arquivo-'
    )
    assert corpo.index('id="regra-dos-arquivos"') < corpo.index('class="requisitos-lista"')
    # Só para quem está sem script, que não vê o nome do arquivo aparecer.
    assert "Nenhum arquivo escolhido" not in re.sub(r"<noscript>.*?</noscript>", "", corpo)
    assert "Nenhum arquivo escolhido" in corpo


def test_o_que_o_edital_pede_fica_a_vista_ate_anexar_e_a_um_toque_depois(
    client, inscricao_de_maria
):
    """FR-19403: o texto do Edital não some nem muda."""
    identificar(client, MARIA)
    antes = _requisito(_tela(client, inscricao_de_maria), DOCUMENTO_DE_TODOS)
    assert INSTRUCAO in _sem_gavetas(antes)

    _anexar(client, inscricao_de_maria, DOCUMENTO_DE_TODOS)

    depois = _requisito(_tela(client, inscricao_de_maria), DOCUMENTO_DE_TODOS)
    assert INSTRUCAO in depois and INSTRUCAO not in _sem_gavetas(depois)
    lido = _limpo(_sem_gavetas(depois))
    assert "O que o Edital pede em Documento de identificação" in lido
    assert "Trocar ou remover Documento de identificação" in lido


def test_a_revisao_avisa_antes_do_botao(client, selecao, candidatos_registrados):
    """FR-19404."""
    identificar(client, MARIA)
    revisao = _tela(client, _pronta(selecao, PERFIL_DOCENTE), "portal:revisao")
    assert revisao.index("Depois de enviar, não dá para alterar.") < revisao.index(
        ">Enviar inscrição</button>"
    )


def test_a_revisao_diz_que_falta_a_concorrencia_e_nao_oferece_enviar(
    client, selecao, candidatos_registrados
):
    """FR-19405: antes, só a recusa do envio dizia."""
    identificar(client, MARIA)
    inscricao = _pronta(selecao, PERFIL_DOCENTE)
    type(inscricao).objects.filter(pk=inscricao.pk).update(modality_id=None)

    revisao = _tela(client, inscricao, "portal:revisao")

    assert "Concorrência Falta escolher." in _limpo(revisao)
    assert f'{reverse("portal:inscricao", args=[inscricao.pk])}#modalidade">Escolher<' in revisao
    assert "Enviar inscrição" not in revisao


def test_o_nome_social_tem_destaque_e_o_decreto_fica_na_explicacao(client, candidatos_registrados):
    """FR-19406."""
    identificar(client, MARIA)
    corpo = client.get(reverse("portal:meus-dados")).content.decode()
    campo = corpo.split('class="campo nome-social"')[1].split("</details>")[0]
    assert 'id="nome_social"' in campo and "O que muda com o nome social</summary>" in campo
    assert "Decreto nº 8.727/2016" in campo and "Registro\n        Acadêmico" in campo
    assert "Decreto" not in _sem_gavetas(corpo)


def test_quem_atingiu_o_limite_le_o_prazo_e_nao_um_convite(
    client, api_client, selecao, candidatos_registrados
):
    _com_teto(api_client, selecao, 1)
    tecnico = _pronta(selecao, PERFIL_TECNICO)
    _enviar(_pronta(selecao, PERFIL_DOCENTE))
    identificar(client, MARIA)

    for corpo in (_tela(client, tecnico), _anexar(client, tecnico, DOCUMENTO_DE_TODOS)):
        caixa = _limpo(_resumo(corpo))
        assert "As inscrições terminam em" in caixa
        assert "Envie até" not in caixa and "Falta revisar e enviar" not in caixa
        assert "O envio é na próxima tela" not in corpo


def test_encerrado_o_prazo_nada_convida(client, api_client, selecao, inscricao_de_maria):
    """FR-19407."""
    identificar(client, MARIA)
    _anexar(client, inscricao_de_maria, DOCUMENTO_DE_TODOS)
    encerrar_inscricoes(api_client, selecao, timezone.now())
    for rota in ("portal:inscricao", "portal:revisao"):
        corpo = _limpo(_tela(client, inscricao_de_maria, rota))
        assert "O período de inscrições terminou" in corpo
        assert "Envie até" not in corpo and "ainda não enviada" not in corpo
        assert "não dá para alterar" not in corpo and "Falta escolher" not in corpo
        assert "Falta informar" not in corpo and ">Editar<" not in _tela(
            client, inscricao_de_maria, rota
        )


def test_a_vaga_tem_a_troca_ao_lado_e_nenhuma_frase_a_repete(client, selecao):
    """FR-19400, nas telas da entrada."""
    destino = reverse("portal:inscrever", args=[selecao.id, PERFIL_DOCENTE])
    client.get(reverse("portal:acesso"), {"destino": destino})
    email = _limpo(client.get(reverse("portal:acesso")).content.decode())
    assert "Não precisa de senha." in email
    client.post(reverse("portal:acesso"), {"email": "nova@exemplo.test"})
    corpo = client.get(reverse("portal:acesso-codigo")).content.decode()
    vaga = corpo.split('class="vaga-do-destino"')[1].split("</p>")[0]
    assert (
        f'href="{reverse("portal:selecao", args=[selecao.id])}"' in vaga and "Trocar vaga" in vaga
    )
    lido = _limpo(_sem_gavetas(corpo))
    assert "Código enviado para nova@exemplo.test" in lido
    assert "Não abre mais este e-mail?" in lido and "Entre por outro e-mail" not in lido


def test_a_concorrencia_escolhida_nao_se_cobra(client, inscricao_de_maria):
    identificar(client, MARIA)
    type(inscricao_de_maria).objects.filter(pk=inscricao_de_maria.pk).update(
        modality_id=MODALIDADE_AC
    )
    assert "Falta escolher" not in _tela(client, inscricao_de_maria, "portal:revisao")


def test_faltando_so_escolher_como_concorrer_a_tela_nao_diz_que_so_falta_enviar(
    client, inscricao_de_maria
):
    identificar(client, MARIA)
    for requisito in (DOCUMENTO_DE_TODOS, DOCUMENTO_DO_PERFIL):
        corpo = _anexar(client, inscricao_de_maria, requisito)
    for pagina in (corpo, _tela(client, inscricao_de_maria)):
        assert "Documentos completos." in _limpo(_resumo(pagina))
        assert "Falta revisar e enviar" not in pagina and "O envio é na próxima" not in pagina


def test_quem_ouve_a_tela_sabe_que_o_arquivo_esta_anexado(
    client, api_client, selecao, inscricao_de_maria
):
    """A linha continua a dizer "anexado" (211), e com o prazo fechado a data fica à vista."""
    identificar(client, MARIA)
    _anexar(client, inscricao_de_maria, DOCUMENTO_DE_TODOS)
    linha = _sem_gavetas(_requisito(_tela(client, inscricao_de_maria), DOCUMENTO_DE_TODOS))
    assert '<span class="oculto">Anexado:</span>' in linha

    encerrar_inscricoes(api_client, selecao, timezone.now())
    linha = _requisito(_tela(client, inscricao_de_maria), DOCUMENTO_DE_TODOS)
    assert re.search(r"anexado em \d\d/\d\d/\d{4}", linha) and "Trocar ou remover" not in linha


def test_sem_script_o_aviso_da_troca_de_vaga_fica_a_vista(client, selecao):
    """Com script, a pergunta vem na hora (`test_jornada_enxuta.py`). O Chromium da suíte, com o
    script desligado, não desenha o `<noscript>`: aqui se lê o HTML."""
    from tests.integration.portal.test_contexto_do_acesso import codigo

    destino = reverse("portal:inscrever", args=[selecao.id, PERFIL_DOCENTE])
    client.get(reverse("portal:acesso"), {"destino": destino})
    client.post(reverse("portal:acesso"), {"email": "nova@exemplo.test"})
    resposta = client.post(
        reverse("portal:acesso-codigo"), {"codigo": codigo(mail.outbox)}, follow=True
    )
    corpo = resposta.content.decode()
    avisos = " ".join(re.findall(r"<noscript>(.*?)</noscript>", corpo, re.S))
    assert "o que você digitou aqui não será salvo" in avisos
    assert 'data-por-salvar=""' in corpo and "trocar-vaga.js" in corpo

    recusada = client.post(reverse("portal:meus-dados"), {"nome": "Ana", "cpf": "1"})
    assert 'data-por-salvar="sim"' in recusada.content.decode()


def test_de_sua_inscricao_se_chega_aonde_se_corrige_o_nome(client, inscricao_de_maria):
    identificar(client, MARIA)
    volta = reverse("portal:inscricao", args=[inscricao_de_maria.pk])
    corpo = _tela(client, inscricao_de_maria)
    assert f'{reverse("portal:meus-dados")}?destino={volta}">Corrigir<' in corpo
