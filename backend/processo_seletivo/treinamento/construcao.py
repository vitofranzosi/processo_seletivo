"""Os passos com que os cenários se montam — todos pelos comandos da aplicação (134, FR-4640).

**Nenhuma linha de domínio é escrita por aqui.** Cada passo chama o mesmo comando que a tela
chama, com um ator que tem só a capacidade daquele passo: a segregação de funções, a idempotência,
a trilha e as recusas do domínio valem para o gerador como valem para a pessoa. Quando um comando
recusa, o cenário inteiro é desfeito (a transação é do serviço), e a recusa chega a quem rodou o
comando com a frase do domínio — que é a regra funcionando, e não obstáculo a contornar.

**Os moldes são os do `seed_demo`**, e não outros: são os rascunhos que a suíte prova publicáveis a
cada commit (`tests/integration/test_seed_demo.py`). O que muda é só o que precisa mudar — os
identificadores, que `identificadores.remapear` troca pelos da rodada, e as quantidades.

A única exceção ao "pelo comando" é a mesma do `seed_demo`, e pela mesma razão: a credencial
verificada de quem já se inscreveu (`dar_acesso`), que representa uma prova de e-mail que já
aconteceu, e sem a qual a pessoa fictícia não teria como entrar no portal.
"""

import copy
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from processo_seletivo.processos.management.commands import seed_demo as molde
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (
    A_COMISSAO_DIZ,
    ATENDE_PELO_GPS,
    FORMA_POR_PUBLICACAO,
    LUGAR_GPS,
    NADA_A_FAZER,
)
from processo_seletivo.seguranca.domain import Actor
from processo_seletivo.shared.tempo import ZONA
from processo_seletivo.treinamento import identificadores as ids
from processo_seletivo.treinamento.identificadores import MOLDE, do_molde

# A data de nascimento entrou no cadastro com a `180`. Uma só para todas as pessoas de treino: os
# cenários não a comparam, e sem ela o envio pelo caminho do portal seria recusado.
NASCIMENTO_DE_TREINO = date(1995, 5, 20)

# Quem pratica cada passo. Identificadores próprios, que se denunciam na trilha e na página de
# acesso da demonstração — e que **não** começam por `pessoa-`, o formato do identificador
# institucional (`doc/homologacao-com-o-seletor-de-demonstracao.md`).
GESTAO = "treino.gestao"
ELABORACAO = "treino.elaboracao"
HOMOLOGACAO = "treino.homologacao"
PUBLICACAO = "treino.publicacao"
PRESIDENCIA = "treino.presidencia"
AVALIACAO_1 = "treino.avaliacao1"
AVALIACAO_2 = "treino.avaliacao2"
# Quem admite o recurso já interposto do C08. **Não é da comissão**, e não pode ser: quem
# consolidou a prova ou emitiu a ordem atacada está impedido de apreciar o recurso contra ela
# (018, FR-039).
JULGAMENTO = "treino.julgamento"
EQUIPE = (
    GESTAO,
    ELABORACAO,
    HOMOLOGACAO,
    PUBLICACAO,
    PRESIDENCIA,
    AVALIACAO_1,
    AVALIACAO_2,
    JULGAMENTO,
)

# O provisionamento de treinamento da formalização (FR-6720 a FR-6729): quem concede o papel e
# designa, e a pessoa do setor. **`ACESSOS` só existe em memória** (FR-6724): não recebe vínculo nem
# é pessoa, e por isso ninguém entra com o poder de conceder. **`FORMALIZACAO` é pessoa**, porque a
# designação e o vínculo apontam para um usuário — e é o vínculo que faz o Centro contar a
# designação como efetiva (a FR-6107 da `153`). O identificador não começa por `pessoa-`: a busca da
# gestão de acessos e a entrada institucional não a alcançam.
ACESSOS = "treino.acessos"
FORMALIZACAO = "treino.formalizacao"

# Os papéis que cada ator exerce, nos nomes do seletor (`interface/identidade.PAPEIS`). O gerador
# não inventa capacidade: cada ator recebe só as permissões que o papel dele dá na tela.
_PERMISSOES = {
    GESTAO: (
        "processo:criar",
        "edital:criar",
        "edital:cancelar",
        "processo:cancelar",
        "comissao:gerir",
        "inscricao:consultar",
    ),
    ELABORACAO: (
        "edital:elaborar",
        "edital:submeter",
        "retificacao:elaborar",
        "retificacao:submeter",
    ),
    HOMOLOGACAO: ("edital:homologar", "retificacao:homologar"),
    PUBLICACAO: ("edital:publicar", "retificacao:publicar", "resultado:publicar"),
    # O Julgador de recursos do seletor, e só ele: `recurso:julgar` é capacidade própria, que não se
    # pendura em papel nenhum da comissão (`interface/identidade.py`).
    JULGAMENTO: ("recurso:julgar",),
    # O Administrador de acessos da unidade do catálogo da `107`, que o seletor não oferece: é a
    # exceção à FR-4642 que a FR-6724 nomeia, e só concede e designa.
    ACESSOS: ("acesso:gerir", "acesso:consultar"),
    # Presidir e avaliar não são papéis: a base é o vínculo com a comissão do Processo.
    PRESIDENCIA: (),
    AVALIACAO_1: (),
    AVALIACAO_2: (),
}

# O texto que marca todo arquivo e todo ato do gerador. Vai no PDF fictício, nas justificativas e
# nos pareceres — de modo que nenhum documento produzido em treinamento se passe por ato real
# (FR-4633).
MARCA = "TREINAMENTO — DADO FICTÍCIO, SEM VALOR LEGAL"


def pdf_ficticio(titulo):
    """Um PDF de uma página, válido, com a marca de treinamento escrita nele."""
    # Latin-1 é o que a fonte padrão do PDF escreve; o travessão não existe nela e sairia "?".
    texto = f"{MARCA} - {titulo}".replace("—", "-").encode("latin-1", "replace")
    texto = texto.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")
    conteudo = b"BT /F1 12 Tf 40 760 Td (" + texto + b") Tj ET"
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(conteudo)).encode() + b" >>\nstream\n" + conteudo + b"\nendstream",
    ]
    corpo = b"%PDF-1.4\n"
    posicoes = []
    for numero, objeto in enumerate(objetos, 1):
        posicoes.append(len(corpo))
        corpo += f"{numero} 0 obj\n".encode() + objeto + b"\nendobj\n"
    xref = len(corpo)
    corpo += f"xref\n0 {len(objetos) + 1}\n0000000000 65535 f \n".encode()
    for posicao in posicoes:
        corpo += f"{posicao:010d} 00000 n \n".encode()
    corpo += (
        f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    ).encode()
    return corpo


#: O vídeo do C19 (171, FR-7337): barras de cor e um tom, com a faixa "TREINAMENTO - VIDEO
#: FICTICIO, SEM VALOR LEGAL", gerado pelo ffmpeg (`testsrc2`), 12 segundos, sem rosto nem voz de
#: ninguém. **Um arquivo, e não bytes montados à mão** como o PDF acima: a comissão precisa
#: assistir, e o contêiner sintético da suíte (`tests/fixtures/videos_sinteticos.py`) não toca.
VIDEO_DE_TREINAMENTO = Path(__file__).resolve().parent / "amostras" / "video-de-treinamento.mp4"


def arquivo_ficticio(titulo, nome):
    return SimpleUploadedFile(nome, pdf_ficticio(titulo), content_type="application/pdf")


# ---------------------------------------------------------------------------------------------
# Os moldes do rascunho
# ---------------------------------------------------------------------------------------------

DOC_IDENTIFICACAO = do_molde("61")
DOC_DIPLOMA = do_molde("62")
DOC_RESIDENCIA = do_molde("63")
DOC_AUTODECLARACAO = do_molde("64")
# Só no C26 (225): o documento condicional que a convocação pede ao lado do Requerimento.
DOC_QUITACAO_MILITAR = do_molde("65")
PERFIL = do_molde("b1")
MARCO = do_molde("a1")
ETAPA_PROVA = do_molde("d1")
ETAPA_TITULOS = do_molde("d2")
ETAPA_DOCUMENTAL = do_molde("d3")
AMPLA = do_molde("e1")
RESERVADA = do_molde("e2")
EVENTO_INSCRICOES = do_molde("c1")
# A Etapa restrita do C18 (171): só neste cenário, e fora do molde do `seed_demo`, que não tem
# nenhuma. Os outros cenários não a veem.
ETAPA_VERIFICACAO = do_molde("d4")
EVENTO_VERIFICACAO = do_molde("c9")
NOME_DA_VERIFICACAO = "Verificação da autodeclaração"


def etapa_da_verificacao(*, video=False):
    """A Etapa restrita e colegiada do C18: dois pareceres, confirma só por unanimidade (171).

    Antes da Prova na ordem, para que a progressão a torne esperada pelo marco que lê a Prova — num
    Edital do Ifes ela vem antes da classificação. O efeito é o padrão da `164`: retira da reserva e
    mantém a ampla. Dois pareceres, e não três, porque a comissão do gerador tem dois avaliadores; a
    unanimidade admite número par (`165`).
    """
    return {
        "id": ETAPA_VERIFICACAO,
        "name": NOME_DA_VERIFICACAO,
        "order": 0,
        "weight": None,
        "eliminatory": True,
        "classificatory": False,
        "minimumScore": None,
        "forma": "DECISORIA",
        "rotuloFavoravel": "Confirmada",
        "rotuloDesfavoravel": "Não confirmada",
        "evaluationsPerRegistration": 2,
        "deliberationRule": "UNANIMOUS_FOR_FAVORABLE",
        "modalityCodes": ["PPP"],
        "unfavorableOutcomeEffect": "RESERVE_REMOVAL",
        "absenceEffect": "RESERVE_REMOVAL",
        "scheduleEventId": EVENTO_VERIFICACAO,
        # O C19 é a mesma Etapa com o vídeo (166): a admissão é da Etapa publicada, e o resto —
        # alcance, pareceres, regra, efeito — não muda (171, FR-7337).
        "videoOption": video,
    }


def evento_da_verificacao(inicio, fim):
    return {
        "id": EVENTO_VERIFICACAO,
        "type": NOME_DA_VERIFICACAO,
        "description": "Entrevista com a comissão, para quem se inscreveu na reserva de vagas.",
        "startAt": inicio,
        "endAt": fim,
        "order": 9,
        "isRegistrationPeriod": False,
    }


# Os Eventos da publicação própria do resultado da Etapa (185, D-001), do C22 e do C23 (196, CEN-1):
# a convocação, a preliminar, o recurso e a definitiva, cada um marcado com a Etapa. Posições
# próprias, na faixa `7x`, que nenhuma peça do molde nem de outro cenário usa.
EVENTOS_DO_RESULTADO_DA_VERIFICACAO = {
    "CONVOCACAO": (do_molde("71"), "Convocação para a verificação da autodeclaração"),
    "PRELIMINAR": (do_molde("72"), "Resultado preliminar da verificação da autodeclaração"),
    "RECURSO": (do_molde("73"), "Recurso contra o resultado preliminar da verificação"),
    "DEFINITIVA": (do_molde("74"), "Resultado definitivo da verificação da autodeclaração"),
}


def etapa_da_verificacao_com_resultado_proprio():
    """A Etapa restrita do C18, com o resultado publicado em ato próprio (185).

    É o desenho de um Edital do Ifes para a heteroidentificação: o desfecho da verificação sai num
    documento próprio, com prazo de recurso, antes da classificação.
    """
    return {**etapa_da_verificacao(), "ownResultPublication": True}


def eventos_do_resultado_da_verificacao(periodos):
    """`periodos` é `{papel: (início, fim)}`; devolve os quatro Eventos marcados com a Etapa."""
    return [
        {
            "id": identidade,
            "type": "OUTRO",
            "description": descricao,
            "startAt": periodos[papel][0],
            "endAt": periodos[papel][1],
            # Provisório: `elaborar(ordem_cronologica=True)` renumera o cronograma pela data.
            "order": 9,
            "isRegistrationPeriod": False,
            "stageResult": {"stageId": ETAPA_VERIFICACAO, "role": papel},
        }
        for papel, (identidade, descricao) in EVENTOS_DO_RESULTADO_DA_VERIFICACAO.items()
    ]


# A Etapa de Entrevista do C20 (167): só neste cenário, e fora do molde, como a do C18. Posições
# próprias — `d5` e `c5` —, que nenhuma peça do molde nem do C18 usa.
ETAPA_ENTREVISTA = do_molde("d5")
EVENTO_ENTREVISTA = do_molde("c5")
NOME_DA_ENTREVISTA = "Entrevista"


def etapa_da_entrevista():
    """A Entrevista do C20: pontuada e classificatória, logo depois da Prova (167).

    **Depois da Prova na ordem, e no lugar dos Títulos.** É a Prova consolidada que fecha a lista da
    Entrevista — quem passou nela participa, pela exigência de habilitação da anterior —, e a
    agenda é de quem participa. Os Títulos saem do Edital deste cenário porque, entre as duas, a
    progressão poria a Entrevista atrás de uma Etapa sem Resultado, e a lista ficaria aberta.

    **Sem eliminar**, e sem nota mínima: o exercício é marcar horário, e não o critério da nota. O
    marco a soma à Prova, como um Edital do Ifes soma a entrevista à prova de desempenho.
    """
    return {
        "id": ETAPA_ENTREVISTA,
        "name": NOME_DA_ENTREVISTA,
        "order": 2,
        "weight": Decimal("1.0000"),
        "eliminatory": False,
        "classificatory": True,
        "minimumScore": None,
        "scheduleEventId": EVENTO_ENTREVISTA,
    }


def evento_da_entrevista(inicio, fim):
    return {
        "id": EVENTO_ENTREVISTA,
        "type": NOME_DA_ENTREVISTA,
        "description": (
            "Entrevista com a comissão, em horário individual divulgado na agenda da Etapa."
        ),
        "startAt": inicio,
        "endAt": fim,
        # Provisório: `elaborar(ordem_cronologica=True)` renumera o cronograma inteiro pela data.
        "order": 9,
        "isRegistrationPeriod": False,
    }


# O Evento do atendimento do C24 (217): fora do molde, em posição que nenhuma outra peça usa.
EVENTO_ATENDIMENTO = do_molde("ca")
LOCAL_DO_ATENDIMENTO = "Secretaria Acadêmica (treinamento), das 8h às 12h"


def evento_do_atendimento(inicio, fim):
    """O período em que se entregam os documentos, com o local: o que a página da pessoa diz."""
    return {
        "id": EVENTO_ATENDIMENTO,
        "type": "MATRICULA",
        "description": "Período para entrega de documentos",
        "startAt": inicio,
        "endAt": fim,
        "order": 9,
        "isRegistrationPeriod": False,
        "location": LOCAL_DO_ATENDIMENTO,
    }


def que_atendem(perfis, forma, *, evento=None):
    """Os Perfis com a resposta de como a pessoa convocada atende (217)."""
    return [
        {**perfil, "callAttendance": forma, "callAttendanceEventId": evento} for perfil in perfis
    ]


def que_convocam_por_publicacao(perfis):
    """Os Perfis do C26: convocados pela página do GPS, com a orientação dita no ato (214, 217)."""
    return [
        {**perfil, "callForm": FORMA_POR_PUBLICACAO}
        for perfil in que_atendem(perfis, A_COMISSAO_DIZ)
    ]


def perfil_de_notas(*, vagas=4, janela="declarada"):
    """O Perfil docente do `seed_demo`, com desempate declarado e quatro vagas.

    **O desempate é pela nota da prova**, que é o critério que não pede fato declarado do candidato.
    É ele que torna o empate dos totais um exercício: dois candidatos com a mesma soma e provas
    diferentes se separam, e dois com tudo igual permanecem empatados (o empate residual).
    """
    perfil = copy.deepcopy(molde.perfis(MOLDE, janela_recursal=janela)[0])
    perfil["immediateVacancies"] = vagas
    for linha in perfil["vacancyTable"]:
        linha["immediateVacancies"] = vagas - 1 if linha["modalityId"] is None else 1
    marco = perfil["classificationMilestones"][0]
    marco["tiebreakers"] = [
        {
            "id": do_molde("a9"),
            "order": 1,
            "type": "MAIOR_PONTUACAO_NA_ETAPA",
            "parameters": {"stageId": ETAPA_PROVA},
            "whenMissing": "ULTIMO_NO_CRITERIO",
        }
    ]
    marco["cutRule"]["targetCount"] = vagas
    marco["cutRule"]["surplusCount"] = 2
    return [perfil]


def perfil_de_sorteio(*, vagas=4):
    """O Perfil do sorteio do `seed_demo`, **com a cota PPP** e menos vagas que inscritos (FR-4656).

    **Menos vagas que inscritos** é o que torna o sorteio um exercício: com as quarenta vagas do
    molde, todo inscrito estaria classificado e a ordem não decidiria nada.

    **A cota é a do setor, e não a do molde.** O `seed_demo` declara a PPP só para apontar a
    autodeclaração e congela uma relação só; o certame real sorteia a ampla concorrência com todos
    os inscritos e, em seguida, a reserva com quem a declarou (021, D-006). A comprovação da cota é
    analisada depois do sorteio, na convocação — por isso a modalidade se declara na inscrição sem
    anexo, e o documento é do momento da convocação (`documentos_de_sorteio`). O quadro reparte as
    vagas como o do Perfil de notas: uma reservada, as outras na linha geral.
    """
    perfil = copy.deepcopy(molde.perfil_de_sorteio(MOLDE)[0])
    perfil["immediateVacancies"] = vagas
    for linha in perfil["vacancyTable"]:
        linha["immediateVacancies"] = vagas - 1 if linha["modalityId"] is None else 1
    perfil["classificationMilestones"][0]["cutRule"]["targetCount"] = vagas
    return [perfil]


def documentos_de_notas():
    """A identificação na inscrição; diploma, residência e autodeclaração na convocação (115).

    A autodeclaração é só da modalidade reservada: para quem concorre na ampla, o item da
    convocação nasce **não se aplica** — o caso da `131` que a conferência precisa mostrar.
    """
    return [
        {
            "id": DOC_IDENTIFICACAO,
            "key": "identificacao",
            "name": "Documento de identificação com foto",
            "instructions": "Frente e verso em arquivo único.",
            "required": True,
            "order": 1,
        },
        {
            "id": DOC_DIPLOMA,
            "key": "diploma",
            "name": "Diploma de graduação",
            "instructions": "Diploma ou certidão de conclusão, com histórico.",
            "required": True,
            "order": 2,
            "moment": "AT_CALL",
            "profileId": PERFIL,
        },
        {
            "id": DOC_RESIDENCIA,
            "key": "residencia",
            "name": "Comprovante de residência",
            "instructions": "Emitido nos últimos três meses.",
            "required": True,
            "order": 3,
            "moment": "AT_CALL",
        },
        {
            "id": DOC_AUTODECLARACAO,
            "key": "autodeclaracao",
            "name": "Autodeclaração étnico-racial",
            "instructions": "Conforme o modelo do Anexo do Edital.",
            "required": True,
            "order": 4,
            "moment": "AT_CALL",
            "modalityId": RESERVADA,
        },
    ]


def documentos_da_formalizacao():
    """Só a identificação, na inscrição — nenhum documento na convocação (D-010).

    O aceite com obrigatório da convocação exige a conferência *conforme*, que exige a abertura do
    arquivo pela tela, e o gerador não a fabrica (D-007). Sem documento na convocação, o aceite
    passa sem conferência e a pessoa nasce apta; o que vai ao setor é a identificação, que a `117`
    leva sem conferência por ser da inscrição.
    """
    identificacao, *_ = documentos_de_notas()
    return [identificacao]


def documentos_do_requerimento():
    """A identificação na inscrição e, na convocação, um documento **condicional** (225).

    A condição é o que permite um aceite de verdade sem fabricar abertura de arquivo (D-007): a quem
    ela não alcança, a comissão registra "não se aplica" sem arquivo nenhum a abrir (131).
    """
    identificacao, *_ = documentos_de_notas()
    return [
        identificacao,
        {
            "id": DOC_QUITACAO_MILITAR,
            "key": "quitacao-militar",
            "name": "Comprovante de quitação com o serviço militar",
            "instructions": "Frente e verso em arquivo único.",
            "required": True,
            "order": 2,
            "moment": "AT_CALL",
            "requiredWhen": "para pessoas do sexo masculino de 18 a 45 anos",
        },
    ]


DECLARACAO_DO_REQUERIMENTO = (
    "Declaro, sob as penas da lei, que as informações prestadas neste requerimento são "
    f"verdadeiras. {MARCA}."
)


def declaracao_ficticia(sexo):
    """O que a pessoa fictícia declara no Requerimento: só o que o envio exige, e o que se denuncia.

    O documento e o CEP são zeros, e os nomes dizem que são de treinamento (FR-4632).
    """
    from processo_seletivo.requerimentos.domain import nomes

    return {
        "data_de_nascimento": NASCIMENTO_DE_TREINO.isoformat(),
        "municipio_natal": "Vitória",
        "uf_natal": "ES",
        "nacionalidade": nomes.BRASIL,
        "sexo": sexo,
        "cor_raca": nomes.COR_NAO_DECLARADA,
        "estado_civil": nomes.SOLTEIRO,
        "nome_da_mae": "Mãe Treinamento",
        "rg": "0000000",
        "rg_orgao_emissor": "Treinamento",
        "rg_expedido_em": "2015-06-01",
        "telefone_celular": "(27) 99999-0000",
        "renda_por_pessoa_faixa": nomes.RENDA_NAO_DECLARADA,
        "cep": "00000000",
        "logradouro": "Rua do Treinamento",
        "numero": "0",
        "bairro": "Bairro Fictício",
        "municipio": "Vitória",
        "uf": "ES",
    }


def documentos_de_sorteio():
    """A identificação na inscrição e a autodeclaração da cota **na convocação**.

    A comprovação da modalidade reservada é analisada depois do sorteio, quando o cotista é
    convocado: pedir o anexo na inscrição anteciparia uma análise que o setor não faz ali.
    """
    identificacao, _diploma, _residencia, autodeclaracao = documentos_de_notas()
    return [identificacao, autodeclaracao]


def metodo_do_sorteio(concurso):
    """O método do `seed_demo`, com a **Fonte de demonstração** e um concurso próprio da rodada.

    **A fonte é a de demonstração, e não a Loteria Federal** (134, D-004). A extração da Caixa é
    fato futuro e público: um cenário que dependesse dela faria o operador esperar o sábado — o
    que o pedido proíbe — ou citaria um concurso já realizado, que a conferência da `116` acusa e
    que tornaria o resultado conhecido antes do congelamento. A fonte de demonstração existe para
    isto (046, `FR-757`): o nome dela é publicado no Edital, no manifesto e no comprovante, ela só
    existe onde `SORTEIO_FONTE_DE_DEMONSTRACAO` a liga, e produção recusa subir com a chave.

    **O concurso é da rodada**: a ocorrência é única por fonte e referência no acervo inteiro, e
    duas rodadas que citassem o mesmo número partilhariam a observação — a segunda recusaria.
    """
    metodo = molde.metodo_comum_do_edital(MOLDE)
    metodo["occurrence"] = concurso
    metodo["derivation"] = (
        f"Concurso {concurso} da fonte de demonstração (cenário de treinamento, sem valor legal)."
    )
    return metodo


# ---------------------------------------------------------------------------------------------
# A montagem
# ---------------------------------------------------------------------------------------------


def como_atende(perfil, documentos):
    pede = any(
        documento.get("moment") == "AT_CALL" and documento.get("profileId") in (None, perfil["id"])
        for documento in documentos
    )
    return ATENDE_PELO_GPS if pede else NADA_A_FAZER


def ator(subject, unidade, *extras):
    """O ator do gerador na unidade, com as permissões do papel dele e as `extras` do passo."""
    return Actor(subject, unidade, frozenset(_PERMISSOES[subject]) | frozenset(extras))


def numero_do_edital(codigo, rodada):
    """O número do Edital: `SIM07`, e `SIM07R2` a partir da segunda rodada."""
    base = f"SIM{codigo[1:]}"
    return base if rodada == 1 else f"{base}R{rodada}"


def codigo_do_processo(codigo, rodada):
    base = f"SIM-TREINAMENTO-{int(codigo[1:]):03d}"
    return base if rodada == 1 else f"{base}-R{rodada}"


def ano_local(instante=None):
    """O ano do Edital é o do calendário de Brasília, e não o do UTC.

    Na noite de 31/12, depois das 21h, o UTC já está no ano seguinte: o Edital nascia datado de um
    ano em que ainda não se está.
    """
    return timezone.localtime(instante or timezone.now(), ZONA).year


@dataclass
class Montagem:
    """Uma rodada de um cenário em construção: os identificadores dela e o que já foi criado."""

    codigo: str
    rodada: int
    unidade: str
    autoridade_id: str
    titulo: str
    saida: object = None
    agora: object = None
    registros: dict = field(default_factory=dict)
    pessoas: list = field(default_factory=list)
    # A publicação que `divulgar` acabou de gravar. **Nula numa montagem retomada** (`retomar`, na
    # suíte), que não divulgou nada no próprio objeto: `recorrer` a relê do banco nesse caso.
    resultado_divulgado: object = None

    def __post_init__(self):
        self.agora = self.agora or timezone.now()
        self.correlacao = f"treinamento-{ids.etiqueta(self.unidade)}-{self.codigo}-r{self.rodada}"

    # -- identidade e atores --------------------------------------------------------------

    def id(self, molde_ou_posicao):
        posicao = molde_ou_posicao[-2:] if len(molde_ou_posicao) == 36 else molde_ou_posicao
        return ids.identificador(self.unidade, self.codigo, self.rodada, posicao)

    def ator(self, subject, *extras):
        return ator(subject, self.unidade, *extras)

    def chave(self, passo):
        """A chave de idempotência do passo: única por rodada, entre 16 e 128 caracteres."""
        return f"{self.correlacao}-{passo}"[:128]

    def remapear(self, valor):
        return ids.remapear(valor, self.unidade, self.codigo, self.rodada)

    def anotar(self, especie, *valores):
        self.registros.setdefault(especie, []).extend(str(valor) for valor in valores)

    def dizer(self, texto):
        if self.saida is not None:
            self.saida.write(f"  {texto}")

    @property
    def numero(self):
        return numero_do_edital(self.codigo, self.rodada)

    @property
    def codigo_do_processo(self):
        return codigo_do_processo(self.codigo, self.rodada)

    @property
    def ano(self):
        return ano_local(self.agora)

    # -- Processo e Edital ----------------------------------------------------------------

    def criar(self):
        from processo_seletivo.processos.application.commands import (
            create_process_with_first_edital,
        )
        from processo_seletivo.processos.models import Edital

        rotulo = f"{self.codigo_do_processo} — {self.titulo} (FICTÍCIO)"
        self.dizer(f"Criando o Processo {self.codigo_do_processo}…")
        processo, _ = create_process_with_first_edital(
            actor=self.ator(GESTAO),
            data={
                "institutionalCode": self.codigo_do_processo,
                "title": rotulo[:255],
                "firstEdital": {
                    "number": self.numero,
                    "year": self.ano,
                    "contactEmail": "selecao@exemplo.test",
                    "title": f"Edital {self.numero}/{self.ano} — {self.titulo} (treinamento)",
                    "description": (
                        f"{MARCA}. Edital fictício do cenário {self.codigo}, criado pelo gerador "
                        "de cenários de treinamento para exercício da equipe de seleção."
                    ),
                },
            },
            idempotency_key=self.chave("processo"),
            correlation_id=self.correlacao,
        )
        edital = Edital.objects.get(processo=processo)
        self.processo, self.edital = processo, edital
        self.anotar("processo", processo.id)
        self.anotar("edital", edital.id)
        return edital

    def elaborar(
        self,
        *,
        perfis,
        inicio,
        duracao_dias,
        documentos,
        metodo=None,
        etapas=None,
        etapas_a_mais=(),
        eventos_a_mais=(),
        ordem_cronologica=False,
        requerimento_na_convocacao=False,
        publica_no_gps=False,
    ):
        """Grava o rascunho: os moldes remapeados, com o período de inscrições pedido.

        `inicio` e `duracao_dias` são o período de inscrições; os demais eventos do molde se
        deslocam junto, para que a sequência do cronograma continue coerente. `etapas_a_mais` e
        `eventos_a_mais` são peças de fora do molde, em identificadores do molde (o C18, 171).

        `ordem_cronologica` renumera o cronograma pela data de início (o C20, 167): o Evento de fora
        do molde que cai entre dois do molde apareceria depois do "Resultado final", porque o
        cronograma se lê pela ordem, e a ordem não se repete.

        `requerimento_na_convocacao` pede o Requerimento de Matrícula a quem for convocado (029), e
        `publica_no_gps` declara a página do GPS como o lugar da convocação (217) — os dois do C26.
        """
        from processo_seletivo.editais.application.draft import replace_draft
        from processo_seletivo.editais.application.requerimento import (
            atualizar_requerimento_de_matricula,
        )
        from processo_seletivo.requerimentos.domain.nomes import NA_CONVOCACAO

        calendario = molde.cronograma(inicio, MOLDE)
        calendario[0]["endAt"] = inicio + timedelta(days=duracao_dias)
        eventos = [*calendario, *eventos_a_mais]
        if ordem_cronologica:
            eventos = [
                {**evento, "order": ordem}
                for ordem, evento in enumerate(sorted(eventos, key=lambda e: e["startAt"]), 1)
            ]
        argumentos = {
            "profiles": self.remapear(
                [
                    # Cada Edital de treinamento diz como a pessoa convocada atende (217): pelo
                    # portal, quando a convocação pede documento, e nada a fazer, quando não pede.
                    {"callAttendance": como_atende(perfil, documentos), **perfil}
                    for perfil in perfis
                ]
            ),
            "schedule": self.remapear(eventos),
            "stages": self.remapear([*self._etapas(etapas), *etapas_a_mais]),
            "document_requirements": self.remapear(documentos),
        }
        if metodo is not None:
            argumentos["draw_method"] = self.remapear(metodo)
        if publica_no_gps:
            argumentos["call_venue"] = {"callVenue": LUGAR_GPS}
        replace_draft(
            actor=self.ator(ELABORACAO),
            edital_id=self.edital.id,
            expected_revision=self.edital.revision,
            correlation_id=self.correlacao,
            **argumentos,
        )
        self.edital.refresh_from_db()
        if requerimento_na_convocacao:
            self.edital = atualizar_requerimento_de_matricula(
                actor=self.ator(ELABORACAO),
                edital_id=self.edital.id,
                expected_revision=self.edital.revision,
                momento=NA_CONVOCACAO,
                declaracao=DECLARACAO_DO_REQUERIMENTO,
                correlation_id=self.correlacao,
            )

    @staticmethod
    def _etapas(escolhidas):
        """As Etapas do molde: todas, ou só as `escolhidas` (identificadores do molde).

        O Edital de sorteio fica só com a Etapa que o marco enumera: as outras duas do molde
        apareciam como providência de distribuição e como alerta de avaliador na supervisão, ruído
        que confundia o exercício do sorteio (visto no navegador, no C07).
        """
        todas = molde.etapas(MOLDE)
        if escolhidas is None:
            return todas
        return [etapa for etapa in todas if etapa["id"] in escolhidas]

    def publicar(self):
        from processo_seletivo.publicacoes.application.publish_edital import (
            homologate_edital,
            publish_edital,
            submit_edital,
        )

        self.dizer("Submetendo, homologando e publicando o Edital…")
        edital, _, _ = submit_edital(
            actor=self.ator(ELABORACAO),
            edital_id=self.edital.id,
            expected_revision=self.edital.revision,
            idempotency_key=self.chave("submeter"),
            correlation_id=self.correlacao,
        )
        edital, _ = homologate_edital(
            actor=self.ator(HOMOLOGACAO),
            edital_id=edital.id,
            expected_revision=edital.revision,
            reason=f"Conferido para treinamento. {MARCA}.",
            idempotency_key=self.chave("homologar"),
            correlation_id=self.correlacao,
        )
        publish_edital(
            actor=self.ator(PUBLICACAO),
            edital_id=edital.id,
            expected_revision=edital.revision,
            autoridade_id=self.autoridade_id,
            reason=f"Publicação de Edital de treinamento. {MARCA}.",
            idempotency_key=self.chave("publicar"),
            correlation_id=self.correlacao,
        )
        self.edital.refresh_from_db()

    def retificar(self, mudancas, justificativa, passo):
        from processo_seletivo.publicacoes.application.retificacoes import (
            create_retification,
            publish_retification,
            transition_retification,
        )
        from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada

        base = VersaoConsolidada.objects.filter(edital=self.edital).latest("materialized_at")
        retificacao, _ = create_retification(
            actor=self.ator(ELABORACAO),
            edital_id=self.edital.id,
            data={
                "baseSnapshotId": base.id,
                "justification": f"{justificativa} {MARCA}.",
                "changes": mudancas,
            },
            idempotency_key=self.chave(f"{passo}-elaborar"),
            correlation_id=self.correlacao,
        )
        for acao, quem in (("submeter", ELABORACAO), ("homologar", HOMOLOGACAO)):
            retificacao, _ = transition_retification(
                actor=self.ator(quem),
                retificacao_id=retificacao.id,
                expected_revision=retificacao.revision,
                action=acao,
                reason="Conferido para treinamento.",
                idempotency_key=self.chave(f"{passo}-{acao}"),
                correlation_id=self.correlacao,
            )
        publish_retification(
            actor=self.ator(PUBLICACAO),
            retificacao_id=retificacao.id,
            expected_revision=retificacao.revision,
            autoridade_id=self.autoridade_id,
            idempotency_key=self.chave(f"{passo}-publicar"),
            correlation_id=self.correlacao,
        )
        self.anotar("retificacao", retificacao.id)
        self.edital.refresh_from_db()

    def encerrar_inscricoes(self, encerramento):
        """O prazo encerrado por Retificação, como no `seed_demo` (`028`, FR-355).

        Publicar com o prazo já vencido é recusado — um certame que ninguém pode disputar —, e o
        ato que existe para encurtar o prazo é a Retificação.
        """
        self.dizer("Encerrando as inscrições por Retificação…")
        self.retificar(
            [
                {
                    "targetPath": f"/schedule/id={self.id(EVENTO_INSCRICOES)}/endAt",
                    "operation": "REPLACE",
                    "newValue": encerramento.isoformat(),
                }
            ],
            "Encerramento do prazo de inscrições do cenário de treinamento.",
            "encerrar",
        )

    # -- Candidatos --------------------------------------------------------------------------

    def dar_acesso(self, pessoa):
        """Identidade e e-mail verificado da pessoa fictícia, como em `seed_demo._dar_acesso`."""
        from processo_seletivo.identidade.domain.enderecos import canonizar
        from processo_seletivo.identidade.models import CandidateEmail, CandidateIdentity

        identidade, _ = CandidateIdentity.objects.get_or_create(
            subject=pessoa["subject"],
            defaults={
                "nome_civil": pessoa["nome"],
                "cpf_normalizado": pessoa["cpf"].replace(".", "").replace("-", ""),
                "data_nascimento": NASCIMENTO_DE_TREINO,
                "created_at": self.agora,
            },
        )
        if identidade.data_nascimento is None:
            # A pessoa de treino que já existia antes da `180` fica sem data pelo `get_or_create`, e
            # o envio por roteiro congelaria na inscrição uma data que o cadastro não tem.
            CandidateIdentity.objects.filter(pk=identidade.pk).update(
                data_nascimento=NASCIMENTO_DE_TREINO
            )
        CandidateEmail.objects.get_or_create(
            email_canonico=canonizar(pessoa["email"]),
            defaults={
                "identidade": identidade,
                "email_como_informado": pessoa["email"],
                "principal": True,
                "verified_at": self.agora,
                "created_at": self.agora,
            },
        )
        self.anotar("identidade_do_candidato", identidade.pk)

    def identidade(self, pessoa):
        from processo_seletivo.portal.identidade import IdentidadeDoCandidato

        return IdentidadeDoCandidato(
            pessoa["subject"], pessoa["nome"], pessoa["cpf"], pessoa["email"], NASCIMENTO_DE_TREINO
        )

    def inscrever(self, quantidade, *, reservada=()):
        """Inscrições **enviadas** pelo caminho do portal: abrir, escolher, anexar, enviar.

        `reservada` são as ordens (1, 2, …) de quem concorre na modalidade reservada; as demais
        concorrem na ampla. Precisa rodar com o período aberto — é a regra do envio.
        """
        from processo_seletivo.inscricoes.application.rascunho import (
            abrir_inscricao,
            anexar_documento,
            gravar_dados,
        )
        from processo_seletivo.inscricoes.application.submissao import enviar_inscricao

        self.dizer(f"Enviando {quantidade} inscrições fictícias pelo caminho do portal…")
        inscricoes = []
        inicio = len(self.pessoas)
        for ordem in range(inicio + 1, inicio + quantidade + 1):
            pessoa = ids.pessoa(self.unidade, self.codigo, self.rodada, ordem)
            self.pessoas.append(pessoa)
            self.dar_acesso(pessoa)
            identidade = self.identidade(pessoa)
            inscricao = abrir_inscricao(
                identidade=identidade,
                edital_id=self.edital.id,
                profile_id=self.id(PERFIL),
                correlation_id=self.correlacao,
            )
            modalidade = self.id(RESERVADA if ordem in reservada else AMPLA)
            inscricao = gravar_dados(
                identidade=identidade,
                inscricao=inscricao,
                # O telefone é exigido no envio desde a `206`. Fictício, e um por pessoa: o cenário
                # mostra à equipe a tela que ela vai encontrar, com o número no detalhe.
                dados={"modality_id": modalidade, "telefone": f"(27) 99999-{ordem:04d}"},
                correlation_id=self.correlacao,
            )
            anexar_documento(
                identidade=identidade,
                inscricao=inscricao,
                requirement_id=self.id(DOC_IDENTIFICACAO),
                arquivo=arquivo_ficticio(
                    f"Identificacao de {pessoa['nome']}", "identificacao-ficticia.pdf"
                ),
                correlation_id=self.correlacao,
            )
            inscricao = enviar_inscricao(
                identidade=identidade,
                inscricao=inscricao,
                declaracoes={"veracidade": True, "ciencia": True},
                idempotency_key=self.chave(f"inscricao-{ordem:02d}"),
                correlation_id=self.correlacao,
            )
            self.anotar("inscricao", inscricao.id)
            inscricoes.append(inscricao)
        return inscricoes

    # -- Comissão e avaliação -------------------------------------------------------------

    def constituir_comissao(self, *, alocar_em=()):
        """Presidência e dois avaliadores, alocados nas Etapas pedidas (019, 018 FR-068).

        Dois avaliadores pela razão do `seed_demo`: a reavaliação determinada por recurso exige
        avaliador diverso do que concluiu a original.
        """
        from processo_seletivo.comissoes.application.alocacao import alocar
        from processo_seletivo.comissoes.application.comissao import adicionar_membro
        from processo_seletivo.comissoes.domain.funcoes import Funcao

        self.dizer("Constituindo a comissão…")
        gestor = self.ator(GESTAO)
        self.membros = {}
        for indice, (subject, funcao) in enumerate(
            (
                (PRESIDENCIA, Funcao.PRESIDENTE),
                (AVALIACAO_1, Funcao.MEMBRO),
                (AVALIACAO_2, Funcao.MEMBRO),
            )
        ):
            membro, _ = adicionar_membro(
                actor=gestor,
                processo_id=self.processo.id,
                identity_subject=subject,
                funcao=funcao,
                idempotency_key=self.chave(f"membro-{indice}"),
                correlation_id=self.correlacao,
            )
            self.membros[subject] = membro
            self.anotar("membro", membro.id)
        for etapa in alocar_em:
            for subject in (AVALIACAO_1, AVALIACAO_2):
                alocar(
                    actor=gestor,
                    processo_id=self.processo.id,
                    membro_id=self.membros[subject].id,
                    edital_id=self.edital.id,
                    etapa_id=self.id(etapa),
                    # O subject inteiro, pela razão da alocação à conferência: com só o último
                    # caractere, um avaliador novo terminado em "1" ou "2" reusaria a chave de
                    # quem já está aqui, com outro membro — e a carga inteira seria recusada.
                    idempotency_key=self.chave(f"alocar-{etapa[-2:]}-{subject}"),
                    correlation_id=self.correlacao,
                )

    def alocar_a_conferencia(self, subject):
        """Aloca um membro à conferência dos documentos da convocação, em todos os Perfis (115).

        **Pela porta de quem gere a comissão**, como a alocação à Etapa. O membro alocado só
        confere: o desfecho continua da presidência (D-010 da `115`).
        """
        from processo_seletivo.comissoes.application.alocacao import alocar_a_conferencia

        alocacao, _ = alocar_a_conferencia(
            actor=self.ator(GESTAO),
            processo_id=self.processo.id,
            membro_id=self.membros[subject].id,
            edital_id=self.edital.id,
            # **O subject inteiro**: com só o último caractere, `treino.avaliacao2` e qualquer outro
            # terminado em "2" partilhavam a chave com membros diferentes, e a segunda alocação
            # era recusada como `idempotency_conflict` — desfazendo o cenário inteiro.
            idempotency_key=self.chave(f"conferencia-{subject}"),
            correlation_id=self.correlacao,
        )
        self.anotar("alocacao_a_conferencia", alocacao.id)
        return alocacao

    def distribuir(self, etapa, inscricoes, avaliador=AVALIACAO_1, *, avaliadores=None):
        """`avaliadores` dá a cada inscrição um parecer de cada um (a Etapa colegiada, 171)."""
        from processo_seletivo.avaliacoes.application.distribuicao import distribuir

        quem = avaliadores or (avaliador,)
        distribuir(
            actor=self.ator(GESTAO),
            processo_id=self.processo.id,
            edital_id=self.edital.id,
            etapa_id=self.id(etapa),
            membro_ids=[self.membros[subject].id for subject in quem],
            inscricao_ids=[item.id for item in inscricoes],
            idempotency_key=self.chave(f"lote-{etapa[-2:]}"),
            correlation_id=self.correlacao,
        )

    def avaliar(self, etapa, notas, *, consolidar=True):
        """Distribui, conclui e consolida uma Etapa. `notas` é {inscrição: pontuação ou sentido}.

        Pontuação é `Decimal`; nas Etapas decisórias, a chave vale `"FAVORAVEL"` ou
        `"DESFAVORAVEL"`, e não há nota.
        """
        from processo_seletivo.avaliacoes.application.avaliacao import concluir
        from processo_seletivo.publicacoes.application.selectors import effective_version
        from processo_seletivo.resultados.application.consolidacao import (
            consolidar as consolidar_etapa,
        )

        inscricoes = list(notas)
        self.distribuir(etapa, inscricoes)
        versao = effective_version(edital_id=self.edital.id)
        quem = self.ator(AVALIACAO_1)
        for inscricao, valor in notas.items():
            decisoria = isinstance(valor, str)
            concluir(
                ator=quem,
                edital=self.edital,
                etapa_id=self.id(etapa),
                inscricao_id=inscricao.id,
                pontuacao=None if decisoria else valor,
                parecer=f"Avaliação de treinamento. {MARCA}.",
                expected_revision=1,
                versao_reconhecida=versao.id,
                correlation_id=self.correlacao,
                **({"sentido": valor} if decisoria else {}),
            )
        if consolidar:
            consolidar_etapa(
                actor=self.ator(PRESIDENCIA),
                processo_id=self.processo.id,
                edital_id=self.edital.id,
                etapa_id=self.id(etapa),
                inscricao_ids=[item.id for item in inscricoes],
                idempotency_key=self.chave(f"consolidar-{etapa[-2:]}"),
                correlation_id=self.correlacao,
            )

    def deliberar(self, etapa, sentidos):
        """A Etapa colegiada, de ponta a ponta: dois pareceres por inscrição e a consolidação.

        `sentidos` é `{inscrição: "FAVORAVEL" ou "DESFAVORAVEL"}`, e os dois avaliadores dão o mesmo
        sentido — a unanimidade da regra decide sem empate a desfazer (165).
        """
        from processo_seletivo.avaliacoes.application.avaliacao import concluir
        from processo_seletivo.publicacoes.application.selectors import effective_version
        from processo_seletivo.resultados.application.consolidacao import consolidar

        inscricoes = list(sentidos)
        self.distribuir(etapa, inscricoes, avaliadores=(AVALIACAO_1, AVALIACAO_2))
        versao = effective_version(edital_id=self.edital.id)
        for inscricao, sentido in sentidos.items():
            for avaliador in (AVALIACAO_1, AVALIACAO_2):
                concluir(
                    ator=self.ator(avaliador),
                    edital=self.edital,
                    etapa_id=self.id(etapa),
                    inscricao_id=inscricao.id,
                    pontuacao=None,
                    sentido=sentido,
                    parecer=f"Parecer de treinamento. {MARCA}.",
                    expected_revision=1,
                    versao_reconhecida=versao.id,
                    correlation_id=self.correlacao,
                )
        consolidar(
            actor=self.ator(PRESIDENCIA),
            processo_id=self.processo.id,
            edital_id=self.edital.id,
            etapa_id=self.id(etapa),
            inscricao_ids=[item.id for item in inscricoes],
            idempotency_key=self.chave(f"consolidar-{etapa[-2:]}"),
            correlation_id=self.correlacao,
        )

    def publicar_agenda(self, etapa, dia, janelas):
        """Configura, preenche pelo automático, confere e publica a agenda da Etapa (167).

        Pela presidência, pelas mesmas funções das telas, e com a autoridade da carga — já usada
        pela publicação do Edital, de modo que nenhum cadastro se congela por causa dela (FR-1121).
        A agenda publicada é a convocação que a publicação própria do resultado cita (185).
        """
        from processo_seletivo.agendamento.application import conferir, configurar, montar, publicar
        from processo_seletivo.agendamento.domain.horarios import Banca, Configuracao
        from processo_seletivo.agendamento.domain.nomes import PRESENCIAL

        self.dizer("Configurando, montando e publicando a agenda da Etapa…")
        quem, etapa_id = self.ator(PRESIDENCIA), self.id(etapa)
        configurar.salvar(
            actor=quem,
            edital=self.edital,
            etapa_id=etapa_id,
            configuracao=Configuracao(
                PRESENCIAL,
                20,
                10,
                ((dia, tuple(janelas)),),
                (Banca("banca-1", "Banca 1", "Sala de reuniões do campus (treinamento)", 1),),
                f"Traga um documento com foto. {MARCA}.",
            ),
            correlation_id=self.correlacao,
        )
        previa = montar.previa_do_preenchimento(actor=quem, edital=self.edital, etapa_id=etapa_id)
        montar.aplicar_preenchimento(
            actor=quem,
            edital=self.edital,
            etapa_id=etapa_id,
            assinatura=previa.assinatura,
            correlation_id=self.correlacao,
        )
        conferencia = conferir.conferencia(actor=quem, edital=self.edital, etapa_id=etapa_id)
        ato = publicar.publicar(
            actor=quem,
            edital=self.edital,
            etapa_id=etapa_id,
            assinatura=conferencia.assinatura,
            autoridade_id=self.autoridade_id,
            veiculo="GPS",
            declaracao="item do Edital que prevê a verificação (treinamento)",
            idempotency_key=self.chave(f"agenda-{etapa[-2:]}"),
            correlation_id=self.correlacao,
        )
        self.anotar("ato_da_agenda", ato.id)
        return ato

    def publicar_resultado_da_etapa(self, etapa, natureza="PRELIMINAR"):
        """A publicação própria do resultado da Etapa, pelo Publicador (185, FR-8703)."""
        from processo_seletivo.divulgacao.application import etapas as publicacao_da_etapa

        self.dizer(f"Publicando o resultado {natureza.lower()} da Etapa…")
        etapa_id = self.id(etapa)
        previa = publicacao_da_etapa.preparar(self.edital, etapa_id, natureza, agora=timezone.now())
        ato = publicacao_da_etapa.publicar(
            actor=self.ator(PUBLICACAO),
            edital_id=self.edital.id,
            etapa_id=etapa_id,
            natureza=natureza,
            autoridade=self.autoridade_id,
            assinatura=previa.assinatura,
            chave=self.chave(f"etapa-{etapa[-2:]}-{natureza.lower()}"),
        )
        self.anotar("publicacao_da_etapa", ato.id)
        return ato

    # -- Ordem, resultado, corte, apuração e convocação ------------------------------------

    def emitir_ordem(self, lista=None, quem=PRESIDENCIA):
        from processo_seletivo.classificacao.application.calculo import calcular_ordem
        from processo_seletivo.classificacao.application.emissao import (
            assinatura_da_proposta,
            emitir_ordem,
        )
        from processo_seletivo.classificacao.models import AtoDeOrdenacao

        lista_id = self.id(lista) if lista else None
        self.dizer("Emitindo a ordem classificatória…")
        proposta = calcular_ordem(
            edital=self.edital,
            perfil_id=self.id(PERFIL),
            marco_id=self.id(MARCO),
            lista_id=lista_id,
        )
        emitir_ordem(
            actor=self.ator(quem),
            processo_id=self.processo.id,
            edital_id=self.edital.id,
            perfil_id=self.id(PERFIL),
            marco_id=self.id(MARCO),
            lista_id=lista_id,
            idempotency_key=self.chave(f"ordem-{lista[-2:] if lista else 'ampla'}"),
            correlation_id=self.correlacao,
            confirmacao_do_calculo=assinatura_da_proposta(proposta, ato_vigente=None),
        )
        ato = AtoDeOrdenacao.objects.get(
            edital=self.edital, marco_id=self.id(MARCO), lista_id=lista_id, sucessores__isnull=True
        )
        self.anotar("ato_de_ordenacao", ato.id)
        return ato

    def divulgar(self, ato, natureza="PRELIMINAR"):
        """Divulga o ato; a declaração de encerramento do prazo deixou de existir (209)."""
        from processo_seletivo.divulgacao.application.publicar import (
            assinatura_da_previa,
            publicar_resultado,
        )
        from processo_seletivo.divulgacao.domain.conteudo import compor

        self.dizer(f"Divulgando o resultado {natureza.lower()}…")
        publicacao = publicar_resultado(
            actor=self.ator(PUBLICACAO),
            processo_id=self.processo.id,
            edital_id=self.edital.id,
            marco_id=self.id(MARCO),
            ato_id=ato.id,
            natureza=natureza,
            autoridade=self.autoridade_id,
            confirmacao_da_previa=assinatura_da_previa(
                ato=ato, publicacao_anterior=None, projecao=compor(ato)
            ),
            idempotency_key=self.chave(f"divulgar-{natureza.lower()}"),
            correlation_id=self.correlacao,
        )
        self.anotar("publicacao_de_resultado", publicacao.id)
        self.resultado_divulgado = publicacao
        return publicacao

    def cortar(self):
        """A faixa vem antes da análise que ela alimenta: a Etapa só recebe quem o corte alcançou
        (014, FR-214)."""
        from processo_seletivo.classificacao.application.corte import calcular_corte
        from processo_seletivo.classificacao.application.emissao_do_corte import (
            assinatura_da_proposta,
            emitir_corte,
        )

        self.dizer("Emitindo a faixa de corte…")
        presidencia = self.ator(PRESIDENCIA)
        emitir_corte(
            actor=presidencia,
            processo_id=self.processo.id,
            edital_id=self.edital.id,
            perfil_id=self.id(PERFIL),
            marco_id=self.id(MARCO),
            idempotency_key=self.chave("corte"),
            correlation_id=self.correlacao,
            confirmacao_do_calculo=assinatura_da_proposta(
                calcular_corte(
                    edital=self.edital, perfil_id=self.id(PERFIL), marco_id=self.id(MARCO)
                )
            ),
        )

    def participantes(self, etapa):
        """As identidades de quem a Etapa recebe agora."""
        from processo_seletivo.resultados.application.prontidao import participacao

        return participacao(edital=self.edital, etapa_id=self.id(etapa))[0]

    def apurar(self):
        from processo_seletivo.ocupacao.application.emissao import emitir_apuracao

        self.dizer("Apurando a ocupação…")
        emitir_apuracao(
            actor=self.ator(PRESIDENCIA),
            processo_id=self.processo.id,
            edital_id=self.edital.id,
            perfil_id=self.id(PERFIL),
            marco_id=self.id(MARCO),
            lista_id=None,
            idempotency_key=self.chave("apurar"),
            correlation_id=self.correlacao,
            motivo="",
        )

    # -- Recursos (018) -----------------------------------------------------------------------

    def recorrer(self, inscricao, fundamentacao, passo):
        """O candidato recorre do resultado divulgado, pelo comando do portal.

        **Contra a publicação, e não contra o Resultado da Etapa**: é o objeto que o portal oferece
        a quem lê o preliminar, e o que o exercício do candidato também ataca.
        """
        from processo_seletivo.recursos.application.interpor import interpor

        pessoa = next(p for p in self.pessoas if p["subject"] == inscricao.identity_subject)
        publicacao = self.resultado_divulgado or self._ultima_divulgacao()
        recurso = interpor(
            identidade=self.identidade(pessoa),
            inscricao=inscricao,
            publicacao=publicacao,
            fundamentacao=f"{fundamentacao} ({MARCA}).",
            assinatura_do_objeto=str(publicacao.pk),
            idempotency_key=self.chave(f"recurso-{passo}"),
            correlation_id=self.correlacao,
        )
        self.anotar("recurso", recurso.id)
        return recurso

    def _ultima_divulgacao(self):
        """A última publicação de resultado do Edital — a mesma que `divulgar` teria guardado.

        Sem desempate pelo `id`, duas publicações no mesmo instante sairiam em ordem do heap, que a
        limpeza dos casos transacionais embaralha (ver o CLAUDE.md, a limpeza por `DELETE`).
        """
        from processo_seletivo.divulgacao.models import PublicacaoResultado

        publicacao = (
            PublicacaoResultado.objects.filter(edital=self.edital)
            .order_by("-publicado_em", "-id")
            .first()
        )
        if publicacao is None:
            raise ValueError(f"O Edital {self.numero} não tem resultado divulgado para recorrer.")
        return publicacao

    def admitir_recurso(self, recurso, passo):
        """O juízo de admissibilidade, positivo e motivado, por quem julga recursos.

        **Só admite, e não julga**: o mérito é o exercício do Julgador. A admissão é o que põe a
        peça na fila de quem decide — sem ela, o julgamento é recusado (`_exigir_admissao`).
        """
        from processo_seletivo.recursos.application.admitir import admitir
        from processo_seletivo.recursos.application.selectors import assinatura_do_estado_da_peca

        juizo = admitir(
            actor=self.ator(JULGAMENTO),
            recurso_id=recurso.id,
            admitido=True,
            motivo=(
                "Tempestivo, interposto pelo titular e fundamentado: admitido para julgamento. "
                f"{MARCA}."
            ),
            assinatura_do_estado=assinatura_do_estado_da_peca(recurso),
            idempotency_key=self.chave(f"admitir-{passo}"),
            correlation_id=self.correlacao,
        )
        self.anotar("juizo_de_admissibilidade", juizo.id)
        return juizo

    def convocar(self, inscricao, ordem, *, orientacao=None):
        from processo_seletivo.convocacao.application.convocar import convocar
        from processo_seletivo.convocacao.models import Convocacao

        convocar(
            actor=self.ator(PRESIDENCIA),
            processo_id=self.processo.id,
            edital_id=self.edital.id,
            perfil_id=self.id(PERFIL),
            marco_id=self.id(MARCO),
            inscricao_id=inscricao.id,
            especie="VAGA_INICIAL",
            fundamento=f"Convocação de treinamento. {MARCA}.",
            vencimento=self.agora + timedelta(days=30),
            orientacao=orientacao,
            idempotency_key=self.chave(f"convocar-{ordem:02d}"),
            correlation_id=self.correlacao,
        )
        convocacao = Convocacao.objects.filter(edital=self.edital, inscricao=inscricao).latest(
            "criado_em"
        )
        self.anotar("convocacao", convocacao.id)
        return convocacao

    def comunicar(self, convocacao, ordem):
        from processo_seletivo.convocacao.application.comunicar import comunicar

        comunicar(
            actor=self.ator(PRESIDENCIA),
            processo_id=self.processo.id,
            convocacao_id=convocacao.id,
            idempotency_key=self.chave(f"comunicar-{ordem:02d}"),
            correlation_id=self.correlacao,
        )

    def publicar_convocados(self):
        """Publica na página do GPS as convocações ainda não comunicadas: é o ato oficial (149).

        O aviso por e-mail a cada pessoa nasce junto e espera o `despachar_avisos` (214).
        """
        from processo_seletivo.convocacao.application.publicar import (
            previa_da_publicacao,
            publicar_convocados,
        )

        self.dizer("Publicando a convocação na página da seleção…")
        previa = previa_da_publicacao(edital=self.edital, at=timezone.now())
        declarado = publicar_convocados(
            actor=self.ator(PRESIDENCIA),
            processo_id=self.processo.id,
            edital_id=self.edital.id,
            recortes=None,
            alcance_confirmado=previa["assinatura"],
            autoridade=self.autoridade_id,
            # Vazia: o Edital declara o lugar, e o comando escreve o item (217).
            declaracao_do_veiculo="",
            idempotency_key=self.chave("publicar-convocados"),
            correlation_id=self.correlacao,
        )
        self.anotar("publicacao_de_convocados", declarado["id"])

    def enviar_requerimento(self, inscricao, sexo):
        """A pessoa convocada abre, preenche e envia o Requerimento, pelos comandos do portal."""
        from processo_seletivo.requerimentos.application import exigencia, preencher

        pessoa = next(p for p in self.pessoas if p["subject"] == inscricao.identity_subject)
        rascunho = preencher.abrir_rascunho(inscricao=inscricao, correlation_id=self.correlacao)
        preencher.gravar(
            inscricao=inscricao,
            dados=declaracao_ficticia(sexo),
            expected_revision=rascunho.revision,
            correlation_id=self.correlacao,
        )
        versao = exigencia.versao_vigente(inscricao)
        enviado = preencher.enviar(
            identidade=self.identidade(pessoa),
            inscricao=inscricao,
            versao_exibida_id=versao.id,
            declaracao_exibida=preencher.declaracao_publicada(versao.content),
            aceite=True,
            correlation_id=self.correlacao,
        )
        self.anotar("requerimento", enviado.id)
        return enviado

    def receber(self, convocacao, ordem, *, faltou=None):
        """A comissão registra o que a pessoa entregou no local (217). `faltou`: requisito e motivo.

        Sem arquivo, o registro não depende de abertura nenhuma, e o gerador pode fazê-lo — ao
        contrário da conferência de um arquivo (FR-3611 da `115`).
        """
        from processo_seletivo.convocacao.application.recebimento import registrar_recebimento

        itens = self.itens(convocacao)
        registrar_recebimento(
            actor=self.ator(PRESIDENCIA),
            convocacao_id=convocacao.id,
            faltaram={
                itens[self.id(requisito)].id: motivo for requisito, motivo in (faltou or {}).items()
            },
            idempotency_key=self.chave(f"receber-{ordem:02d}"),
            correlation_id=self.correlacao,
        )

    def itens(self, convocacao):
        from processo_seletivo.convocacao.models import ItemDaListaDaConvocacao

        return {
            str(item.requisito_id): item
            for item in ItemDaListaDaConvocacao.objects.filter(chamada=convocacao).exclude(
                situacao=ItemDaListaDaConvocacao.Situacao.NAO_SE_APLICA
            )
        }

    def apresentar(self, convocacao, inscricao, requisito, versao=1):
        """O convocado entrega um arquivo fictício para um item, pelo comando do portal.

        `versao` muda o conteúdo: o mesmo arquivo reenviado é reconhecido pelo resumo e não conta
        como entrega nova, que é o que a correção de uma pendência precisa ser.
        """
        from processo_seletivo.convocacao.application.documentos import apresentar

        pessoa = next(p for p in self.pessoas if p["subject"] == inscricao.identity_subject)
        item = self.itens(convocacao)[self.id(requisito)]
        nome = f"{item.chave}-ficticio.pdf"
        apresentada = apresentar(
            identidade=self.identidade(pessoa),
            inscricao_id=inscricao.id,
            item_id=item.id,
            arquivo=arquivo_ficticio(f"{item.chave} de {pessoa['nome']} (versao {versao})", nome),
            nome_original=nome,
            correlation_id=self.correlacao,
        )
        self.anotar("apresentacao", apresentada.apresentacao.id)
        return apresentada.apresentacao

    def conferir(self, convocacao, requisito, apresentacao, resultado, motivo=""):
        """`apresentacao` é `None` quando a condição não alcança a pessoa e nada foi enviado."""
        from processo_seletivo.convocacao.application.documentos import conferir

        item = self.itens(convocacao)[self.id(requisito)]
        return conferir(
            actor=self.ator(PRESIDENCIA),
            item_id=item.id,
            apresentacao_id=apresentacao.id if apresentacao else None,
            resultado=resultado,
            motivo=motivo,
            idempotency_key=self.chave(f"conferir-{str(item.id)[:8]}"),
            correlation_id=self.correlacao,
        )

    def desfechar(self, convocacao, ordem, especie="ACEITE"):
        from processo_seletivo.convocacao.application.desfechar import desfechar
        from processo_seletivo.convocacao.application.documentos import leitura_da_chamada

        # A ciência de quem desfecha sobre o que foi afastado (131): só o C26 tem o que confirmar, e
        # sem nada afastado o comando não a lê.
        assinatura = leitura_da_chamada(convocacao).assinatura_das_inaplicabilidades
        return desfechar(
            actor=self.ator(PRESIDENCIA),
            processo_id=self.processo.id,
            convocacao_id=convocacao.id,
            especie=especie,
            fundamento=f"Aceite de treinamento. {MARCA}.",
            ciencia={"assinatura": assinatura, "marcada": True},
            idempotency_key=self.chave(f"desfechar-{ordem:02d}"),
            correlation_id=self.correlacao,
        )

    # -- Formalização (FR-6720 a FR-6729) ------------------------------------------------------

    def definir_formalizacao(self, requisitos, *, com_requerimento=False):
        """A definição dos documentos que vão ao setor, pela presidência, com motivo (117).

        O Requerimento entra por fora da lista (221): não é Documento Exigido, e o identificador
        dele é fixo — não se deriva da rodada.
        """
        from processo_seletivo.formalizacao.application.definir import definir
        from processo_seletivo.formalizacao.domain.nomes import REQUERIMENTO

        definicao = definir(
            actor=self.ator(PRESIDENCIA),
            edital_id=self.edital.id,
            requisitos=[
                *(self.id(requisito) for requisito in requisitos),
                *([REQUERIMENTO] if com_requerimento else []),
            ],
            motivo=f"Documentos para a formalização do treinamento. {MARCA}.",
            correlation_id=self.correlacao,
        )
        self.anotar("definicao_da_formalizacao", definicao.id)
        return definicao

    def _conta(self, username, nome, caixa):
        """A conta de um ator de treino, sem senha e sem papel, com e-mail de exemplo.

        **Resiste a duas cargas ao mesmo tempo**, em unidades diferentes: a segunda espera a
        primeira e recebe a violação de unicidade. Num ponto de salvamento, ela relê a pessoa que a
        outra criou, em vez de virar `ERRO`.
        """
        from django.contrib.auth import get_user_model
        from django.db import IntegrityError, transaction

        from processo_seletivo.seguranca.application import acessos
        from processo_seletivo.shared.api.problems import DomainError

        pessoas = get_user_model().objects
        pessoa = pessoas.filter(username=username).first()
        if pessoa is None:
            nova = get_user_model()(
                username=username, first_name=nome, email=f"{caixa}@{ids.DOMINIO}"
            )
            nova.set_unusable_password()
            try:
                with transaction.atomic():
                    nova.save()
                pessoa = nova
                self.anotar(f"conta_de_{caixa}", pessoa.pk)
            except IntegrityError:
                pessoa = pessoas.get(username=username)
        if not pessoa.is_active:
            raise DomainError(
                acessos.PESSOA_INDISPONIVEL,
                f"{username} está suspensa ou desativada, e o gerador não a reativa: reative-a "
                "pela gestão de acessos, ou deixe este cenário de fora",
                409,
            )
        return pessoa

    def dar_email_a_quem_avalia(self):
        """As contas dos dois avaliadores, para o aviso da programação ter a quem ir (179, T-020).

        Sem papel nenhum: o que eles fazem vem da comissão, como qualquer membro.
        """
        for numero, subject in enumerate((AVALIACAO_1, AVALIACAO_2), start=1):
            self._conta(subject, f"Avaliação {numero} Treinamento", f"avaliacao{numero}")

    def habilitar_formalizacao(self):
        """A pessoa do setor, e o papel Formalização dela na unidade — só o que faltar.

        **Pessoa escrita pelo ORM** (FR-6721), como a identidade do candidato fictício: no GPS a
        pessoa institucional nasce do provedor, e o gerador não é provedor. Ela nasce sem senha
        utilizável e sem identidade externa, e quem já existe não é tocado. O vínculo é pelo
        comando da `107`, com motivo e trilha (FR-6722).

        **A inativa é recusada aqui, e não só na concessão.** A suspensão da `107` desliga a pessoa
        e deixa o vínculo vigente: com ele, a concessão nem seria chamada, e o C17 nasceria pronto
        com uma pessoa que ninguém consegue designar.
        """
        from processo_seletivo.formalizacao.domain import nomes
        from processo_seletivo.seguranca.application import acessos

        pessoa = self._conta(FORMALIZACAO, "Formalização Treinamento", "formalizacao")
        vigente = acessos.vigentes().filter(pessoa=pessoa, escopo=self.unidade, papel=nomes.PAPEL)
        if not vigente.exists():
            vinculo = acessos.conceder(
                self.ator(ACESSOS),
                pessoa=pessoa,
                escopo=self.unidade,
                papel=nomes.PAPEL,
                motivo=f"Pessoa fictícia do setor, para o treinamento da formalização. {MARCA}.",
                now=timezone.now(),
                correlation_id=self.correlacao,
            )
            self.anotar("vinculo_da_formalizacao", vinculo.pk)
        return pessoa

    def designar_formalizacao(self, pessoa):
        """A designação da pessoa para o Edital, sem restringir Perfil (FR-6723)."""
        from processo_seletivo.formalizacao.application.designar import designar

        designacao = designar(
            self.ator(ACESSOS),
            edital_id=self.edital.id,
            pessoa=pessoa,
            perfis=[],
            motivo=f"Designação do treinamento da formalização. {MARCA}.",
            now=timezone.now(),
            correlation_id=self.correlacao,
        )
        self.anotar("designacao_da_formalizacao", designacao.id)
        return designacao

    # -- Sorteio -----------------------------------------------------------------------------

    def congelar_relacao(self, *, reservada=False):
        """Congela a relação da ampla concorrência, ou a da cota PPP com `reservada`.

        **As duas antes de qualquer ocorrência** (021, D-006): a ampla alcança todos os inscritos, e
        a da cota só quem a declarou. As chaves de idempotência são distintas, e o manifesto guarda
        as relações na ordem em que foram congeladas — a da ampla primeiro.
        """
        from processo_seletivo.sorteios.application.relacao import publicar_relacao

        lista = self.id(RESERVADA) if reservada else None
        self.dizer(
            "Congelando a relação da cota PPP…"
            if reservada
            else "Congelando a relação da ampla concorrência…"
        )
        relacao = publicar_relacao(
            actor=self.ator(PRESIDENCIA),
            processo_id=self.processo.id,
            edital_id=self.edital.id,
            perfil_id=self.id(PERFIL),
            marco_id=self.id(MARCO),
            lista_id=lista,
            idempotency_key=self.chave("relacao-ppp" if reservada else "relacao"),
            correlation_id=self.correlacao,
        )
        self.anotar("relacao_do_sorteio", relacao["relacao"])
        return relacao


def notas_de(inscricoes, valores):
    return {
        inscricao: Decimal(valor) for inscricao, valor in zip(inscricoes, valores, strict=False)
    }
