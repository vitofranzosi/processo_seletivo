"""A página da pessoa: acesso, mensagens, linha do tempo e o que ela pode fazer (236)."""

import re
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.apoio.application import acesso, linha, pessoa, possibilidades, resposta
from processo_seletivo.apoio.domain import frases, natureza, nomes
from processo_seletivo.apoio.models import EnvioDeMensagem, TentativaNaoConcluida
from processo_seletivo.avisos.domain import nomes as dos_avisos
from processo_seletivo.convocacao.domain import nomes as da_convocacao
from processo_seletivo.identidade.application.associacao import associar_credencial
from processo_seletivo.identidade.models import CandidateEmail, CandidateIdentity, DesafioDeAcesso
from processo_seletivo.inscricoes.models import Inscricao
from tests.fixtures.cancelamento import enviar, fechar_o_prazo
from tests.fixtures.candidato import CPF_MARIA, MARIA, TELEFONE, identificar
from tests.integration.apoio.test_procura import pedir_codigo

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _conta():
    return CandidateIdentity.objects.get(subject=MARIA.subject)


_DETALHE = {dos_avisos.FALHA_DEFINITIVA: "SMTPRecipientsRefused 550: recusa definitiva"}


def _enviar_mensagem(resultado, *, ha=timedelta(minutes=5), detalhe="", **campos):
    base = {
        "tipo": nomes.CODIGO_DE_ACESSO,
        "endereco": MARIA.email,
        "iniciado_em": timezone.now() - ha,
        "resultado": resultado,
        "detalhe_tecnico": detalhe or _DETALHE.get(resultado, ""),
    }
    return EnvioDeMensagem.objects.create(**{**base, **campos})


@pytest.fixture
def ler(equipe):
    ator = equipe("apoio").ator
    return lambda **filtro: pessoa.ler(ator, _conta(), **filtro)


@pytest.fixture
def abrir(equipe):
    """O texto da página, como quem atende a lê."""

    def _abrir(papel="apoio", query=""):
        resposta = equipe(papel).get(reverse("interface:apoio-pessoa", args=[_conta().pk]) + query)
        assert resposta.status_code == 200
        return resposta.content.decode()

    return _abrir


@pytest.fixture
def enviada(pronta):
    enviar(pronta)
    pronta.refresh_from_db()
    return pronta


# --- Consegue entrar? ----------------------------------------------------------------------------


def _veredito(ler):
    return ler().acesso.veredito


def test_o_codigo_usado_diz_que_entra(ler, inscricao_de_maria):
    pedir_codigo(MARIA.email, usado=True)
    assert _veredito(ler) == acesso.ENTRA


def test_sem_registro_nada_se_afirma(ler, inscricao_de_maria):
    assert _veredito(ler) == acesso.SEM_NOTICIA


def test_a_recusa_depois_do_ultimo_uso_e_impedimento_provavel(ler, inscricao_de_maria):
    pedir_codigo(MARIA.email, usado=True, ha=timedelta(days=3))
    _enviar_mensagem(dos_avisos.FALHA_DEFINITIVA)
    assert _veredito(ler) == acesso.IMPEDIDA


def test_a_recusa_antes_do_ultimo_uso_ja_passou(ler, inscricao_de_maria):
    _enviar_mensagem(dos_avisos.FALHA_DEFINITIVA, ha=timedelta(days=3))
    pedir_codigo(MARIA.email, usado=True)
    assert _veredito(ler) == acesso.ENTRA


def test_basta_um_email_bom_para_nao_haver_impedimento(ler, inscricao_de_maria):
    _enviar_mensagem(dos_avisos.FALHA_DEFINITIVA)
    CandidateEmail.objects.create(
        identidade=_conta(),
        email_canonico="outra@exemplo.test",
        email_como_informado="outra@exemplo.test",
        principal=False,
        verified_at=timezone.now(),
        created_at=timezone.now(),
    )
    assert _veredito(ler) != acesso.IMPEDIDA


def test_a_caixa_usada_e_depois_recusada_nao_prova_que_entra(ler, inscricao_de_maria):
    """A outra caixa não tem notícia: nada se afirma, nem que sim nem que não."""
    pedir_codigo(MARIA.email, usado=True, ha=timedelta(days=3))
    _enviar_mensagem(dos_avisos.FALHA_DEFINITIVA)
    associar_credencial(_conta(), "outra@exemplo.test", "outra@exemplo.test")
    assert _veredito(ler) == acesso.SEM_NOTICIA


def test_o_resultado_indeterminado_nao_e_dito_como_nao_saiu(ler, abrir, inscricao_de_maria):
    _enviar_mensagem(dos_avisos.INDETERMINADA, detalhe="TimeoutError: a conexão caiu")
    assert _veredito(ler) == acesso.DUVIDA
    corpo = abrir()
    assert "Não se sabe se a última mensagem saiu" in corpo
    assert "A última mensagem não saiu" not in corpo


def test_a_falha_do_servico_e_duvida_e_nao_impedimento(ler, inscricao_de_maria):
    _enviar_mensagem(dos_avisos.FALHA_TEMPORARIA)
    assert _veredito(ler) == acesso.DUVIDA


@pytest.mark.parametrize(
    "detalhe",
    ["SMTPSenderRefused 550: recusa definitiva", "SMTPDataError 554: recusa definitiva"],
)
def test_a_recusa_do_remetente_ou_do_conteudo_e_problema_nosso(
    ler, abrir, inscricao_de_maria, detalhe
):
    _enviar_mensagem(dos_avisos.FALHA_DEFINITIVA, detalhe=detalhe)
    assert _veredito(ler) == acesso.DUVIDA
    corpo = abrir()
    assert "recusou a mensagem do GPS, e não o endereço" in corpo
    assert "provavelmente não recebe" not in corpo


def test_a_noticia_de_outra_unidade_nao_da_data_nem_veredito(ler, inscricao_de_maria):
    _enviar_mensagem(
        dos_avisos.FALHA_DEFINITIVA, inscricao_id="00000000-0000-4000-8000-000000000001"
    )
    lido = ler().acesso
    assert lido.veredito == acesso.SEM_NOTICIA
    assert lido.caixas[0].noticia_em is None


def test_impedida_e_com_prazo_o_aviso_vem_primeiro_com_o_telefone(ler, abrir, pronta):
    _enviar_mensagem(dos_avisos.FALHA_DEFINITIVA)
    corpo = abrir()
    assert "provavelmente não recebe nossos e-mails" in corpo
    assert TELEFONE in corpo
    assert corpo.index("aviso-com-prazo") < corpo.index("titulo-inscricoes")
    assert "Ela provavelmente não está vendo" in corpo
    # Quem não entra não recebe a orientação de entrar, nem a resposta por e-mail.
    assert "Resposta sugerida" not in corpo
    assert "entre no portal" not in corpo


def test_impedida_sem_prazo_nao_expoe_o_telefone(ler, abrir, pronta, monkeypatch):
    fechar_o_prazo(monkeypatch)
    _enviar_mensagem(dos_avisos.FALHA_DEFINITIVA)
    lida = ler()
    if lida.aviso is None:
        assert TELEFONE not in abrir()


# --- O que a página nunca mostra -----------------------------------------------------------------


def test_nem_cpf_completo_nem_telefone_nem_nome_de_arquivo(abrir, enviada):
    corpo = abrir("gestor")
    for proibido in (CPF_MARIA, "12345678909", TELEFONE, "rg.pdf", "diploma.pdf"):
        assert proibido not in corpo
    assert "***.456.789-**" in corpo


def test_os_marcadores_do_prototipo_nao_existem(abrir, enviada):
    corpo = abrir("gestor").lower()
    for marcador in ("protótipo", "registro novo", "já gravado", "chamado", "p0"):
        assert not re.search(rf"\b{marcador}\b", re.sub(r"<[^>]*>", " ", corpo)), marcador


# --- Mensagens -----------------------------------------------------------------------------------


def test_aceita_nunca_e_dita_entregue_e_codigo_usado_e_recebida(ler, inscricao_de_maria):
    pedido = pedir_codigo(MARIA.email, usado=True)
    _enviar_mensagem(dos_avisos.ACEITA, pedido_id=pedido.pk)
    _enviar_mensagem(dos_avisos.ACEITA, tipo=nomes.CONFIRMACAO_DA_INSCRICAO)
    resultados = {m.nome: m.resultado for m in ler().mensagens}
    assert "a mensagem foi recebida" in resultados["Código de acesso"]
    assert resultados["Confirmação da inscrição"] == "Saiu do GPS"


def test_o_motivo_da_recusa_e_dito_em_palavras(ler, abrir, inscricao_de_maria):
    _enviar_mensagem(
        dos_avisos.FALHA_DEFINITIVA,
        detalhe="SMTPRecipientsRefused 550: recusa definitiva",
        identificador="<abc@exemplo.test>",
    )
    corpo = abrir()
    assert "recusou o endereço em definitivo (resposta 550)" in corpo
    assert "SMTPRecipientsRefused" not in corpo
    assert "&lt;abc@exemplo.test&gt;" in corpo


def test_a_mensagem_de_inscricao_em_outra_unidade_nao_aparece(ler, inscricao_de_maria):
    _enviar_mensagem(
        dos_avisos.ACEITA,
        tipo=nomes.CONFIRMACAO_DA_INSCRICAO,
        pessoa=MARIA.subject,
        inscricao_id="00000000-0000-4000-8000-000000000001",
    )
    assert ler().mensagens == []


# --- Linha do tempo ------------------------------------------------------------------------------


def test_a_linha_reune_as_tres_fontes_na_ordem(ler, client, maria):
    pedir_codigo(MARIA.email, usado=True, ha=timedelta(hours=2))
    client.post(reverse("portal:revisao", args=[maria.id]), {"veracidade": "on", "ciencia": "on"})
    lida = ler().linha
    eventos = lida.eventos
    titulos = [evento.titulo for evento in eventos]
    assert titulos[0] == "Tentou enviar a inscrição"
    assert "Começou a inscrição" in titulos
    assert [e.titulo for e in lida.acessos] == ["Entrou no portal", "Pediu o código de acesso"]
    assert eventos[0].detalhe.startswith("Faltava documento: ")
    assert [e.quando for e in eventos] == sorted((e.quando for e in eventos), reverse=True)


def test_o_filtro_por_edital_deixa_so_os_dele(ler, client, maria):
    pedir_codigo(MARIA.email, usado=True)
    so_dele = ler(edital_id=maria.edital_id).linha.eventos
    assert so_dele and {e.edital_id for e in so_dele} == {maria.edital_id}


def test_o_codigo_pedido_noutra_unidade_nao_aparece(ler, inscricao_de_maria):
    """EC-1: a página não diz, nem de passagem, que há inscrição em outra unidade."""
    aqui, la = (
        pedir_codigo(MARIA.email, finalidade=DesafioDeAcesso.Finalidade.RENUNCIAR_A_VAGA)
        for _ in range(2)
    )
    DesafioDeAcesso.objects.filter(pk=aqui.pk).update(alvo_id=inscricao_de_maria.pk)
    DesafioDeAcesso.objects.filter(pk=la.pk).update(alvo_id="00000000-0000-4000-8000-000000000001")
    (pedido,) = ler().linha.acessos
    assert (pedido.titulo, pedido.vezes) == ("Pediu o código para renunciar à vaga", 1)


def test_a_mensagem_do_codigo_pedido_noutra_unidade_tambem_nao(ler, inscricao_de_maria):
    """A linha do tempo já o escondia; "Mensagens" ainda o mostrava como código de acesso."""
    renunciar = DesafioDeAcesso.Finalidade.RENUNCIAR_A_VAGA
    aqui, la, entrar = (
        pedir_codigo(MARIA.email, finalidade=renunciar),
        pedir_codigo(MARIA.email, finalidade=renunciar),
        pedir_codigo(MARIA.email),
    )
    DesafioDeAcesso.objects.filter(pk=aqui.pk).update(alvo_id=inscricao_de_maria.pk)
    DesafioDeAcesso.objects.filter(pk=la.pk).update(alvo_id="00000000-0000-4000-8000-000000000001")
    for pedido in (aqui, la, entrar):
        _enviar_mensagem(dos_avisos.ACEITA, pedido_id=pedido.pk)
    _enviar_mensagem(dos_avisos.ACEITA)
    assert len(ler().mensagens) == 3


def test_vinte_por_vez_e_depois_todos(ler, abrir, inscricao_de_maria):
    for n in range(30):
        TentativaNaoConcluida.objects.create(
            ocorrida_em=timezone.now() - timedelta(minutes=n),
            ato=nomes.ENVIAR_INSCRICAO,
            natureza=nomes.RECUSA,
            # Alternados: iguais e seguidos, virariam uma linha só.
            motivo=("missing_required_documents", "phone_required")[n % 2],
            pessoa=MARIA.subject,
            edital_id=inscricao_de_maria.edital_id,
        )
    primeira = ler().linha
    assert len(primeira.eventos) == linha.RECENTES and primeira.ha_mais
    assert len(ler(todos=True).linha.eventos) > 30
    assert "Ver todos os registros" in abrir()


def test_os_erros_do_codigo_sao_contados(ler, inscricao_de_maria):
    pedido = pedir_codigo(MARIA.email)
    DesafioDeAcesso.objects.filter(pk=pedido.pk).update(tentativas_codigo=5)
    detalhe = next(e.detalhe for e in ler().linha.acessos if e.titulo.startswith("Pediu"))
    assert "Errou o código 5 vezes, e ele foi cancelado." in detalhe


def test_a_pagina_lembra_que_a_ausencia_nao_prova(abrir, inscricao_de_maria):
    assert "a ausência não prova que a pessoa não tentou" in abrir()


def test_motivo_sem_frase_aparece_com_o_codigo():
    assert frases.motivo("regra_nova") == "Recusa por uma regra do sistema (código regra_nova)"


def test_todo_ato_tem_titulo_na_linha():
    assert set(linha._TENTOU) == set(nomes.ATOS)


# --- O que pode fazer agora ----------------------------------------------------------------------


def _itens(ler):
    return {item.ato: item for situacao in ler().situacoes for item in situacao.itens}


def test_o_rascunho_diz_ate_quando_e_o_que_falta(ler, maria):
    enviar_ = _itens(ler)["enviar"]
    assert enviar_.pode and enviar_.prazo
    assert "Ainda falta: " in enviar_.frase


def test_o_rascunho_fora_do_prazo_diz_por_que(ler, pronta, monkeypatch):
    from processo_seletivo.inscricoes.domain.periodo import ENCERRADO, Periodo

    fim = timezone.now() - timedelta(hours=1)
    monkeypatch.setattr(
        possibilidades, "periodo_de_inscricoes", lambda *_a, **_k: Periodo(ENCERRADO, fim=fim)
    )
    item = _itens(ler)["enviar"]
    assert not item.pode
    assert "as inscrições terminaram em" in item.frase


def test_a_enviada_pode_cancelar_e_nao_tem_o_que_recorrer(ler, enviada):
    itens = _itens(ler)
    assert itens["cancelar"].pode
    assert not itens["recorrer"].pode
    assert "enviar" not in itens and "renunciar" not in itens


def test_convocada_diz_o_prazo_e_que_pode_renunciar(
    client, equipe, gestor, api_client, manager_headers, process_payload
):
    """A mesma resposta que o portal dá à pessoa, sem entrar como ela."""
    from tests.fixtures.duas_listas import montar_duas_listas
    from tests.fixtures.renuncia import identidade_de

    montado = montar_duas_listas(gestor, api_client, manager_headers, process_payload)
    vencimento = timezone.now() + timedelta(days=5)
    montado.publicar(
        montado.chamar(None, montado.titular, chave="236-titular", vencimento=vencimento)
    )
    identidade = identidade_de(montado.titular)
    identificar(client, identidade)

    inscricao = Inscricao.objects.select_related("edital").get(pk=montado.titular)
    (situacao,) = possibilidades.ler([inscricao])
    itens = {item.ato: item for item in situacao.itens}
    assert itens["convocacao"].pode
    assert "precisa atender até" in itens["convocacao"].frase
    assert itens["renunciar"].pode
    portal = client.get(reverse("portal:renunciar-a-vaga", args=[montado.titular]))
    assert portal.status_code == 200


def test_quem_renunciou_nao_e_mandado_atender(monkeypatch, enviada):
    """A comissão ainda não registrou, e a pessoa já respondeu (208)."""
    from types import SimpleNamespace

    chamada = SimpleNamespace(vencimento=timezone.now() + timedelta(days=5))
    monkeypatch.setattr(
        possibilidades.convocacoes, "vigentes_por_inscricao", lambda _: {enviada.pk: chamada}
    )
    monkeypatch.setattr(possibilidades.convocacoes, "desfecho_de", lambda _: None)
    monkeypatch.setattr(
        possibilidades.renuncia,
        "validas_por_inscricao",
        lambda _: {enviada.pk: SimpleNamespace(desfechos=SimpleNamespace(all=list))},
    )
    (situacao,) = possibilidades.ler([enviada])
    assert situacao.prazos == []
    assert "já renunciou à vaga pelo portal" in " ".join(i.frase for i in situacao.itens)


def _situacao(numero, *itens):
    """Uma inscrição de mentira: o que se prova é a ordem das frases, e não a regra de cada uma."""
    from types import SimpleNamespace

    edital = SimpleNamespace(number=numero, year=2026)
    return possibilidades.DaInscricao(SimpleNamespace(edital=edital), itens)


def _item(ato, frase, dias=None, *, pode=True):
    prazo = None if dias is None else timezone.now() + timedelta(days=dias)
    return possibilidades.Possibilidade(ato, pode, frase, prazo)


def test_o_aviso_nunca_deixa_a_convocacao_de_fora():
    """Só os dois prazos mais próximos cabiam: dois recursos a escondiam, e sem dizer o Edital."""
    recurso = _item("recorrer", "Pode recorrer até amanhã, de Prova.", 1)
    a_fazer, em_que_pe, recursos = pessoa._frases_por_peso(
        [
            _situacao("10", recurso),
            _situacao("11", recurso, _item("convocacao", "Está convocada até o dia 8.", 8)),
            _situacao("12", _item("enviar", "Pode enviar a inscrição.", 20)),
            _situacao("13", _item("convocacao", "Foi convocada, e já respondeu.", pode=False)),
        ]
    )
    assert [*a_fazer, *em_que_pe, *recursos] == [
        "Edital 11/2026: Está convocada até o dia 8.",
        "Edital 12/2026: Pode enviar a inscrição.",
        "Edital 13/2026: Foi convocada, e já respondeu.",
        "Há prazo de recurso aberto em 2 inscrições. O que vence antes, Edital 10/2026: Pode "
        "recorrer até amanhã, de Prova.",
    ]


def test_com_uma_inscricao_so_o_aviso_nao_repete_o_edital():
    recurso = _item("recorrer", "Pode recorrer até amanhã, de Prova.", 1)
    convocada = _item("convocacao", "Está convocada até o dia 8.", 8)
    unica = [_situacao("11", recurso, convocada)]
    assert pessoa._frases_por_peso(unica) == ([convocada.frase], [], [recurso.frase])


def test_edital_sem_data_de_termino_nao_inventa_prazo(ler, cartao_de, pronta, monkeypatch):
    from processo_seletivo.inscricoes.domain.periodo import ABERTO, Periodo

    monkeypatch.setattr(possibilidades, "periodo_de_inscricoes", lambda *_a, **_k: Periodo(ABERTO))
    (situacao,) = ler().situacoes
    (item,) = (i for i in situacao.itens if i.ato == "enviar")
    assert item.pode and item.prazo is None
    assert item.frase.startswith("Pode enviar a inscrição.")
    assert "enquanto as inscrições estiverem abertas" in resposta.da_inscricao(cartao_de(situacao))


def test_quem_atingiu_o_teto_nao_pode_enviar_outra(ler, pronta, monkeypatch):
    monkeypatch.setattr(possibilidades.submissao, "teto_atingido", lambda *_a, **_k: True)
    item = _itens(ler)["enviar"]
    assert not item.pode
    assert "o máximo de inscrições que este Edital admite" in item.frase


def test_o_requerimento_fechado_diz_a_causa_e_nao_so_prazo(monkeypatch, pronta):
    from types import SimpleNamespace

    from processo_seletivo.requerimentos.domain import nomes as do_requerimento

    apurado = SimpleNamespace(
        estado_de_leitura=do_requerimento.DISPONIVEL,
        fechado_pelo_processo=False,
        inscricao_encerrada=True,
        fechamento=(possibilidades.suspensao.SUSPENSAS, timezone.now()),
        prazo_decorrido=False,
    )
    monkeypatch.setattr(possibilidades.preencher, "apurar", lambda *_: apurado)
    assert "suspensas desde" in possibilidades._requerimento(pronta, {}).frase
    apurado.fechado_pelo_processo = True
    assert "o processo seletivo foi encerrado" in possibilidades._requerimento(pronta, {}).frase


def _leitura(monkeypatch, *itens, recebe_arquivo=True, ditos=()):
    from types import SimpleNamespace

    pedidos = [
        SimpleNamespace(
            nome=nome,
            estado=estado,
            obrigatorio=extra.get("obrigatorio", True),
            condicional=extra.get("condicional", False),
            conferencia=SimpleNamespace(motivo=extra["motivo"]) if "motivo" in extra else None,
        )
        for nome, estado, extra in itens
    ]
    leitura = SimpleNamespace(recebe_arquivo=recebe_arquivo, pedidos=pedidos)
    monkeypatch.setattr(possibilidades.documentos, "leitura_da_chamada", lambda _: leitura)
    return possibilidades._documentos(object(), ditos)


def test_os_documentos_da_convocacao_dizem_o_que_falta_e_o_motivo(monkeypatch):
    """O devolvido traz o motivo que a comissão escreveu; o resto, só a situação."""
    item = _leitura(
        monkeypatch,
        ("Diploma", da_convocacao.ITEM_PENDENTE, {"motivo": "Falta o verso."}),
        ("RG", da_convocacao.ITEM_CONFORME, {"motivo": "Observação interna"}),
        ("Residência", da_convocacao.ITEM_A_APRESENTAR, {}),
    )
    assert not item.pode
    assert "falta enviar: Residência" in item.frase
    assert "devolvido pela comissão: Diploma (motivo: Falta o verso)" in item.frase
    assert "Observação interna" not in item.frase


def test_o_devolvido_que_a_convocacao_ja_disse_nao_se_repete(monkeypatch):
    diploma = ("Diploma", da_convocacao.ITEM_PENDENTE, {"motivo": "Falta o verso."})
    rg = ("RG", da_convocacao.ITEM_CONFORME, {})
    ditos = ("Diploma (Falta o verso)",)
    assert _leitura(monkeypatch, diploma, ditos=ditos) is None
    item = _leitura(monkeypatch, diploma, rg, ditos=ditos)
    assert item.pode and item.frase == "Documentos da convocação — conferido: RG."


def test_o_opcional_e_o_condicional_nao_sao_ditos_como_falta(monkeypatch):
    item = _leitura(
        monkeypatch,
        ("Currículo", da_convocacao.ITEM_A_APRESENTAR, {"obrigatorio": False}),
        ("Quitação militar", da_convocacao.ITEM_A_APRESENTAR, {"condicional": True}),
    )
    assert "falta enviar" not in item.frase
    assert "opcional, e não enviado: Currículo" in item.frase
    assert "só se for o caso dela, e não enviado: Quitação militar" in item.frase


def test_no_presencial_a_ausencia_e_de_registro_e_nao_de_entrega(monkeypatch):
    item = _leitura(monkeypatch, ("RG", da_convocacao.ITEM_A_APRESENTAR, {}), recebe_arquivo=False)
    assert "sem recebimento registrado: RG" in item.frase
    assert "falta" not in item.frase


# --- O CPF coincidente ---------------------------------------------------------------------------


def test_o_pedido_de_identificacao_corre_com_prazo(ler, caso_de_cpf_da_maria):
    """O portal o mostra antes da lista (191); aqui ele entra entre os prazos."""
    (situacao,) = ler().situacoes
    (item,) = (i for i in situacao.itens if i.ato == "identificacao")
    assert item.pode and item.prazo
    assert "documento de identificação" in item.frase
    assert item in situacao.prazos


def test_a_inscricao_sem_efeito_diz_o_que_o_portal_diz(ler, abrir, monkeypatch, enviada):
    rotulo = "Esta inscrição foi substituída por um envio posterior"
    efeito = {
        "efeito": "SUBSTITUIDA_POR_ENVIO_POSTERIOR",
        "sem_efeito": True,
        "rotulo": rotulo,
        "fundamento": "Mais recente no Perfil",
        "decidida_em": timezone.now(),
    }
    monkeypatch.setattr(
        possibilidades.participacao, "efeitos_para_identidade", lambda **_: {enviada.pk: efeito}
    )
    corpo = abrir()
    assert f"<strong>{rotulo}</strong>" in corpo
    texto = re.search(r"<blockquote[^>]*>(.*?)</blockquote>", corpo, re.S).group(1)
    assert rotulo in texto
    assert "comprovante" not in texto
    assert "Encerrada" in corpo and "Inscrição sem efeito" in corpo


def test_a_inscricao_sem_efeito_nao_recorre_mesmo_com_prazo_aberto(ler, monkeypatch, enviada):
    """O prazo do resultado corre, e o comando recusa a inscrição que não está em vigor (182)."""
    aberto = [{"fecha_em": timezone.now() + timedelta(days=2), "rotulo": "Prova"}]
    monkeypatch.setattr(possibilidades, "objetos_recorriveis", lambda _: aberto)
    assert _itens(ler)["recorrer"].pode
    efeito = {
        "efeito": "SUBSTITUIDA_POR_ENVIO_POSTERIOR",
        "sem_efeito": True,
        "rotulo": "Foi substituída",
    }
    monkeypatch.setattr(
        possibilidades.participacao, "efeitos_para_identidade", lambda **_: {enviada.pk: efeito}
    )
    item = _itens(ler)["recorrer"]
    assert not item.pode and "não está mais em vigor" in item.frase


@pytest.mark.parametrize(
    ("status", "frase"),
    [
        ("CANCELADO", "O Edital foi cancelado."),
        ("ENCERRADO", "O Edital foi encerrado."),
    ],
)
def test_o_edital_que_terminou_e_dito_no_cartao_e_na_resposta(cartao_de, enviada, status, frase):
    """A inscrição enviada parecia à espera de um resultado que não vem."""
    registro = Inscricao.objects.select_related("edital__processo").get(pk=enviada.pk)
    registro.edital.status = status
    (situacao,) = possibilidades.ler([registro])
    cartao = cartao_de(situacao)
    assert cartao.natureza is natureza.ENCERRADA
    assert frase in cartao.bloco
    assert frase in resposta.da_inscricao(cartao)


# --- Resposta sugerida e reenvio -----------------------------------------------------------------


def test_a_resposta_leva_so_fatos_e_nenhum_dado_a_mais(abrir, enviada):
    corpo = abrir()
    texto = re.search(r"<blockquote[^>]*>(.*?)</blockquote>", corpo, re.S).group(1)
    assert "Olá, Maria." in texto
    assert enviada.protocolo in texto
    for proibido in ("***", TELEFONE, CPF_MARIA, MARIA.email):
        assert proibido not in texto
    assert "Responda ao e-mail cadastrado" in corpo


def _com_confirmacao_que_falhou(settings, enviada, monkeypatch):
    from processo_seletivo.inscricoes.application import confirmacao
    from processo_seletivo.inscricoes.application.rascunho import ator_do_candidato

    monkeypatch.setattr(confirmacao.mensagem, "enviar_comprovante", lambda **_: False)
    tentativa = confirmacao.confirmar(
        inscricao=enviada,
        ator=ator_do_candidato(MARIA, enviada.edital),
        montar_dados=dict,
    )
    monkeypatch.undo()
    assert not tentativa.enviada
    monkeypatch.setattr(confirmacao, "INTERVALO_ENTRE_TENTATIVAS", timedelta(0))


def test_o_gestor_reenvia_ao_email_da_inscricao_e_fica_na_trilha(
    equipe, enviada, settings, monkeypatch, mailoutbox
):
    from processo_seletivo.auditoria.models import RegistroAuditoria
    from processo_seletivo.inscricoes.application.confirmacao import OPERACAO

    _com_confirmacao_que_falhou(settings, enviada, monkeypatch)
    gestor = equipe("gestor", subject="gustavo")
    pagina = reverse("interface:apoio-pessoa", args=[_conta().pk])
    rota = reverse("interface:apoio-reenviar-confirmacao", args=[_conta().pk, enviada.pk])
    assert rota in gestor.get(pagina).content.decode()
    assert rota not in equipe("apoio").get(pagina).content.decode()

    corpo = gestor.post(rota, follow=True).content.decode()
    assert "A confirmação saiu do GPS" in corpo
    (mensagem,) = mailoutbox
    assert mensagem.to == [enviada.email]
    ultimo = RegistroAuditoria.objects.filter(operation=OPERACAO).latest("occurred_at")
    assert ultimo.actor_subject == "gustavo"

    # Aceita uma vez, não sai de novo, e a página deixa de oferecer.
    gestor.post(rota)
    assert len(mailoutbox) == 1
    assert rota not in gestor.get(pagina).content.decode()


def test_a_confirmacao_que_caiu_no_meio_nao_e_dita_como_nao_enviada(
    abrir, enviada, settings, monkeypatch
):
    _com_confirmacao_que_falhou(settings, enviada, monkeypatch)
    _enviar_mensagem(
        dos_avisos.INDETERMINADA,
        tipo=nomes.CONFIRMACAO_DA_INSCRICAO,
        inscricao_id=enviada.pk,
        pessoa=MARIA.subject,
    )
    corpo = abrir("gestor")
    assert "Não se sabe se saiu: a conexão caiu no meio" in corpo
    assert "<dd>Não saiu." not in corpo
    assert "O e-mail de confirmação não saiu" not in corpo


def test_o_reenvio_que_falha_por_dentro_nao_diz_que_ja_saiu(equipe, enviada, settings, monkeypatch):
    from processo_seletivo.portal import views as do_portal

    _com_confirmacao_que_falhou(settings, enviada, monkeypatch)

    def quebrado(*_):
        raise RuntimeError("não montou")

    monkeypatch.setattr(do_portal, "dados_da_confirmacao", quebrado)
    rota = reverse("interface:apoio-reenviar-confirmacao", args=[_conta().pk, enviada.pk])
    corpo = equipe("gestor").post(rota, follow=True).content.decode()
    assert "O reenvio não se completou" in corpo
    assert "já tinha saído" not in corpo


def test_sem_tentativa_anterior_o_reenvio_nao_manda_nada(equipe, enviada, mailoutbox):
    rota = reverse("interface:apoio-reenviar-confirmacao", args=[_conta().pk, enviada.pk])
    corpo = equipe("gestor").post(rota, follow=True).content.decode()
    assert "não tem tentativa registrada de confirmação" in corpo
    assert mailoutbox == []


# --- O custo (SC-7202) ---------------------------------------------------------------------------


def test_o_volume_de_registros_nao_multiplica_as_consultas(
    equipe, enviada, django_assert_max_num_queries
):
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    ator = equipe("gestor").ator
    with CaptureQueriesContext(
        connection,
    ) as vazia:
        pessoa.ler(ator, _conta())
    for n in range(60):
        _enviar_mensagem(dos_avisos.ACEITA, ha=timedelta(minutes=n), inscricao_id=enviada.pk)
    for n in range(300):
        TentativaNaoConcluida.objects.create(
            ocorrida_em=timezone.now() - timedelta(minutes=n),
            ato=nomes.ANEXAR_DOCUMENTO,
            natureza=nomes.RECUSA,
            motivo="file_not_pdf",
            pessoa=MARIA.subject,
            edital_id=enviada.edital_id,
            detalhe={"tamanho": 1024},
        )
    with django_assert_max_num_queries(int(len(vazia) * 1.5)):
        pessoa.ler(ator, _conta(), todos=True)
