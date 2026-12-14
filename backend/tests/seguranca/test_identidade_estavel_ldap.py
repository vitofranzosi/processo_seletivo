import base64

import pytest

from processo_seletivo.seguranca.autenticacao import (
    IdentidadeAutenticada,
    resolver_pessoa,
)
from processo_seletivo.seguranca.models import IdentidadeExterna

pytestmark = pytest.mark.django_db


def test_identificador_opaco_preserva_a_pessoa_quando_dados_mutaveis_mudam():
    identificador = base64.urlsafe_b64encode(bytes(range(16))).decode().rstrip("=")
    primeira = IdentidadeAutenticada("ifes-ad", identificador, "Nome Inicial", "um@example.test")
    pessoa, _ = resolver_pessoa(primeira)

    alterada = IdentidadeAutenticada("ifes-ad", identificador, "Nome Atual", "dois@example.test")
    mesma, _ = resolver_pessoa(alterada)

    assert mesma.pk == pessoa.pk
    assert (mesma.first_name, mesma.email) == ("Nome Atual", "dois@example.test")
    assert IdentidadeExterna.objects.count() == 1


def test_email_igual_nao_funde_identidades_distintas():
    uma, _ = resolver_pessoa(IdentidadeAutenticada("ifes-ad", "id-1", "Uma", "igual@x.test"))
    outra, _ = resolver_pessoa(IdentidadeAutenticada("ifes-ad", "id-2", "Outra", "igual@x.test"))
    assert uma.pk != outra.pk
