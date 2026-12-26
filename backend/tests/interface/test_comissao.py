"""T028, T028a e T060 — a tela da Comissão: conferência antes de gravar, e rótulos distinguíveis."""

import html
import re

import pytest
from django.urls import reverse

from processo_seletivo.comissoes.models import MembroComissao
from tests.interface.conftest import identificar
from tests.interface.folha import folha_da_pagina
from tests.seguranca.apoio import pessoa

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def url(processo):
    return reverse("interface:comissao", args=[processo.id])


def test_a_tela_lista_a_composicao(client, seletor_ligado, processo_a, comissao_de_a):
    identificar(client, "carlos", ["gestor"])

    corpo = client.get(url(processo_a)).content.decode()

    assert "maria" in corpo and "joao" in corpo
    assert "Presidente" in corpo


def test_a_tela_diz_o_que_a_conferencia_confere(client, seletor_ligado, processo_a):
    """225, FR-12764: há registro de quem já entrou, e o texto que o negava saiu."""
    identificar(client, "carlos", ["gestor"])

    corpo = client.get(url(processo_a)).content.decode()

    assert "não é verificado" not in corpo and "diretório" not in corpo
    assert "já entrou no GPS com a conta institucional" in corpo


@pytest.mark.parametrize("digitado", ["Ana.Costa@ifes.edu.br", "prov-ana"])
def test_quem_ja_entrou_e_dito_pelo_nome_e_incluido_pelo_identificador_que_da_acesso(
    client, seletor_ligado, processo_a, digitado
):
    """Gravado o e-mail, a pessoa constaria da comissão e nunca chegaria à Etapa dela."""
    ana = pessoa("prov-ana", nome="Ana Costa", email="ana.costa@ifes.edu.br")
    identificar(client, "carlos", ["gestor"])

    corpo = client.post(
        url(processo_a),
        {"acao": "incluir", "identity_subject": digitado, "funcao": "MEMBRO"},
    ).content.decode()

    assert "Sim: Ana Costa" in corpo and digitado in corpo
    assert f'name="identity_subject" value="{ana.username}"' in corpo
    assert "peça que entre uma vez" not in corpo


def test_quem_nao_e_conhecido_continua_podendo_ser_incluido(client, seletor_ligado, processo_a):
    identificar(client, "carlos", ["gestor"])

    corpo = client.post(
        url(processo_a),
        {"acao": "incluir", "identity_subject": "joao.silva", "funcao": "MEMBRO"},
    ).content.decode()

    assert "peça que entre uma vez" in corpo
    assert 'name="identity_subject" value="joao.silva"' in corpo and "Confirmar inclusão" in corpo


def test_o_texto_que_serve_a_duas_pessoas_nao_e_de_nenhuma(client, seletor_ligado, processo_a):
    """E-mail repetido não escolhe por quem inclui."""
    pessoa("prov-1", nome="Ana Um", email="setor@ifes.edu.br")
    pessoa("prov-2", nome="Ana Dois", email="setor@ifes.edu.br")
    identificar(client, "carlos", ["gestor"])

    corpo = client.post(
        url(processo_a),
        {"acao": "incluir", "identity_subject": "setor@ifes.edu.br", "funcao": "MEMBRO"},
    ).content.decode()

    assert "Ana Um" not in corpo and "Ana Dois" not in corpo
    assert 'value="setor@ifes.edu.br"' in corpo


def test_a_lista_confere_cada_um_e_grava_o_que_conferiu(client, seletor_ligado, processo_a):
    ana = pessoa("prov-ana", nome="Ana Costa", email="ana.costa@ifes.edu.br")
    identificar(client, "carlos", ["gestor"])

    corpo = client.post(
        url(processo_a),
        {
            "acao": "incluir_lote",
            "lista": "ana.costa@ifes.edu.br, Ana C.\njoao.silva",
            "funcao": "MEMBRO",
        },
    ).content.decode()

    assert "Ana Costa" in corpo and "1 identificador não é de quem já entrou" in " ".join(
        corpo.split()
    )
    lista = re.search(r'name="lista" value="([^"]*)"', corpo).group(1)
    client.post(
        url(processo_a),
        {
            "acao": "incluir_lote",
            "confirmado": "1",
            "lista": html.unescape(lista),
            "funcao": "MEMBRO",
            "chave_idempotencia": _chave(corpo),
        },
    )
    assert set(
        MembroComissao.objects.filter(processo=processo_a).values_list(
            "identity_subject", "display_label"
        )
    ) == {(ana.username, "Ana C."), ("joao.silva", "")}


@pytest.mark.parametrize("em_lote", [False, True], ids=["uma", "lote"])
def test_quem_entrou_pelo_email_se_acha_pelo_nome_na_comissao_e_nas_alocacoes(
    client, seletor_ligado, processo_a, etapa_a1, em_lote
):
    """Sem nome para exibição, gravava-se só o identificador interno: o cartão dizia "Ana Costa", e
    as duas buscas não a encontravam."""
    pessoa("prov-ana", nome="Ana Costa", email="ana.costa@ifes.edu.br")
    identificar(client, "carlos", ["gestor"])
    if em_lote:
        dados = {"acao": "incluir_lote", "lista": "ana.costa@ifes.edu.br"}
    else:
        dados = {"acao": "incluir", "identity_subject": "ana.costa@ifes.edu.br"}
    corpo = client.post(url(processo_a), {**dados, "funcao": "MEMBRO"}).content.decode()
    campos = {
        nome: html.unescape(valor)
        for nome, valor in re.findall(r'type="hidden" name="([^"]+)" value="([^"]*)"', corpo)
    }
    assert client.post(url(processo_a), campos).status_code == 302

    membro = MembroComissao.objects.get(processo=processo_a)
    assert membro.display_label == "Ana Costa"
    comissao = client.get(url(processo_a), {"q": "ana costa"}).content.decode()
    assert "Nenhum membro corresponde" not in comissao and "Gerir Ana Costa" in comissao
    alocacoes = client.get(
        reverse("interface:alocacoes", args=[processo_a.id]), {"q": "ana costa"}
    ).content.decode()
    linha = alocacoes.split('<th scope="row">', 1)[1].split("</th>", 1)[0]
    assert linha.count("Ana Costa") == 1, "o nome uma vez, e não repetido na etiqueta"


def test_a_mesma_pessoa_em_duas_linhas_da_lista_conta_uma(client, seletor_ligado, processo_a):
    """O e-mail e o identificador do provedor são da mesma conta, e a inclusão grava uma pessoa."""
    pessoa("prov-ana", nome="Ana Costa", email="ana.costa@ifes.edu.br")
    identificar(client, "carlos", ["gestor"])

    corpo = client.post(
        url(processo_a),
        {
            "acao": "incluir_lote",
            "lista": "ana.costa@ifes.edu.br\nprov-ana\njoao.silva",
            "funcao": "MEMBRO",
        },
    ).content.decode()

    assert "O que será gravado — 2 pessoas" in corpo and "Confirmar inclusão de 2<" in corpo
    assert corpo.count("será incluída") == 2
    assert "a mesma pessoa de ana.costa@ifes.edu.br" in corpo


def test_o_primeiro_envio_nao_grava_e_devolve_a_conferencia(client, seletor_ligado, processo_a):
    """FR-022: o erro de digitação precisa aparecer antes da gravação, e não depois."""
    identificar(client, "carlos", ["gestor"])

    resposta = client.post(
        url(processo_a),
        {"acao": "incluir", "identity_subject": "joao.silva", "funcao": "MEMBRO"},
    )

    assert resposta.status_code == 200
    corpo = resposta.content.decode()
    assert "joao.silva" in corpo and "Confirmar inclusão" in corpo
    assert MembroComissao.objects.count() == 0


def test_so_o_segundo_envio_cria_o_membro(client, seletor_ligado, processo_a):
    identificar(client, "carlos", ["gestor"])
    primeiro = client.post(
        url(processo_a),
        {"acao": "incluir", "identity_subject": "joao.silva", "funcao": "MEMBRO"},
    )
    chave = _chave(primeiro.content.decode())

    resposta = client.post(
        url(processo_a),
        {
            "acao": "incluir",
            "confirmado": "1",
            "identity_subject": "joao.silva",
            "funcao": "MEMBRO",
            "chave_idempotencia": chave,
        },
    )

    assert resposta.status_code == 302
    assert MembroComissao.objects.filter(identity_subject="joao.silva", ativo=True).count() == 1


def test_a_remocao_da_comissao_e_a_da_etapa_nao_se_confundem(
    client, seletor_ligado, gestor, processo_a, edital_a, comissao_de_a, etapa_a1
):
    """SC-UX-002 com a matriz: sair da comissão é um botão; sair de uma Etapa é desmarcar."""
    from tests.fixtures.comissao import alocar_em

    alocar_em(gestor, processo_a, comissao_de_a["joao"], edital_a, etapa_a1)
    identificar(client, "carlos", ["gestor"])

    da_comissao = client.get(url(processo_a)).content.decode()
    distribuicao = client.get(reverse("interface:alocacoes", args=[processo_a.id])).content.decode()

    assert 'aria-label="Remover joao da comissão"' in da_comissao
    assert "Remover da comissão" not in distribuicao
    assert 'aria-label="joao em Análise documental' in distribuicao


def test_a_tela_mostra_as_etapas_de_cada_membro(
    client, seletor_ligado, gestor, processo_a, edital_a, comissao_de_a, etapa_a1
):
    """FR-040: dá para ver a distribuição a partir da pessoa, e não só a partir da Etapa."""
    from tests.fixtures.comissao import alocar_em

    alocar_em(gestor, processo_a, comissao_de_a["joao"], edital_a, etapa_a1)
    identificar(client, "carlos", ["gestor"])

    corpo = client.get(url(processo_a)).content.decode()

    assert "Análise documental" in corpo
    assert "Atua em:" in corpo


def _chave(corpo):
    import re

    achado = re.search(r'name="chave_idempotencia" value="([^"]+)"', corpo)
    assert achado, corpo[:400]
    return achado.group(1)


def test_alteracao_bem_sucedida_produz_aviso_perceptivel(client, seletor_ligado, processo_a):
    """UX-006: sem o sinal, a única evidência de que deu certo é a lista ter mudado."""
    identificar(client, "carlos", ["gestor"])
    primeiro = client.post(
        url(processo_a),
        {"acao": "incluir", "identity_subject": "joao.silva", "funcao": "MEMBRO"},
    )
    chave = _chave(primeiro.content.decode())

    resposta = client.post(
        url(processo_a),
        {
            "acao": "incluir",
            "confirmado": "1",
            "identity_subject": "joao.silva",
            "funcao": "MEMBRO",
            "chave_idempotencia": chave,
        },
        follow=True,
    )

    corpo = resposta.content.decode()
    assert "Membro incluído na comissão" in corpo
    assert 'role="status"' in corpo


def test_distribuicao_salva_produz_aviso_perceptivel(
    client, seletor_ligado, processo_a, edital_a, comissao_de_a, etapa_a1
):
    identificar(client, "carlos", ["gestor"])

    resposta = client.post(
        reverse("interface:alocacoes", args=[processo_a.id]),
        {
            "acao": "distribuir",
            "escopo_membro": [str(m.id) for m in comissao_de_a.values()],
            "escopo_etapa": [f"{edital_a.id}:{etapa_a1}"],
            "celula": [f"{edital_a.id}:{etapa_a1}:{comissao_de_a['joao'].id}"],
            "chave_idempotencia": "interface-distribuir-sucesso-0001",
        },
        follow=True,
    )

    assert "Alocação salva" in resposta.content.decode()


def test_formulario_sem_o_campo_funcao_nao_rebaixa_ninguem(
    client, seletor_ligado, processo_a, comissao_de_a
):
    """ "Não informado" e "informado como MEMBRO" são coisas diferentes.

    Um formulário truncado — cliente próprio, campo renomeado num refactor — não pode rebaixar
    a presidente por omissão.
    """
    identificar(client, "carlos", ["gestor"])

    client.post(
        url(processo_a),
        {"acao": "alterar_funcao", "membro_id": str(comissao_de_a["maria"].id)},
    )

    comissao_de_a["maria"].refresh_from_db()
    assert comissao_de_a["maria"].funcao == "PRESIDENTE"


def test_a_funcao_na_comissao_tem_cor_e_nao_so_forma(
    client, seletor_ligado, gestor, processo_a, comissao_de_a
):
    """Quatro telas escreviam `s-PRESIDENTE` e `s-MEMBRO`, e nenhuma das duas existia na folha.

    A pastilha ficava com a forma e sem a cor: "Presidente" saía como texto em negrito ao lado do
    nome, indistinguível de "Membro" — e essa é a única distinção que a tela precisa fazer, porque
    presidir é o que autoriza.
    """
    identificar(client, "carlos", ["gestor"])

    css = folha_da_pagina(client, url(processo_a))

    assert ".s-PRESIDENTE{" in css
    assert ".s-MEMBRO{" in css
    assert css.split(".s-PRESIDENTE{")[1].split("}")[0] != css.split(".s-MEMBRO{")[1].split("}")[0]


def test_o_identificador_nao_repete_o_nome_ao_lado(
    client, seletor_ligado, gestor, processo_a, comissao_de_a
):
    """Sem diretório institucional o identificador **é** o que dá acesso, e por isso ele aparece.

    Mas quando repete o nome ("ana ana"), a etiqueta gasta a atenção sem informar. Ela volta
    assim que houver nome de exibição distinto, que é quando ela desempata.
    """
    identificar(client, "carlos", ["gestor"])

    corpo = client.get(url(processo_a)).content.decode()

    cartao = corpo.split('<ul class="comissao"')[1].split("</ul>")[0]
    assert 'class="codigo"' not in cartao, "nome e identificador iguais: a etiqueta não acrescenta"


def test_a_marca_de_filtrar_nao_e_esticada_como_campo_de_texto(
    client, seletor_ligado, gestor, processo_a, comissao_de_a
):
    """A regra genérica dos campos mora **depois** nesta folha, e empate cai na ordem.

    A caixa de marcar esticava à largura do rótulo e empurrava "Só quem está sem Etapa" para uma
    coluna de uma palavra por linha, com a marca solta ao lado. Dois nomes de classe no seletor
    resolvem sem depender da ordem — que muda a cada regra inserida acima.
    """
    identificar(client, "carlos", ["gestor"])

    css = folha_da_pagina(client, url(processo_a))

    assert "width:auto" in css.split(".campo.escolha input{")[1].split("}")[0]


def test_a_acao_do_cartao_fica_no_rodape_dele(
    client, seletor_ligado, gestor, processo_a, comissao_de_a
):
    """Uma pessoa atua em duas Etapas, outra em nenhuma: sem isso a fileira termina em degraus."""
    identificar(client, "carlos", ["gestor"])

    css = folha_da_pagina(client, url(processo_a))

    assert "margin-top:auto" in css.split("ul.comissao .gerir-membro{")[1].split("}")[0]
    assert "flex-direction:column" in css.split("ul.comissao>li{")[1].split("}")[0]
