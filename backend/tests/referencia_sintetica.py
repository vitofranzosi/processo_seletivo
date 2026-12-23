"""O modelo de referência sintético da suíte (201, research T-015).

**Por que ele existe.** O catálogo real só recebe um modelo depois da revisão de domínio dele
(Q-MR-6, T049), e o código não pode esperar por ela: sem um modelo, nada da aplicação, da biblioteca
em duas seções, do banner ou da verificação teria o que exercitar. Este modelo é **de teste**: não
vem de edital nenhum, não foi revisto por ninguém do domínio, e nunca entra no catálogo do GPS. A
fixture `catalogo_sintetico` (`tests/conftest.py`) o põe no lugar do catálogo da entrega.

**O que ele tem, e por quê** — o mínimo que exercita cada regra do contrato do arquivo:

- um Perfil por sorteio (`SOR`), pelo método comum sem a extração, e um por pontuação (`PON`), sobre
  uma Etapa classificatória;
- o Cronograma com a âncora (o período de inscrições) e um Evento **antes** dela, a publicação do
  Edital — o que uma âncora próxima demais põe no passado;
- uma seção com um trecho de cada espécie e a remissão a um anexo esperado, o ANEXO II;
- o nome do Perfil de sorteio como trecho a substituir, fora das seções;
- o efeito esperado da Classificação de cada Perfil, com a "cláusula" que o sustenta.

**O arquivo é gerado, e não escrito à mão.** `regerar` compõe o rascunho num banco de teste, lê
`edital_snapshot` e grava `tests/modelos_de_referencia/sintetico-de-teste/v1.json`, como o roteiro
de geração faria com um modelo real (research T-012). Para regerar — depois de mudar `RASCUNHO` ou
`METADADOS` —, rode este arquivo explicitamente (o padrão `test_*.py` da suíte não o coleta):

    make test-pg DB_NAME=ps_201 PYTEST_WORKERS=0 PYTEST_ADDOPTS="tests/referencia_sintetica.py"

e copie para `VERSAO` os dois resumos que ele imprime. **Regerar é lançar outra versão** para um
modelo real; para este, que é de teste, é só manter a suíte coerente.
"""

import hashlib
import json
from datetime import date
from pathlib import Path

from processo_seletivo.editais.referencia.catalogo import (
    Catalogo,
    ModeloDeReferencia,
    RevisaoDeDominio,
    VersaoDeReferencia,
)

CHAVE = "sintetico-de-teste"
RAIZ = Path(__file__).resolve().parent / "modelos_de_referencia"

PERFIL_SORTEIO = "00000000-0000-4000-8201-000000000001"
PERFIL_PONTUACAO = "00000000-0000-4000-8201-000000000002"
MARCO_SORTEIO = "00000000-0000-4000-8201-000000000003"
MARCO_PONTUACAO = "00000000-0000-4000-8201-000000000004"
MODALIDADE_SORTEIO = "00000000-0000-4000-8201-000000000005"
MODALIDADE_PONTUACAO = "00000000-0000-4000-8201-000000000006"
EVENTO_PUBLICACAO = "00000000-0000-4000-8201-000000000011"
EVENTO_INSCRICOES = "00000000-0000-4000-8201-000000000012"
EVENTO_ANALISE = "00000000-0000-4000-8201-000000000013"
EVENTO_RESULTADO = "00000000-0000-4000-8201-000000000014"
ETAPA_ANALISE = "00000000-0000-4000-8201-000000000021"
DOCUMENTO = "00000000-0000-4000-8201-000000000031"

ANCORA = EVENTO_INSCRICOES
# O dia em que a âncora cai no arquivo: o início das inscrições do "edital de referência".
DATA_NOMINAL = date(2027, 3, 1)

NOME_DO_CURSO = "Curso de Formação Exemplar"
PAGINA_DA_UNIDADE = "exemplo.ifes.edu.br"
NORMA_DA_INSTITUICAO = "Resolução do Conselho Superior do Ifes nº 1/2020"

METODO_SEM_A_EXTRACAO = {
    "algorithm": "IFES-SORTEIO-SHA256-v1",
    "source": "Loteria Federal",
    "derivation": "a extração de sábado imediatamente anterior à data publicada",
    "normalization": {
        "rule": "DIGITOS_EM_SEQUENCIA",
        "text": "os cinco números sorteados, na ordem dos prêmios",
    },
    "substitutionRule": {
        "rule": "OCORRENCIA_SEGUINTE_DA_MESMA_FONTE",
        "text": "não havendo extração na data, vale a extração seguinte da mesma fonte",
    },
}

TEXTO_DA_INSCRICAO = (
    f"As inscrições serão feitas na página {PAGINA_DA_UNIDADE}, no período do Cronograma. "
    f"A reserva de vagas segue a {NORMA_DA_INSTITUICAO}. "
    "Quem precisar de atendimento especializado apresenta o requerimento do ANEXO II."
)


def _corte(alvo, excedente=0):
    return {
        "targetKind": "FIXED",
        "targetCount": alvo,
        "surplusCount": excedente,
        "tieOutcome": "STRICT",
        "governedStage": "NONE",
        "continuation": "NONE",
    }


def _marco(identidade, codigo, nome, forma, etapas, corte):
    return {
        "id": identidade,
        "code": codigo,
        "name": nome,
        "orderProduction": forma,
        "stages": etapas,
        "operation": "SOMA_PONDERADA",
        "normalization": "NENHUMA",
        "rounding": {"scale": 2, "mode": "MEIO_PARA_CIMA"},
        "tiebreakers": [],
        "cutRule": corte,
        # Todo marco responde se cabe recurso (209, FR-11310, FR-11343): o modelo que calasse
        # geraria derivados que não publicam. Os dois respondem que não cabe.
        "appealWindow": {"admits": False, "durationDays": None, "unit": "DIAS_CORRIDOS"},
    }


def _perfil(identidade, codigo, nome, vagas, modalidade, marco):
    return {
        "id": identidade,
        "code": codigo,
        "name": nome,
        "immediateVacancies": vagas,
        "reserveType": "NONE",
        "competitionModalities": [
            {"id": modalidade, "code": "AC", "name": "Ampla concorrência", "vacancies": vagas}
        ],
        "generalCompetitionModalityId": modalidade,
        "classificationMilestones": [marco],
        "callForm": "PUBLICATION",
    }


RASCUNHO = {
    "profiles": [
        _perfil(
            PERFIL_SORTEIO,
            "SOR",
            NOME_DO_CURSO,
            10,
            MODALIDADE_SORTEIO,
            _marco(
                MARCO_SORTEIO,
                "FINAL",
                "Classificação por sorteio",
                "POR_SORTEIO",
                [],
                _corte(10, 5),
            ),
        ),
        _perfil(
            PERFIL_PONTUACAO,
            "PON",
            "Bolsista de apoio",
            2,
            MODALIDADE_PONTUACAO,
            _marco(
                MARCO_PONTUACAO,
                "FINAL",
                "Classificação pela análise de títulos",
                "POR_PONTUACAO",
                [ETAPA_ANALISE],
                _corte(2),
            ),
        ),
    ],
    "drawMethod": METODO_SEM_A_EXTRACAO,
    "schedule": [
        {
            "id": EVENTO_PUBLICACAO,
            "type": "PUBLICACAO",
            "description": "Publicação do Edital",
            "startAt": "2027-02-22T10:00:00-03:00",
            "order": 1,
        },
        {
            "id": EVENTO_INSCRICOES,
            "type": "INSCRICAO",
            "description": "Período de inscrições",
            "startAt": "2027-03-01T00:00:00-03:00",
            "endAt": "2027-03-10T23:59:00-03:00",
            "order": 2,
            "isRegistrationPeriod": True,
        },
        {
            "id": EVENTO_ANALISE,
            "type": "ETAPA",
            "description": "Análise de títulos",
            "startAt": "2027-03-15T08:00:00-03:00",
            "endAt": "2027-03-19T18:00:00-03:00",
            "order": 3,
        },
        {
            "id": EVENTO_RESULTADO,
            "type": "RESULTADO",
            "description": "Resultado final",
            "startAt": "2027-03-26T17:00:00-03:00",
            "order": 4,
        },
    ],
    "stages": [
        {
            "id": ETAPA_ANALISE,
            "name": "Análise de títulos",
            "order": 1,
            "weight": "1.0000",
            "classificatory": True,
            "evaluationsPerRegistration": 1,
            "maximumScore": "100.0000",
            "scheduleEventId": EVENTO_ANALISE,
            "modalityCodes": None,
        }
    ],
    "documentRequirements": [
        {
            "id": DOCUMENTO,
            "key": "identidade",
            "name": "Documento de identificação",
            "instructions": "frente e verso",
            "required": True,
            "order": 1,
        }
    ],
    "sections": [{"key": "inscricao", "content": TEXTO_DA_INSCRICAO}],
}

# O que mora no arquivo fora do conteúdo (contracts/arquivo-do-modelo.md). As frases dos motivos
# são procuradas na prévia do documento pela FR-10458: precisam ser únicas o bastante para que
# achá-las lá seja prova de vazamento, e não coincidência.
ORIGEM_DA_SECAO = "Adaptado do edital sintético de teste, item 3 — origem que não vai ao documento"
MOTIVO_DA_PAGINA = "endereço da página da unidade sintética, motivo que não vai ao documento"
MOTIVO_DA_NORMA = "norma da instituição sintética, motivo que não vai ao documento"
MOTIVO_DO_CURSO = "curso da oferta sintética, motivo que não vai ao documento"
POR_QUE_NAO_VEM = "o formulário é da unidade sintética, e não vem — motivo fora do documento"
LIMITACAO = "Modelo sintético de teste: limitação que não vai ao documento"

METADADOS = {
    "origem_das_secoes": {"inscricao": ORIGEM_DA_SECAO},
    "trechos": [
        {
            "elemento": "sections/key=inscricao/content",
            "texto": PAGINA_DA_UNIDADE,
            "especie": "substituir",
            "motivo": MOTIVO_DA_PAGINA,
        },
        {
            "elemento": "sections/key=inscricao/content",
            "texto": NORMA_DA_INSTITUICAO,
            "especie": "instituicao",
            "motivo": MOTIVO_DA_NORMA,
        },
        {
            "elemento": "profiles/code=SOR/name",
            "texto": NOME_DO_CURSO,
            "especie": "substituir",
            "motivo": MOTIVO_DO_CURSO,
        },
    ],
    "anexos_esperados": [
        {
            "rotulo": "ANEXO II",
            "conteudo": "Requerimento de atendimento especializado",
            "por_que_nao_vem": POR_QUE_NAO_VEM,
        }
    ],
    "verificacao": {
        # A extração do sorteio não vem: é o único impedimento que a submissão do derivado acusa
        # antes de alguém a declarar (116, FR-3717).
        "impedimentos_esperados": ["common_draw_method_invalid"],
        "perfis": {
            "SOR": {
                "forma": "SORTEIO",
                "efeito": "ordem pelo sorteio; dentro do corte as 10 vagas e 5 de excedente",
                "alvo": 10,
                "excedente": 5,
                "clausula": "item 1.1 do edital sintético",
            },
            "PON": {
                "forma": "PONTUACAO",
                "efeito": "ordem pela nota da análise de títulos; dentro do corte as 2 vagas",
                "notas": {"ana": "90.00", "bia": "75.00", "caio": "82.00", "duda": "60.00"},
                "ordem_esperada": ["ana", "caio", "bia", "duda"],
                "dentro_do_corte": ["ana", "caio"],
                "clausula": "item 1.2 do edital sintético",
            },
        },
    },
}

VERSAO = VersaoDeReferencia(
    numero=1,
    lancada_em=date(2026, 12, 21),
    resumo_do_conteudo="17393e510ed4de73db923e20a843ffa710ef328ed5cbca7ed04b12c8b33eb1d1",
    resumo_do_arquivo="e5203e4b594e3f7e8cdaa6a107324d027ed87dba95763f432e73b57b5ea125fa",
    revisao_de_dominio=RevisaoDeDominio(
        quem="ninguém — modelo sintético de teste",
        papel="suíte de testes",
        quando=date(2026, 12, 21),
        o_que="nada: este modelo não vem de edital nenhum e nunca entra no catálogo do GPS",
    ),
    conferencia=(("modelo sintético", "não se aplica"),),
)

MODELO = ModeloDeReferencia(
    chave=CHAVE,
    nome="Seleção sintética de teste",
    finalidade="Um Perfil por sorteio e um por pontuação, para exercitar os modelos do GPS.",
    categoria="OUTRAS",
    edital_de_referencia="Edital 1/2027 sintético",
    limitacoes=(LIMITACAO,),
    ancora=ANCORA,
    pergunta_da_ancora="Quando abrem as inscrições?",
    da_ancora="do início das inscrições",
    atual=1,
    versoes=(VERSAO,),
)


def catalogo_sintetico(*modelos, raiz=RAIZ):
    """Um catálogo só com o modelo sintético — ou com os `modelos` dados, na mesma raiz."""
    return Catalogo(modelos or (MODELO,), raiz)


def arquivo():
    return json.loads((RAIZ / CHAVE / "v1.json").read_bytes())


def gravar(caminho, dados):
    """Chaves ordenadas e indentação de 2, como o roteiro de geração grava (contracts)."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(dados, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    caminho.write_text(texto, encoding="utf-8")
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def test_regerar(db, api_client):
    """Compõe o rascunho, lê o conteúdo canônico e grava o arquivo. Só roda quando chamado."""
    from processo_seletivo.editais.domain.referencia import CHAVES_DE_IDENTIFICACAO
    from processo_seletivo.processos.models import Edital
    from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
    from processo_seletivo.shared.canonical import canonical_sha256
    from tests.fixtures.edital import actor_headers
    from tests.fixtures.publicacao import _gravar_rascunho

    criado = api_client.post(
        "/api/v1/admin/processos",
        {
            "institutionalCode": "SINT-2027",
            "title": "Processo sintético",
            "firstEdital": {"number": "1", "year": 2027, "title": "Edital sintético"},
        },
        format="json",
        HTTP_AUTHORIZATION="Bearer gestor-x|cefor|processo:criar,processo:ativar,edital:criar",
        HTTP_IDEMPOTENCY_KEY="referencia-sintetica-0001",
        HTTP_X_CORRELATION_ID="201",
    )
    assert criado.status_code == 201, criado.content
    edital = Edital.objects.get(processo_id=criado.json()["id"])
    _gravar_rascunho(
        api_client,
        edital,
        RASCUNHO,
        actor_headers("preparador", ["edital:elaborar"], key="referencia-sintetica"),
    )
    edital.refresh_from_db()
    conteudo = {
        chave: valor
        for chave, valor in edital_snapshot(edital).items()
        if chave not in CHAVES_DE_IDENTIFICACAO
    }
    resumo_do_arquivo = gravar(RAIZ / CHAVE / "v1.json", {"conteudo": conteudo, **METADADOS})
    print(f"\nresumo_do_conteudo={canonical_sha256(conteudo)}")
    print(f"resumo_do_arquivo={resumo_do_arquivo}")


def catalogo_alterado(pasta, alterar, *, numero=1, modelo=MODELO):
    """Um catálogo com o arquivo do modelo sintético alterado e **registrado** com os resumos novos.

    É o caso de prova da SC-4205: o arquivo passa no guardião de forma — os resumos conferem —, e só
    a aplicação ou a verificação o recusam. Grava em `pasta`, que é do teste.
    """
    from dataclasses import replace

    from processo_seletivo.shared.canonical import canonical_sha256

    dados = arquivo()
    alterar(dados)
    resumo_do_arquivo = gravar(pasta / modelo.chave / f"v{numero}.json", dados)
    versao = replace(
        VERSAO,
        numero=numero,
        resumo_do_arquivo=resumo_do_arquivo,
        resumo_do_conteudo=canonical_sha256(dados["conteudo"]),
    )
    return Catalogo((replace(modelo, versoes=(versao,), atual=numero),), pasta)


def textos_fora_do_documento():
    """A origem, os motivos e as limitações do sintético: nada disso pode ir ao documento."""
    from processo_seletivo.editais.domain.referencia import textos_fora_do_documento as fora

    return fora(arquivo(), MODELO.limitacoes)
