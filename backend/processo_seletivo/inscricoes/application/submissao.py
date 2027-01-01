"""O envio da inscrição: o ato que produz efeito administrativo.

**Tudo é revalidado aqui, e nada é herdado da tela** (FR-060). A tela validou para não oferecer o
que seria recusado; ela não é fronteira de segurança, e entre o que ela mostrou e o que chega
podem ter passado uma Retificação, o fim do prazo, o cancelamento do Edital ou um POST montado à
mão. Dez eixos, e a lista está escrita como lista de propósito: uma verificação que some não
aparece como erro, aparece como inscrição aceita que não devia ter sido.
"""

from django.conf import settings
from django.db import IntegrityError, connection, transaction

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.editais.domain import residencia as pergunta_do_municipio
from processo_seletivo.editais.domain.documentos import aplicaveis
from processo_seletivo.editais.domain.fatos import DATAS, NASCIMENTO
from processo_seletivo.inscricoes.application.lista_exigida import gravar_lista_exigida
from processo_seletivo.inscricoes.application.rascunho import (
    _apagar_depois_do_commit,
    _grupo_escolhido,
    _modalidade_escolhida,
    _rascunho_travado,
    _versao_vigente,
    ator_do_candidato,
    requisitos_da_inscricao,
)
from processo_seletivo.inscricoes.domain import fatos as fatos_do_edital
from processo_seletivo.inscricoes.domain import residencia
from processo_seletivo.inscricoes.domain.pessoais import telefone_serve_para_enviar
from processo_seletivo.inscricoes.domain.protocolo import gerar
from processo_seletivo.inscricoes.models import DocumentoSubmetido, Inscricao, ValorDeFato
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.arquivos import (
    ASSINATURA_PDF,
    NAO_ABRE,
    resumo,
    situacao_do_guardado,
)
from processo_seletivo.shared.concurrency import compare_and_swap, travar_consultivamente
from processo_seletivo.shared.idempotency import reserve

SUBMETER = "inscricao:submeter"
TENTATIVAS_DE_PROTOCOLO = 5


def _travar_o_processo(inscricao):
    """Compartilha o Processo com outras submissões e exclui confirmações consumidoras.

    O caso pode nascer em qualquer Perfil do Edital. O bloqueio no Processo é a fronteira comum
    usada pelos atos que publicam ou concedem vantagem; `FOR SHARE` mantém candidatos concorrentes.
    """
    if connection.vendor != "postgresql":
        return
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT processo.id
              FROM processos_processoseletivo AS processo
              JOIN processos_edital AS edital ON edital.processo_id = processo.id
             WHERE edital.id = %s
             FOR SHARE OF processo
            """,
            [str(inscricao.edital_id)],
        )


def _travar_o_par(inscricao):
    """Serializa **este candidato neste Edital**, antes de qualquer leitura que decida o ato.

    **Por que não `select_for_update` sobre as inscrições dele.** Travar linhas não serializa a
    ausência delas: nas duas primeiras submissões concorrentes não existe linha submetida para
    bloquear, as duas contam zero e as duas passam pelo teto. E `count()` é agregação — não há o
    que travar num resultado que o banco calcula.

    O advisory lock trava o **par**, exista linha ou não, e é liberado no fim da transação. A chave
    é determinística: o mesmo par produz sempre o mesmo inteiro, e colidir custaria serialização
    desnecessária entre dois candidatos, nunca correção.

    Fora do PostgreSQL é no-op, e é honesto que seja: SQLite serializa a escrita inteira, e a
    corrida que este lock impede não existe lá. A técnica mora em
    `shared.concurrency.travar_consultivamente`, com a mesma chave de antes.
    """
    travar_consultivamente(f"{inscricao.identity_subject}:{inscricao.edital_id}")


def _travar_o_edital(inscricao):
    """`FOR SHARE` no Edital, para que a versão lida não mude debaixo deste ato.

    Compatível entre submissões — várias pessoas enviam ao mesmo tempo sem se bloquear — e
    conflitante com o `FOR UPDATE` que a publicação de Retificação toma sobre a mesma linha
    (`publicacoes/application/retificacoes.py:611`). É isso que impede uma Retificação de ser
    publicada **entre** a leitura da versão vigente e a gravação do ato.
    """
    if connection.vendor != "postgresql":
        return
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT id FROM processos_edital WHERE id = %s FOR SHARE", [str(inscricao.edital_id)]
        )


def edital_foi_retificado(inscricao, versao_vigente) -> bool:
    """A versão que a pessoa reconheceu deixou de ser a vigente (FR-059, FR-059a).

    Compara com a **reconhecida**, e não com a vigente de quando ela abriu: confirmar uma vez vale
    até que outra versão passe a vigorar, e comparar com a de abertura faria o aviso voltar a cada
    tentativa de envio.
    """
    return inscricao.versao_reconhecida_id != versao_vigente.pk


def documentos_que_a_retificacao_invalida(inscricao, versao):
    """O que a Retificação deixou de exigir — e que, por isso, precisa sair.

    Enquanto ele estiver lá, o envio é recusado por documento inaplicável e o candidato não tem o
    que fazer: a tela lista os requisitos **vigentes**, e o arquivo órfão não aparece em nenhum
    deles. É um beco, e a saída não pode ser apagar em silêncio — daí a lista, mostrada antes de
    a pessoa confirmar (FR-031, FR-059).
    """
    aplicaveis_agora = {
        str(requisito["id"])
        for requisito in aplicaveis(
            versao.content,
            profile_id=str(inscricao.profile_id),
            modality_id=None if inscricao.modality_id is None else str(inscricao.modality_id),
        )
    }
    por_id = {
        str(requisito.get("id")): requisito
        for requisito in versao.content.get("documentRequirements") or []
    }
    return [
        {
            "id": str(documento.requirement_id),
            "requisito": por_id.get(str(documento.requirement_id), {}).get(
                "name", "documento que deixou de ser exigido"
            ),
            "arquivo": documento.nome_original,
        }
        for documento in DocumentoSubmetido.objects.filter(inscricao=inscricao)
        if str(documento.requirement_id) not in aplicaveis_agora
    ]


def reconhecer_versao(*, identidade, inscricao, versao, correlation_id=""):
    """Registra que a pessoa viu a alteração — e descarta o que a alteração tornou inaplicável.

    As duas coisas juntas, numa transação: confirmar que leu e ficar com um documento que o Edital
    não exige mais deixaria a inscrição num estado que só o envio revelaria, e revelaria como
    recusa sem saída.
    """
    with command_context() as agora:
        travada = _rascunho_travado(inscricao, versao.content, agora)
        caminhos = []
        for documento in DocumentoSubmetido.objects.filter(
            inscricao=travada,
            requirement_id__in=[
                item["id"] for item in documentos_que_a_retificacao_invalida(travada, versao)
            ],
        ):
            caminhos.append(documento.arquivo.name)
            qual = {"tamanho": documento.tamanho, "resumo": documento.content_hash}
            documento.delete()
            record_event(
                actor=ator_do_candidato(identidade, travada.edital),
                permission="inscricao:remover",
                operation="REMOVER",
                aggregate=travada,
                now=agora,
                correlation_id=correlation_id,
                reason=f"requisito {documento.requirement_id}",
                detalhe=qual,
            )
        compare_and_swap(
            Inscricao.objects,
            pk=travada.pk,
            expected_revision=travada.revision,
            versao_reconhecida=versao,
            # O que a versão nova não exige mais sai junto com os documentos (280, FR-18504).
            fatos_do_rascunho=fatos_do_edital.ainda_valem(
                fatos_do_edital.do_perfil(versao.content, travada.profile_id),
                travada.fatos_do_rascunho,
            ),
        )
        travada.refresh_from_db()
        for caminho in caminhos:
            _apagar_depois_do_commit(caminho)
        return travada


def pendencias_para_enviar(conteudo, inscricao) -> list[str]:
    """Os requisitos obrigatórios sem documento — o que impede enviar, nomeado (FR-056)."""
    return [requisito.get("name", "") for requisito in _requisitos_pendentes(conteudo, inscricao)]


def _requisitos_pendentes(conteudo, inscricao):
    enviados = {
        str(documento.requirement_id)
        for documento in DocumentoSubmetido.objects.filter(inscricao=inscricao)
    }
    return [
        requisito
        for requisito in requisitos_da_inscricao(conteudo, inscricao)
        if requisito.get("required", True) and str(requisito["id"]) not in enviados
    ]


def o_que_se_confere(inscricao, identidade) -> str:
    """A marca do que a revisão mostrou: a inscrição como estava, e a data de nascimento dela.

    Volta com o envio. Se outra aba mudou um dado depois, a marca difere, e nada congela sem que a
    pessoa o leia (280, FR-18508).
    """
    nascimento = getattr(identidade, "data_nascimento", None)
    return f"{inscricao.revision}.{nascimento.isoformat() if nascimento else ''}"


def enviar_inscricao(
    *,
    identidade,
    inscricao,
    declaracoes,
    idempotency_key,
    conferido="",
    correlation_id="",
):
    """Revalida tudo, grava o ato e devolve a Inscrição enviada.

    A idempotência é a do projeto, e não uma inventada aqui: duplo clique e reenvio do mesmo POST
    reservam a mesma chave e devolvem o mesmo resultado. A unicidade persistente é a segunda
    barreira, e é ela que responde se duas requisições escaparem por caminhos diferentes (FR-061).
    """
    ator = ator_do_candidato(identidade, inscricao.edital)
    with command_context() as agora:
        idem = reserve(
            actor=ator,
            operation=f"inscricao:submeter:{inscricao.pk}",
            key=idempotency_key,
            payload={},
        )
        if idem.result_id:
            return Inscricao.objects.get(pk=idem.result_id)
        # As duas travas vêm **antes** de qualquer leitura que decida o ato, e nessa ordem: o par
        # candidato–Edital, que serializa o teto; e o Edital em `FOR SHARE`, que impede uma
        # Retificação de ser publicada entre a leitura da versão e a gravação. Uma redação anterior
        # afirmava, em comentário, que a versão era lida depois da trava — e o código a lia antes.
        _travar_o_processo(inscricao)
        _travar_o_par(inscricao)
        _travar_o_edital(inscricao)
        versao = _versao_vigente(inscricao.edital_id)
        conteudo = versao.content
        # 1 e 2 — período aberto e Edital recebendo; e a trava, que resolve o estado obsoleto.
        travada = _rascunho_travado(inscricao, conteudo, agora)
        # 3 — a versão aceita é a que a pessoa reconheceu; se mudou, ela revê antes de confirmar.
        if edital_foi_retificado(travada, versao):
            raise DomainError(
                "edital_updated",
                "O Edital foi atualizado. Revise as alterações antes de confirmar sua inscrição.",
                409,
            )
        # 3a — o que vai congelar é o que a revisão mostrou (280). Sem a marca — uma página aberta
        # antes desta regra —, vale a conferência de sempre.
        if conferido and conferido != o_que_se_confere(travada, identidade):
            raise DomainError(
                "review_outdated",
                "Seus dados mudaram depois que você abriu esta página. Confira de novo antes de"
                " enviar.",
                409,
            )
        # 4 — o Perfil continua existindo no conteúdo que passa a valer.
        if not _perfil_existe(conteudo, travada.profile_id):
            raise DomainError(
                "profile_not_available",
                "O Perfil desta inscrição não existe mais no Edital vigente.",
                409,
            )
        # 5 — a modalidade continua sendo do Perfil, e continua obrigatória quando há escolha.
        modalidade = _modalidade_escolhida(conteudo, travada.profile_id, travada.modality_id)
        # 5a — o grupo de prioridade, num Edital que os declara (204, FR-10807). Conferido contra a
        # versão vigente, e não só na gravação do rascunho: antes da primeira inscrição enviada a
        # Retificação ainda pode retirar um grupo.
        grupo = _grupo_escolhido(conteudo, travada.grupo_id)
        # 5b — a data de nascimento do cadastro (180, FR-8303). Antes das declarações e dos
        # documentos: é a única recusa que manda a pessoa para fora desta tela, e ela precisa
        # saber disso antes de marcar o que for marcar aqui. Lida do contrato, como nome e CPF:
        # ele é remontado do registro a cada requisição. A recusa é do comando, e a revisão só a
        # antecipa — quem chamar `enviar_inscricao` direto encontra a mesma recusa aqui.
        data_nascimento = getattr(identidade, "data_nascimento", None)
        if data_nascimento is None:
            raise DomainError(
                "birth_date_required",
                "Falta informar sua data de nascimento em Seus dados.",
                422,
            )
        # 5c — o telefone (206, FR-11000). Junto da data, e antes dos documentos e das declarações,
        # pela mesma razão: é dado pessoal que falta, e a pessoa precisa saber disso antes de marcar
        # o que for marcar na revisão. Lido da linha travada, porque o telefone é da inscrição, e
        # não do cadastro. **Só aqui a ausência é recusa**: o rascunho se guarda sem ele, e nenhuma
        # restrição no banco diz isto — as enviadas de antes da `206` não o têm, e seguem válidas.
        if not telefone_serve_para_enviar(travada.telefone):
            raise DomainError(
                "phone_required",
                "Falta informar um telefone válido em Sua inscrição.",
                422,
            )
        # 5d — onde a pessoa mora, quando o Edital pergunta aqui (205, FR-10916). "Prefiro não
        # informar" é resposta; o que se recusa é a pergunta que ficou sem nenhuma.
        if falta_dizer_onde_mora(conteudo, travada):
            raise DomainError("residence_required", residencia.FALTA_RESPONDER, 422)
        # 6 e 7 — só documentos aplicáveis, e todos os obrigatórios presentes.
        _conferir_documentos(conteudo, travada)
        pendentes = _requisitos_pendentes(conteudo, travada)
        if pendentes:
            raise DomainError(
                "missing_required_documents",
                "Falta enviar: " + ", ".join(item.get("name", "") for item in pendentes) + ".",
                422,
                # Para o registro da tentativa dizer quais faltavam (235, FR-13702).
                achados=tuple(str(item["id"]) for item in pendentes),
            )
        # 8 — formato, tamanho e integridade do que está guardado.
        _conferir_arquivos(travada)
        # 9 — as duas declarações, obrigatórias e no ato.
        if not (declaracoes.get("veracidade") and declaracoes.get("ciencia")):
            raise DomainError(
                "declarations_required",
                "As duas declarações são obrigatórias para enviar a inscrição.",
                422,
            )
        # 10 — o Requerimento de Matrícula, quando o Edital o coleta **na inscrição** (029).
        _conferir_o_requerimento(travada)
        # 11 — o teto de Inscrições por candidato neste Edital (D-3), já serializado pelo par.
        _conferir_o_teto(travada, conteudo)
        # 12 — os fatos que o Edital declara, na forma que ele declarou.
        valores = _valores_dos_fatos(conteudo, travada, data_nascimento=data_nascimento)
        # 13 — unicidade, garantida pelo banco; aqui só se transforma em recusa legível.
        _gravar_o_ato(
            travada,
            modalidade=modalidade,
            grupo=grupo,
            versao=versao,
            agora=agora,
            data_nascimento=data_nascimento,
        )
        # O congelamento é da **mesma transação** que muda o status: um valor gravado fora dela
        # existiria para uma inscrição que não chegou a ser submetida, e uma submissão sem os
        # valores seria classificável sobre fato que ninguém declarou.
        _congelar(travada, valores, versao=versao, agora=agora)
        travada.refresh_from_db()
        # A lista do que foi pedido, na mesma transação e sob a mesma versão e o mesmo instante do
        # ato (044, FR-714). Depois do `refresh`, porque é a modalidade **gravada** que decide.
        gravar_lista_exigida(travada, versao=versao, agora=agora)
        record_event(
            actor=ator,
            permission=SUBMETER,
            operation="SUBMETER",
            aggregate=travada,
            now=agora,
            correlation_id=correlation_id,
            idempotency_key=idempotency_key,
            previous_state=Inscricao.Status.RASCUNHO,
            # Edital, versão e Perfil, que é o que a Constituição exige que se possa responder
            # depois; sem CPF e sem nome de arquivo (FR-078, FR-090).
            reason=(f"edital {travada.edital_id} versao {versao.pk} perfil {travada.profile_id}"),
        )
        # Depois do protocolo e antes do commit: rascunho nunca abre caso, e todo retorno de
        # sucesso já deixa a coincidência institucional consistente (182, FR-8411/FR-8414).
        from processo_seletivo.coincidencias.application.casos import atualizar_apos_submissao

        atualizar_apos_submissao(inscricao=travada, versao=versao, agora=agora)
        idem.result_id = travada.pk
        idem.result_type = "Inscricao"
        idem.response_status = 201
        idem.save()
        return travada


def falta_dizer_onde_mora(conteudo, inscricao) -> bool:
    """O Edital pergunta o município na inscrição, e este rascunho ainda não respondeu (205).

    A regra é uma só para o comando e para a revisão, que a antecipa com o caminho até o campo.
    """
    pergunta = pergunta_do_municipio.onde_se_pergunta(conteudo)
    return (
        pergunta == pergunta_do_municipio.NA_INSCRICAO
        and inscricao.residencia_especie == residencia.SEM_RESPOSTA
    )


def _conferir_o_requerimento(inscricao):
    """Recusa a submissão enquanto o Requerimento de Matrícula exigido não estiver enviado (029).

    **A recusa é do comando, e a tela apenas a antecipa** (Princípio IV). O cartão da tela avisa
    antes da tentativa (`UX-054`), mas quem chamar `enviar_inscricao` direto encontra a mesma
    recusa aqui — do contrário a exigência inteira moraria no template.

    **Vale somente para o momento *na inscrição***. Edital que coleta na convocação submete
    normalmente: exigir ali um requerimento que só abre depois da chamada inverteria a ordem do
    certame e tornaria o Edital impossível de cumprir.

    **O import é de `exigencia`, e nunca de `preencher`.** Aquele módulo alcança `convocacao`, que
    importa `inscricoes` de volta pela FK da `Convocacao`: importá-lo daqui fecharia o ciclo
    `inscricoes → requerimentos → convocacao → inscricoes`. `exigencia` existe com essa lista de
    imports por essa razão, e trocar este import pelo outro é o modo de reabrir o defeito.
    """
    from processo_seletivo.requerimentos.application.exigencia import (
        inscricao_exige_requerimento_enviado,
    )
    from processo_seletivo.requerimentos.domain import nomes as nomes_do_requerimento

    if inscricao_exige_requerimento_enviado(inscricao):
        raise DomainError(
            nomes_do_requerimento.REQUERIMENTO_EXIGIDO,
            "Este Edital pede o Requerimento de Matrícula no ato da inscrição. Preencha e envie o "
            "requerimento antes de enviar a inscrição.",
            422,
        )


def _conferir_o_teto(inscricao, conteudo):
    """Quantas Inscrições esta pessoa já enviou neste Edital, e quantas o Edital admite (D-3).

    **A serialização é do par, e já aconteceu** — em `_travar_o_par`, no início do ato. Aqui a
    consulta é comum de propósito: `select_for_update` num `count()` não travaria coisa alguma.

    **Conta apenas submetidas.** Rascunho não é ato: abandonar um não pode custar um direito, e a
    `009` já o trata assim em toda parte.
    """
    # **O teto é por identidade de acesso, e vale em todo Edital** (193, T-004). A `182` o
    # desligava no envio do Edital com a regra, e o aplicava só como efeito da decisão de mesma
    # pessoa (FR-8443). Com a regra em todo Edital, o atalho desligaria o teto de todos: uma
    # identidade sozinha, sem coincidência, passaria dele, e nenhum caso a corrigiria. Contado
    # por identidade, ele nunca recusa por causa de CPF alheio (FR-8412), e a FR-8443 continua
    # valendo sobre o conjunto que a comissão reconhecer como a mesma pessoa.
    teto = conteudo.get("maxInscricoesPorCandidato")
    if teto is None:
        return
    ja_enviadas = outras_enviadas_no_edital(inscricao)
    if teto_atingido(conteudo, enviadas=ja_enviadas):
        raise DomainError(
            "registration_limit_reached",
            f"Este Edital admite {teto} inscrição(ões) por candidato, e você já enviou "
            f"{ja_enviadas}.",
            409,
        )


def teto_atingido(conteudo, *, enviadas):
    """Se quem já enviou `enviadas` inscrições neste Edital está impedido de enviar outra (D-3).

    **A regra é uma só para o comando e para o portal.** A tela antecipa a recusa — a página da
    seleção deixa de oferecer outra vaga, e a revisão troca o envio por um aviso —, e a condição
    que ela lê precisa ser exatamente a que o envio aplica: uma tela que dissesse "pode" onde o
    comando diz "não" devolveria o defeito que o RC-12 registrou, a recusa descoberta depois de
    preenchida a inscrição inteira.

    `conteudo` é o da versão **vigente**, como no envio: uma Retificação pode subir ou baixar o teto
    (FR-066), e é o teto de agora que decide o próximo envio.
    """
    teto = conteudo.get("maxInscricoesPorCandidato")
    return teto is not None and enviadas >= teto


def outras_enviadas_no_edital(inscricao):
    """Quantas **outras** inscrições desta pessoa neste Edital já foram enviadas (FR-064).

    Conta só as submetidas, e exclui a própria: o rascunho que se está enviando não consome o
    direito que ele mesmo pede.
    """
    return (
        Inscricao.objects.filter(
            identity_subject=inscricao.identity_subject,
            edital_id=inscricao.edital_id,
            status=Inscricao.Status.SUBMETIDA,
        )
        .exclude(pk=inscricao.pk)
        .count()
    )


def pendencias_dos_fatos(conteudo, inscricao):
    """`[(dado, código, frase)]` do que o Edital exige e o rascunho não responde (280, FR-18506).

    A mesma leitura serve à revisão, que antecipa, e ao envio, que recusa: conferida sempre contra a
    versão que vai governar o ato, e não contra a que valia quando a pessoa respondeu.
    """
    exigidos = fatos_do_edital.a_perguntar(
        fatos_do_edital.do_perfil(conteudo, inscricao.profile_id)
    )
    guardados = fatos_do_edital.ainda_valem(exigidos, inscricao.fatos_do_rascunho)
    pendentes = []
    for fato in exigidos:
        recusado = fatos_do_edital.recusa(fato, guardados.get(str(fato["id"]), {}).get("valor", ""))
        if recusado:
            pendentes.append((fato, *recusado))
    return pendentes


def _valores_dos_fatos(conteudo, inscricao, *, data_nascimento):
    """Os fatos declarados pelo Perfil, com o valor do rascunho, na forma do tipo publicado.

    **Do rascunho travado, e não de quem chama** (280, D-001): até a `280` os valores vinham no
    pedido de envio, e o que a pessoa digitava na revisão se perdia ao sair dela.

    Não há valor opcional: se o Edital declara o fato, ele é exigido. Declarar um fato é dizer que
    uma regra publicada o consome, e o que fazer com ausência é decisão do **cálculo**, declarada
    em `whenMissing` — não tolerância aqui.

    **A data de nascimento do cadastro é a mesma que a inscrição grava** (281, FR-18602): um valor
    só, lido uma vez, para o desempate e a identificação não poderem dizer datas diferentes.
    """
    pendentes = pendencias_dos_fatos(conteudo, inscricao)
    if pendentes:
        _fato, codigo, frase = pendentes[0]
        raise DomainError(codigo, frase, 422)
    valores = []
    for fato in fatos_do_edital.do_perfil(conteudo, inscricao.profile_id):
        if fato["type"] == NASCIMENTO:
            valores.append((fato["id"], data_nascimento, None))
            continue
        valor = fatos_do_edital.ler(
            fato["type"], inscricao.fatos_do_rascunho[str(fato["id"])]["valor"]
        )
        eh_data = fato["type"] in DATAS
        valores.append((fato["id"], valor if eh_data else None, None if eh_data else valor))
    return valores


def _congelar(inscricao, valores, *, versao, agora):
    """O que a pessoa informou, gravado sob a versão que vigorava no instante do ato."""
    ValorDeFato.objects.bulk_create(
        [
            ValorDeFato(
                inscricao=inscricao,
                fato_id=fato_id,
                valor_data=valor_data,
                valor_inteiro=valor_inteiro,
                congelado_em=agora,
                versao=versao,
            )
            for fato_id, valor_data, valor_inteiro in valores
        ]
    )


def _gravar_o_ato(inscricao, *, modalidade, grupo, versao, agora, data_nascimento):
    """A gravação, com o protocolo sorteado de novo se colidir.

    Duas unicidades protegem esta tabela, e elas não significam a mesma coisa: a de identidade,
    Edital e Perfil diz "esta pessoa já enviou"; a do protocolo diz "sorteei um número que já
    existe". Traduzir as duas na mesma recusa faria o candidato ler que já se inscreveu quando o
    que aconteceu foi um sorteio infeliz — e ele não teria o que fazer com essa informação.
    """
    for tentativa in range(TENTATIVAS_DE_PROTOCOLO):
        protocolo = _protocolo_inedito(agora)
        try:
            with transaction.atomic():
                compare_and_swap(
                    Inscricao.objects,
                    pk=inscricao.pk,
                    expected_revision=inscricao.revision,
                    status=Inscricao.Status.SUBMETIDA,
                    modality_id=modalidade,
                    grupo_id=grupo,
                    submitted_at=agora,
                    protocolo=protocolo,
                    versao_aceita=versao,
                    declaracoes_aceitas_em=agora,
                    # O rascunho criado antes da `178` nasceu com o escritor antigo, e nenhum
                    # resumo do comprovante lhe foi mostrado: é no envio que o escritor se fixa
                    # (FR-8163), e daí em diante a enviada não muda.
                    comprovante_em_pdfa=True,
                    comprovante_com_dados=True,
                    # A data do cadastro no instante do ato, e só aqui (180, FR-8308): é a única
                    # escrita que o gatilho da enviada deixa passar, porque `OLD.status` ainda é
                    # RASCUNHO.
                    data_nascimento=data_nascimento,
                    # O valor passa a ser o congelado, gravado na mesma transação (280).
                    fatos_do_rascunho={},
                )
            return
        except IntegrityError as exc:
            if Inscricao.objects.filter(protocolo=protocolo).exclude(pk=inscricao.pk).exists():
                if tentativa < TENTATIVAS_DE_PROTOCOLO - 1:
                    continue
                raise DomainError(
                    "protocol_generation_failed",
                    "Não foi possível gerar o protocolo. Tente novamente.",
                    500,
                ) from exc
            raise DomainError(
                "duplicate_submission", "Esta inscrição já foi enviada.", 409
            ) from exc


def _perfil_existe(conteudo, profile_id) -> bool:
    return any(
        str(perfil.get("id")) == str(profile_id) for perfil in conteudo.get("profiles") or []
    )


def _conferir_documentos(conteudo, inscricao):
    """Nenhum documento guardado pode pertencer a requisito que deixou de se aplicar (FR-044).

    O caminho que chega aqui é o do tempo passando: o arquivo foi aceito quando o requisito valia,
    e uma Retificação o restringiu depois. Recusar o envio é o que impede a inscrição carregar
    documento que ninguém pediu.
    """
    aplicaveis_agora = {
        str(requisito["id"]) for requisito in requisitos_da_inscricao(conteudo, inscricao)
    }
    intrusos = [
        str(documento.requirement_id)
        for documento in DocumentoSubmetido.objects.filter(inscricao=inscricao)
        if str(documento.requirement_id) not in aplicaveis_agora
    ]
    if intrusos:
        raise DomainError(
            "document_not_applicable",
            "Há documento enviado para requisito que não se aplica mais a esta inscrição. "
            "Revise os documentos antes de enviar.",
            409,
        )


def _conferir_arquivos(inscricao):
    """Formato, tamanho e integridade do que está guardado — no ato do envio.

    É o momento em que o arquivo deixa de ser rascunho e passa a ser peça de um ato administrativo.
    Conferir de novo custa uma leitura por documento, uma vez por inscrição, e é o que sustenta a
    afirmação de que o que a comissão vai abrir é o que o candidato enviou (FR-053a, FR-060).
    """
    limite = settings.ARQUIVOS_CANDIDATOS_LIMITE_BYTES
    for documento in DocumentoSubmetido.objects.filter(inscricao=inscricao):
        try:
            conteudo = documento.arquivo.open("rb")
        except OSError as erro:
            # O arquivo que sumiu do disco impede o envio, e não derruba a página (225, FR-12700).
            raise DomainError(
                "stored_file_missing",
                f"O arquivo de '{documento.nome_original}' não pôde ser lido. "
                "Envie o documento novamente.",
                422,
            ) from erro
        with conteudo:
            if not conteudo.read(len(ASSINATURA_PDF)).startswith(ASSINATURA_PDF):
                raise DomainError(
                    "stored_file_invalid",
                    f"O arquivo de '{documento.nome_original}' não é mais um PDF válido. "
                    "Envie o documento novamente.",
                    422,
                )
            conteudo.seek(0)
            if resumo(conteudo) != documento.content_hash:
                raise DomainError(
                    "stored_file_corrupted",
                    f"O arquivo de '{documento.nome_original}' não confere com o que foi "
                    "recebido. Envie o documento novamente.",
                    422,
                )
        # O que nenhum leitor abre, recebido antes da regra, não vira peça da inscrição (285).
        codigo, frase = NAO_ABRE.get(
            situacao_do_guardado(documento.arquivo, documento.content_hash), ("", "")
        )
        if codigo:
            raise DomainError(codigo, f"'{documento.nome_original}': {frase}", 422)
        if documento.tamanho > limite:
            raise DomainError(
                "file_too_large",
                f"O arquivo de '{documento.nome_original}' excede o limite.",
                422,
            )


def _protocolo_inedito(instante) -> str:
    """Sorteia até achar um que ainda não existe; a unicidade final é do banco.

    Cinco tentativas e depois falha alto: com trinta e um caracteres e oito posições, colidir cinco
    vezes seguidas não é azar — é sinal de que alguma coisa está errada, e insistir esconderia.
    """
    for _ in range(TENTATIVAS_DE_PROTOCOLO):
        protocolo = gerar(instante)
        if not Inscricao.objects.filter(protocolo=protocolo).exists():
            return protocolo
    raise DomainError(
        "protocol_generation_failed",
        "Não foi possível gerar o protocolo. Tente novamente.",
        500,
    )
