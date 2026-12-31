from datetime import date

import pytest
from django.test import Client
from django.urls import reverse

from processo_seletivo.coincidencias.application import decisao
from processo_seletivo.coincidencias.application.participacao import efeitos_para_identidade
from processo_seletivo.coincidencias.models import ConclusaoDaIdentidade
from processo_seletivo.portal.identidade import IdentidadeDoCandidato
from tests.builders.coincidencias import acrescentar_inscricao, conclusao_da_outra
from tests.conftest import ator_institucional
from tests.fixtures.candidato import MARIA, identificar

pytestmark = pytest.mark.django_db(transaction=True)
Compatibilidade = ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao


def test_candidato_recebe_somente_o_proprio_efeito(caso_de_cpf_da_maria):
    cenario = caso_de_cpf_da_maria
    ator = ator_institucional("presidente", "comissao:gerir")
    previa = decisao.preparar(
        ator=ator,
        caso=cenario.caso,
        conclusoes={
            **conclusao_da_outra(cenario),
            cenario.inscricao.identity_subject: {
                "grupo_de_pessoa": 1,
                "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
                "compatibilidade_da_identificacao": Compatibilidade.COMPATIVEL,
            },
        },
    )
    decisao.confirmar(
        ator=ator,
        caso=cenario.caso,
        previa=previa,
        fundamentacao="Consulta e documento conferidos.",
    )

    efeitos = efeitos_para_identidade(
        inscricoes=[cenario.inscricao], identity_subject=cenario.inscricao.identity_subject
    )

    assert set(efeitos) == {cenario.inscricao.id}
    assert "CPF" not in efeitos[cenario.inscricao.id]["rotulo"]
    assert cenario.inscricao.email not in efeitos[cenario.inscricao.id]["rotulo"]
    assert efeitos[cenario.inscricao.id]["fundamento"] == "Única no Perfil"
    # 193 (FR-9530, FR-9550): sem prazo de revisão e sem canal próprio da regra.
    assert "prazo_de_revisao" not in efeitos[cenario.inscricao.id]
    assert "canal_de_revisao" not in efeitos[cenario.inscricao.id]


def test_acompanhamento_mostra_so_o_efeito_da_propria_inscricao(client, caso_de_cpf_da_maria):
    cenario = caso_de_cpf_da_maria
    segunda = acrescentar_inscricao(cenario, subject="cand:segunda-identidade")
    identidade_da_segunda = IdentidadeDoCandidato(
        segunda.identity_subject,
        segunda.nome,
        segunda.cpf,
        segunda.email,
        date(1990, 5, 20),
    )
    ator = ator_institucional("presidente", "comissao:gerir")
    conclusoes = {
        inscricao.identity_subject: {
            "grupo_de_pessoa": 1,
            "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
            "compatibilidade_da_identificacao": Compatibilidade.COMPATIVEL,
        }
        for inscricao in (cenario.inscricao, segunda)
    } | conclusao_da_outra(cenario)
    decisao.confirmar(
        ator=ator,
        caso=cenario.caso,
        previa=decisao.preparar(ator=ator, caso=cenario.caso, conclusoes=conclusoes),
        fundamentacao="Documentos das duas identidades conferidos pela comissão.",
    )

    identificar(client, identidade_da_segunda)
    resposta_da_segunda = client.get(reverse("portal:acompanhamento", args=[segunda.id]))
    corpo_da_segunda = resposta_da_segunda.content.decode()

    assert resposta_da_segunda.status_code == 200
    assert "Decisão sobre esta inscrição" in corpo_da_segunda
    assert "Esta inscrição permanece efetiva" in corpo_da_segunda
    assert "Mais recente no Perfil" in corpo_da_segunda
    assert cenario.inscricao.email not in corpo_da_segunda
    assert cenario.inscricao.protocolo not in corpo_da_segunda
    assert "Documentos das duas identidades" not in corpo_da_segunda

    cliente_da_primeira = Client()
    identificar(cliente_da_primeira, MARIA)
    resposta_da_primeira = cliente_da_primeira.get(
        reverse("portal:acompanhamento", args=[cenario.inscricao.id])
    )
    corpo_da_primeira = resposta_da_primeira.content.decode()

    assert resposta_da_primeira.status_code == 200
    assert "Esta inscrição foi substituída por um envio posterior" in corpo_da_primeira
    # O topo não promete resultado a quem perdeu o efeito, e a lista não a marca como em curso.
    assert "Inscrição sem efeito" in corpo_da_primeira
    assert "O resultado será publicado conforme o Edital" not in corpo_da_primeira
    assert "O resultado será publicado conforme o Edital" in corpo_da_segunda
    lista = cliente_da_primeira.get(reverse("portal:inscricoes") + "?todas=1").content.decode()
    assert "Inscrição sem efeito" in lista
    assert "✓ Inscrição enviada" not in lista
    assert segunda.email not in corpo_da_primeira
    assert segunda.protocolo not in corpo_da_primeira
    assert "Documentos das duas identidades" not in corpo_da_primeira


def test_acompanhamento_nomeia_sem_efeito_sem_expor_a_identidade_compativel(
    client, caso_de_cpf_da_maria
):
    cenario = caso_de_cpf_da_maria
    segunda = acrescentar_inscricao(cenario, subject="cand:identidade-incompativel")
    ator = ator_institucional("presidente", "comissao:gerir")
    decisao.confirmar(
        ator=ator,
        caso=cenario.caso,
        previa=decisao.preparar(
            ator=ator,
            caso=cenario.caso,
            conclusoes={
                **conclusao_da_outra(cenario),
                cenario.inscricao.identity_subject: {
                    "grupo_de_pessoa": 1,
                    "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
                    "compatibilidade_da_identificacao": Compatibilidade.COMPATIVEL,
                },
                segunda.identity_subject: {
                    "grupo_de_pessoa": 2,
                    "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.INFORMADO_INCORRETAMENTE,
                    "compatibilidade_da_identificacao": Compatibilidade.INCOMPATIVEL,
                },
            },
        ),
        fundamentacao="O documento da segunda identidade diverge do CPF consultado.",
    )
    identificar(
        client,
        IdentidadeDoCandidato(
            segunda.identity_subject,
            segunda.nome,
            segunda.cpf,
            segunda.email,
            date(1990, 5, 20),
        ),
    )

    resposta = client.get(reverse("portal:acompanhamento", args=[segunda.id]))
    corpo = resposta.content.decode()

    assert resposta.status_code == 200
    assert "sem efeito por incompatibilidade de identificação" in corpo
    assert cenario.inscricao.email not in corpo
    assert cenario.inscricao.protocolo not in corpo
    assert "diverge do CPF consultado" not in corpo
