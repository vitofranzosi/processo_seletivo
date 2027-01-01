"""O papel que vale só num Processo não alcança outro (259).

**Varredura, e não lista.** Os comandos dos papéis concedíveis num Processo se acham no código: o
que esquecer de dizer o objeto reprova aqui, e o papel novo em `PAPEIS_NO_PROCESSO` traz os dele.
"""

import ast
import importlib
import inspect
import re
import uuid
from pathlib import Path

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.comunicados.models import RascunhoDeComunicado
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.models_retificacao import Retificacao
from processo_seletivo.seguranca.acessos import PAPEIS_NO_PROCESSO
from processo_seletivo.seguranca.application import acessos
from processo_seletivo.seguranca.application.objeto import PROCESSO_DE
from processo_seletivo.shared.api.problems import DomainError
from tests.authorization.test_leitura_do_nao_publicado import (  # noqa: F401
    _com,
    _endereco,
    cenario,
    seletor_ligado,
)
from tests.seguranca.apoio import (
    ator_do_cliente,
    entrar,
    no_processo,
    pessoa,
    vincular,
)
from tests.seguranca.conftest import provedor  # noqa: F401

pytestmark = pytest.mark.django_db

RAIZ = Path(__file__).resolve().parents[2] / "processo_seletivo"
PERMISSOES = acessos.permissoes_dos_papeis(PAPEIS_NO_PROCESSO)
#: Quem lê `Vinculo` sem passar pelas portas que separam os dois alcances.
LEEM_O_VINCULO_DIRETO = {
    "seguranca/application/acessos.py",
    # Só o papel de administração, que é sempre da unidade.
    "interface/acessos.py",
}

#: A permissão destes se decide na hora, e nunca é de papel que se conceda num Processo.
DE_OUTROS_PAPEIS = {
    # Encerrar e cancelar são do Gestor.
    ("processos", "_finalize_processo"),
    ("processos", "_finalize_edital"),
    # A recuperação de acesso é da conta do candidato, e não de Processo nenhum.
    ("identidade", "encerrar"),
    ("identidade", "requerimento_ao_alcance"),
}


def _comandos():
    """`(função, permissões, diz o objeto)` de cada comando que chama `require_permission`."""
    achados = []
    for arquivo in sorted(RAIZ.glob("*/application/**/*.py")):
        texto = arquivo.read_text()
        if "require_permission(" not in texto or arquivo.parent.parent.name == "seguranca":
            continue
        modulo = importlib.import_module(
            ".".join(arquivo.relative_to(RAIZ.parent).with_suffix("").parts)
        )
        for no in ast.parse(texto).body:
            if not isinstance(no, ast.FunctionDef):
                continue
            if (arquivo.relative_to(RAIZ).parts[0], no.name) in DE_OUTROS_PAPEIS:
                continue
            for chamada in ast.walk(no):
                if not (
                    isinstance(chamada, ast.Call)
                    and getattr(chamada.func, "id", "") == "require_permission"
                ):
                    continue
                pedida = ast.unparse(chamada.args[1])
                try:
                    permissoes = {eval(pedida, vars(modulo))}  # noqa: S307 — código deste repositório
                except NameError:
                    permissoes = PERMISSOES  # decidida na hora: vale como qualquer uma
                diz = {palavra.arg for palavra in chamada.keywords} & set(PROCESSO_DE)
                achados.append((getattr(modulo, no.name), permissoes, diz))
    return achados


DO_PAPEL = [(funcao, diz) for funcao, permissoes, diz in _comandos() if permissoes & PERMISSOES]


def test_todo_comando_do_papel_diz_o_objeto():
    assert len(DO_PAPEL) >= 23
    assert [f"{f.__module__}.{f.__name__}" for f, diz in DO_PAPEL if not diz] == []


def test_so_as_portas_leem_o_vinculo():
    """`vigentes()` é da unidade; quem lesse a tabela tomaria o papel de um Processo por geral."""
    diretos = {
        str(arquivo.relative_to(RAIZ))
        for arquivo in RAIZ.rglob("*.py")
        if "migrations" not in arquivo.parts and "Vinculo.objects" in arquivo.read_text()
    } - {"captacao/convites.py"}
    diretos = {a for a in diretos if "import Vinculo" in (RAIZ / a).read_text()} | (
        diretos & LEEM_O_VINCULO_DIRETO
    )
    assert diretos == LEEM_O_VINCULO_DIRETO


@pytest.fixture
def ana(client, provedor, cenario):  # noqa: F811
    """Todos os papéis que se concedem num Processo, só no do Alfa."""
    dela = pessoa("ana", nome="Ana Lima")
    no_processo(dela, cenario.alfa.processo, *PAPEIS_NO_PROCESSO)
    entrar(client, "ana", nome="Ana Lima")
    return dela


def _foto():
    return [list(m.objects.order_by("id").values()) for m in (Edital, Retificacao)]


def test_nenhum_comando_alcanca_outro_processo(client, cenario, ana):  # noqa: F811
    """Nem com a tela do Processo dela aberta: o comando confere o objeto, e não a tela."""
    ator = ator_do_cliente(client)
    alvos = {"edital_id": cenario.beta.pk, "retificacao_id": cenario.retificacao.pk}
    antes = _foto()
    for diante in (ator, ator.no(cenario.alfa.processo_id)):
        for funcao, _ in DO_PAPEL:
            parametros = inspect.signature(funcao).parameters
            quem = next(p for p in parametros if p in ("actor", "ator"))
            argumentos = {
                nome: alvos.get(nome, uuid.uuid4())
                for nome, parametro in parametros.items()
                if parametro.default is parametro.empty and nome != quem
            }
            if "action" in argumentos:
                argumentos["action"] = "submeter"
            with pytest.raises(DomainError) as recusa:
                funcao(**{quem: diante}, **argumentos)
            assert recusa.value.status == 403, funcao.__qualname__
    assert _foto() == antes


def test_as_rotas_de_outro_processo_nao_existem(client, cenario, ana):  # noqa: F811
    fora = []
    for parametro, alvo in (
        ("edital_id", cenario.beta),
        ("edital_id", cenario.publicado),
        ("retificacao_id", cenario.retificacao),
        ("processo_id", cenario.beta.processo),
    ):
        extras = {"processo_id": alvo.processo_id} if parametro == "edital_id" else {}
        for nome in _com(parametro):
            endereco = _endereco(nome, **{parametro: alvo.id}, **extras)
            respostas = client.get(endereco).status_code, client.post(endereco).status_code
            if respostas != (404, 404):
                fora.append((parametro, nome, respostas))
    assert fora == []


def test_o_que_ela_abre_nao_conta_dos_outros(client, cenario, ana):  # noqa: F811
    vazou, abertas = [], 0
    enderecos = [
        _endereco(nome, **{parametro: alvo.id, "processo_id": cenario.alfa.processo_id})
        for parametro, alvo in (("edital_id", cenario.alfa), ("processo_id", cenario.alfa.processo))
        for nome in _com(parametro)
    ]
    enderecos += [
        f"{reverse(f'interface:{rota}')}{consulta}"
        for rota in ("lista", "minhas-etapas", "agenda", "modelos-de-edital")
        for consulta in ("", "?busca=Sigiloso", f"?edital={cenario.publicado.id}")
    ]
    for endereco in enderecos:
        resposta = client.get(endereco)
        abertas += resposta.status_code == 200
        corpo = b"" if resposta.streaming else resposta.content
        if b"Sigiloso Beta" in corpo or b"Motivo sigiloso" in corpo:
            vazou.append(endereco)
    assert vazou == [] and abertas >= 10


def test_a_pagina_do_processo_dela_oferece_o_trabalho(client, cenario, ana):  # noqa: F811
    detalhe = client.get(reverse("interface:detalhe", args=[cenario.alfa.id])).content.decode()
    minhas = client.get(reverse("interface:minhas-etapas")).content.decode()
    lista = client.get(reverse("interface:lista")).content.decode()

    assert "Elaborar o Edital" in detalhe
    assert "Continuar a elaboração" in minhas and "7701/2026" in minhas and "7702" not in minhas
    assert "Sigiloso Alfa" in lista and "Edital Aberto" not in lista
    assert "Elaborador em 1 Processo" in lista


def _o_que_oferece(resposta):
    """Os caminhos e os envios de uma página, sem o que é da pessoa ou da navegação da unidade."""
    if resposta.status_code != 200 or resposta.streaming:
        return set()
    corpo = resposta.content.decode(errors="replace").split("<main")[-1]
    # Os identificadores que a página sorteia a cada abertura não são diferença. Saem abaixo de
    # 10**15, sem completar com zeros: exigir doze dígitos reprovava o caso quando vinha um de onze.
    corpo = re.sub(r"\d{7,}", "N", corpo)
    return set(re.findall(r'(?:href|action|name|formaction)="([^"]+)"', corpo))


@pytest.mark.parametrize("papel", PAPEIS_NO_PROCESSO)
def test_no_processo_o_papel_oferece_o_mesmo_que_na_unidade(
    provedor,  # noqa: F811
    cenario,  # noqa: F811
    papel,
):
    """Rota a rota, nos dois Processos: os mesmos códigos e as mesmas ações nas páginas."""
    na_unidade, so_ali = Client(), Client()
    vincular(pessoa("uni", nome="Uni"), "cefor", papel)
    entrar(na_unidade, "uni", nome="Uni")
    dela = pessoa("pro", nome="Pro")
    no_processo(dela, cenario.alfa.processo, papel)
    no_processo(dela, cenario.publicado.processo, papel)
    entrar(so_ali, "pro", nome="Pro")
    diferem, iguais = [], 0
    agora = timezone.now()
    RascunhoDeComunicado.objects.create(
        edital=cenario.publicado,
        titulo="Aviso em rascunho",
        criado_por="x",
        criado_em=agora,
        alterado_por="x",
        alterado_em=agora,
    )
    # As listas também: nelas o papel não vem da rota, e cada linha é de um Processo.
    enderecos = [
        reverse(f"interface:{nome}")
        for nome in ("lista", "minhas-etapas", "agenda", "modelos-de-edital")
    ]
    for parametro, alvo in (
        ("edital_id", cenario.alfa),
        ("edital_id", cenario.publicado),
        ("retificacao_id", cenario.retificacao),
        ("processo_id", cenario.alfa.processo),
    ):
        extras = {"processo_id": alvo.processo_id} if parametro == "edital_id" else {}
        enderecos += [_endereco(nome, **{parametro: alvo.id}, **extras) for nome in _com(parametro)]
    for endereco in enderecos:
        uma, outra = na_unidade.get(endereco), so_ali.get(endereco)
        falta = _o_que_oferece(uma) ^ _o_que_oferece(outra)
        if uma.status_code != outra.status_code or falta:
            diferem.append((endereco, uma.status_code, outra.status_code, sorted(falta)[:4]))
        else:
            iguais += uma.status_code == 200
    assert diferem == [] and iguais >= 10


def test_a_equipe_mostra_os_papeis_ao_lado_da_comissao(client, cenario, provedor):  # noqa: F811
    """De onde cada um vem, sem que organizar a comissão dê o poder de concedê-los."""
    rui, uma, quem = (
        pessoa(i, nome=n) for i, n in (("r", "Rui Melo"), ("u", "Uma Sá"), ("g", "G"))
    )
    no_processo(rui, cenario.alfa.processo, "elaborador")
    vincular(uma, "cefor", "elaborador")
    vincular(quem, "cefor", "gestor")
    vincular(pessoa("a", nome="Dora Acessos"), "cefor", "administrador-de-acessos")
    entrar(client, "g", nome="G")
    corpo = client.get(
        reverse("interface:comissao", args=[cenario.alfa.processo_id])
    ).content.decode()
    linha = re.search(r'<th scope="row">Elaborador</th>.*?</tr>', corpo, re.S).group()
    quem_pode, quando = re.findall(r"<td>(.*?)</td>", linha)
    assert quem_pode == (
        "Rui Melo <small>só neste Processo</small><br>Uma Sá <small>pela unidade</small>"
    )
    assert quando == "Agora"
    assert "Dora Acessos" in corpo and "Conceder ou alterar" not in corpo
    # Noutro Processo, o Rui não aparece.
    outro = client.get(reverse("interface:comissao", args=[cenario.beta.processo_id]))
    assert "Rui Melo" not in outro.content.decode()


def test_o_apoio_e_quem_faz_o_que_dizem_onde_o_papel_vale(client, cenario, provedor):  # noqa: F811
    from processo_seletivo.apoio.application import equipe
    from processo_seletivo.apoio.application.procura import pessoas_da_equipe
    from processo_seletivo.interface import responsaveis

    rui = pessoa("r", nome="Rui Melo")
    no_processo(rui, cenario.alfa.processo, "elaborador")
    vincular(pessoa("g", nome="G"), "cefor", "gestor")
    entrar(client, "g", nome="G")
    ator = ator_do_cliente(client)

    dele = equipe.ler(ator, rui.username)
    assert [(b.nome, b.onde) for b in dele.bases] == [("Papel: Elaborador", "Processo PS-7701")]
    assert "7701/2026" in str([g["onde"] for g in dele.requerem])
    assert pessoas_da_equipe(ator, "Rui") == [(rui.username, "Rui Melo")]
    memoria = {}
    quem = [
        {p.nome for lista in responsaveis.ler(e, memoria=memoria).por_papel.values() for p in lista}
        for e in (cenario.alfa, cenario.beta)
    ]
    assert quem == [{"Rui Melo"}, set()]
