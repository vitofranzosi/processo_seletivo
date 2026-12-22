"""Os exemplos da skill contra o banco (183; FR-8559; SC-2961).

Os válidos importam; os inválidos de domínio são recusados pelo `replace_draft` com o trecho que o
`LEIA-ME.md` dos inválidos promete — e o rascunho fica vazio.
"""

import pytest

from processo_seletivo.editais.application.reaproveitamento import rascunho_vazio
from processo_seletivo.editais.importacao import RECURSOS
from processo_seletivo.editais.importacao.leitura import Recusa
from processo_seletivo.processos.models import Edital
from tests.importacao.conftest import decisoes_completas, importar
from tests.unit.editais.importacao.test_recursos import _tabela_dos_invalidos

pytestmark = pytest.mark.django_db
EXEMPLOS = RECURSOS / "exemplos"


@pytest.mark.parametrize(
    "caminho", sorted((EXEMPLOS / "validos").glob("*.json")), ids=lambda p: p.name
)
def test_os_exemplos_validos_importam(caminho, edital_vazio, elaborador):
    conteudo = caminho.read_bytes()
    editado, preparo = importar(edital_vazio, elaborador, conteudo, decisoes_completas(conteudo))
    assert not rascunho_vazio(editado)
    assert preparo.traducao.resumo["perfis"] >= 1
    # O contrato da importação não fala da pergunta do município, e o importado não pergunta (205).
    assert editado.solicita_municipio is False


@pytest.mark.parametrize(
    "nome", sorted(n for n, (camada, _) in _tabela_dos_invalidos().items() if camada == "dominio")
)
def test_os_invalidos_de_dominio_sao_recusados(nome, edital_vazio, elaborador):
    _, trecho = _tabela_dos_invalidos()[nome]
    conteudo = (EXEMPLOS / "invalidos" / nome).read_bytes()
    with pytest.raises(Recusa) as erro:
        importar(edital_vazio, elaborador, conteudo, decisoes_completas(conteudo))
    assert erro.value.camada == "dominio"
    assert trecho.lower() in " ".join(p.mensagem for p in erro.value.problemas).lower()
    assert rascunho_vazio(Edital.objects.get(pk=edital_vazio.pk))
