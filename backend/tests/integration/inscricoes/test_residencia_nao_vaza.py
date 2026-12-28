"""Onde a pessoa mora não sai para onde não foi pedido, nem decide nada (205, FR-10934, FR-10935).

Duas provas, como a da data de nascimento (`test_data_nao_vaza.py`). **A jornada**: um município que
nenhum outro dado do cenário produz, respondido, enviado e procurado nas telas, na trilha e no
registro técnico. **E a lista de quem lê a coluna**: o módulo que ordena, avalia, sorteia, convoca
ou publica não está nela, e o que entrar reprova aqui — é o que alcança as publicações, que montar
nesta suíte custaria o cenário de três features para provar uma ausência.
"""

import re
from pathlib import Path

import pytest
from django.test import Client
from django.urls import reverse

import processo_seletivo
from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.inscricoes.models import Inscricao
from tests.fixtures.candidato import MARIA, identificar
from tests.fixtures.requerimento import submeter
from tests.fixtures.residencia import abrir, com_documentos, publicar_perguntando, responder
from tests.integration.inscricoes.test_data_nao_vaza import registro_tecnico  # noqa: F401
from tests.interface.conftest import identificar as identificar_na_gestao

RAIZ = Path(processo_seletivo.__file__).parent

#: Quem lê a resposta, e para quê. Entrar aqui é decisão, e não detalhe: a finalidade publicada é
#: conhecer a procura, e a resposta não decide nada no certame.
LEITORES = {
    "inscricoes/models.py": "a coluna",
    "inscricoes/migrations/0012_residencia.py": "a coluna",
    "inscricoes/domain/residencia.py": "a resposta em palavras",
    "inscricoes/application/rascunho.py": "a gravação e o ponto de partida da inscrição nova",
    "inscricoes/application/submissao.py": "a exigência no envio",
    "inscricoes/application/consulta.py": "o detalhe de quem já consulta inscrições",
    "requerimentos/application/residencia.py": "o ponto de partida do requerimento",
    "interface/distribuicao_geografica.py": "a contagem do relatório",
    "captacao/leitura.py": "a contagem da central de captação, com o mínimo de 5 (232)",
    "portal/views.py": "a tela da própria pessoa",
}
_LEITURA = re.compile(
    r"\bresidencia_(?:especie|municipio|uf|codigo_ibge)\b"
    r"|inscricoes\.domain import (?:\([^)]*\b)?residencia\b"
    r"|inscricoes\.domain\.residencia\b"
)


def test_so_quem_esta_na_lista_le_a_resposta():
    leitores = {
        str(arquivo.relative_to(RAIZ))
        for arquivo in RAIZ.rglob("*.py")
        if _LEITURA.search(arquivo.read_text(encoding="utf-8"))
    }

    assert leitores == set(LEITORES)


@pytest.fixture
def jornada(
    settings,
    raiz_de_arquivos,
    api_client,
    manager_headers,
    process_payload,
    registro_tecnico,  # noqa: F811
):
    edital = publicar_perguntando(api_client, manager_headers, process_payload)
    inscricao = responder(com_documentos(abrir(edital)), {"estado": "ES", "municipio": "Pancas"})
    enviada = submeter(inscricao)
    assert enviada.residencia_municipio == "Pancas"
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    candidata, gestao = Client(), Client()
    identificar(candidata, MARIA)
    identificar_na_gestao(gestao, "bruno.gestor", ["gestor"])
    return edital, enviada, candidata, gestao, registro_tecnico


def _corpo(client, rota, identificador=None):
    resposta = client.get(reverse(rota, args=[identificador] if identificador else []))
    assert resposta.status_code == 200, rota
    return resposta.content.decode()


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_a_resposta_fica_com_a_pessoa_e_com_quem_consulta_a_inscricao(jornada):
    edital, inscricao, candidata, gestao, tecnico = jornada

    assert "Pancas/ES" in _corpo(candidata, "portal:inscricao", inscricao.id)
    assert "Pancas/ES" in _corpo(gestao, "interface:inscricao-recebida", inscricao.id)

    anonimo = Client()
    assert "Pancas" not in _corpo(anonimo, "portal:vitrine")
    assert "Pancas" not in _corpo(anonimo, "portal:selecao", edital.id)
    for rota, identificador in (
        ("portal:comprovante", inscricao.id),
        ("portal:inscricoes", None),
        ("portal:acompanhamento", inscricao.id),
    ):
        assert "Pancas" not in _corpo(candidata, rota, identificador), rota
    assert "Pancas" not in _corpo(gestao, "interface:inscricoes", edital.id)
    assert "Pancas" not in "\n".join(tecnico.linhas)

    registros = list(RegistroAuditoria.objects.values())
    assert registros, "sem trilha, o teste não mediria nada"
    assert "Pancas" not in str(registros)
    assert Inscricao.objects.filter(residencia_municipio="Pancas").count() == 1


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_com_uma_inscricao_o_relatorio_nao_diz_de_onde_ela_e(jornada):
    edital, _, _, gestao, _ = jornada

    relatorio = _corpo(gestao, "interface:relatorio-do-edital", edital.id)

    assert "Distribuição geográfica dos inscritos" in relatorio
    assert "Pancas" not in relatorio
