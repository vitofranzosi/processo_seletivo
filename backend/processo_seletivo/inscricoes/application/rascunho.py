"""Abrir, retomar e preencher o rascunho da inscrição.

Três decisões estão aqui, e todas as três valem no servidor:

1. **O período é conferido ao abrir** (FR-019). Conhecer o endereço da vaga não dá direito de
   começar antes ou depois do prazo, e a tela não é fronteira de segurança.
2. **A fonte é o conteúdo publicado** (FR-011). O Perfil escolhido tem de existir na versão
   consolidada vigente — nunca nas tabelas de elaboração, que a Retificação altera depois.
3. **O candidato atravessa idempotência e auditoria sem virar ator institucional.** O `Actor`
   construído aqui tem o escopo do Processo alvo e **conjunto de permissões vazio**: todo comando
   administrativo o recusa por construção, que é a propriedade desejada.
"""

from django.conf import settings
from django.db import IntegrityError, transaction

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.editais.domain import grupos as grupos_de_prioridade
from processo_seletivo.editais.domain import residencia as pergunta_do_municipio
from processo_seletivo.editais.domain.documentos import aplicaveis
from processo_seletivo.inscricoes.application.suspensao import (
    recusa_do_recebimento,
    suspensao_aberta,
)
from processo_seletivo.inscricoes.domain import fatos as fatos_do_edital
from processo_seletivo.inscricoes.domain import residencia
from processo_seletivo.inscricoes.domain.periodo import recebe_inscricoes
from processo_seletivo.inscricoes.domain.pessoais import telefone_serve_para_enviar
from processo_seletivo.inscricoes.models import DocumentoSubmetido, Inscricao
from processo_seletivo.inscricoes.storage import ArmazenamentoPrivado
from processo_seletivo.portal.identidade import normalizar_cpf
from processo_seletivo.publicacoes.application import selectors
from processo_seletivo.seguranca.domain import Actor
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import after_commit, command_context
from processo_seletivo.shared.arquivos import aceitar, resumo
from processo_seletivo.shared.concurrency import compare_and_swap

# O rótulo da operação no registro de auditoria. **Não** é permissão concedida a ninguém: o ator do
# candidato tem o conjunto vazio, e nenhum papel institucional contém estes nomes.
ABRIR = "inscricao:abrir"
GRAVAR = "inscricao:gravar"

# Como o candidato lê o recorte nulo. Não é o rótulo da gestão (`recortes.ROTULO_DA_AMPLA`), que
# nomeia a linha geral do quadro para quem conduz o certame: quem se inscreve não conhece o quadro.
NOME_DA_AMPLA = "Ampla concorrência"

# A recusa do envio e a da tela dizem a mesma frase, e ela nomeia o campo (204, FR-10807).
FALTA_ESCOLHER_O_GRUPO = "Escolha em qual grupo você concorre."


def ator_do_candidato(identidade, edital) -> Actor:
    """O ator que a idempotência e a auditoria pedem, sem uma permissão sequer.

    O escopo é o do Processo alvo, porque é dele que o ato trata — inventar um escopo para quem
    não pertence à instituição faria a auditoria mentir sobre onde o ato aconteceu (FR-078).
    """
    return Actor(identidade.subject, edital.institution_scope, frozenset())


def _versao_vigente(edital_id):
    return selectors.selecao_publica(edital_id=edital_id)


def modalidades_publicadas(conteudo, profile_id) -> list[dict]:
    """As modalidades declaradas para aquele Perfil, na ordem do conteúdo publicado."""
    perfil = _perfil_publicado(conteudo, profile_id) or {}
    return [
        modalidade
        for modalidade in perfil.get("competitionModalities") or []
        if isinstance(modalidade, dict) and modalidade.get("id")
    ]


def oferece_a_ampla_sem_modalidade(conteudo, profile_id) -> bool:
    """O Perfil recebe inscrição na ampla concorrência pelo recorte nulo (009, FR-039; DP-14).

    **A ampla é a linha geral do quadro**, e é o recorte nulo que a classificação, o sorteio, o
    corte e a ocupação já leem como tal (`editais/domain/recortes.py`). A composição diz a quem
    compõe que não precisa declará-la como Modalidade (`_perfil.html`) — e a inscrição, até aqui, só
    oferecia as declaradas: num Perfil com uma cota, todo inscrito era assumido cotista; com duas ou
    mais, quem não era cotista não tinha o que escolher. É o A-1 da `048` e o RC-128 da auditoria.

    Duas condições, e cada uma exclui um caso que não é defeito:

    - **nenhuma Modalidade declarada como a ampla**: havendo uma, é ela que se usa, e nenhuma outra
      nasce ao lado com o mesmo significado (FR-039, 2ª frase);
    - **linha geral com vaga imediata**: o Perfil com tudo em cota não tem ampla, e oferecê-la seria
      inscrever alguém num recorte sem vaga. O Perfil só de cadastro reserva, com a linha geral em
      zero, também fica sem ela: é a letra da DP-14, confirmada em 27/09, e o caso está registrado
      lá como achado.

    **Ausência de linha não é zero** (025, FR-159), mas também não é vaga: o Perfil que não publica
    a linha geral não declarou ampla nenhuma, e o sistema não a inventa.
    """
    perfil = _perfil_publicado(conteudo, profile_id) or {}
    if perfil.get("generalCompetitionModalityId"):
        return False
    geral = next(
        (
            linha
            for linha in perfil.get("vacancyTable") or []
            if isinstance(linha, dict) and not linha.get("modalityId")
        ),
        {},
    )
    vagas = geral.get("immediateVacancies")
    # `bool` é `int` em Python; a publicação já o recusa, e aqui ele não vira vaga por acidente.
    return isinstance(vagas, int) and not isinstance(vagas, bool) and vagas > 0


def modalidade_assumida(conteudo, profile_id) -> str | None:
    """A modalidade que não se pergunta.

    Uma única modalidade publicada não é uma escolha — é a condição de todo mundo naquele Perfil.
    Perguntar seria pedir à pessoa que confirme o óbvio, e deixar em branco seria pior: a
    aplicabilidade dos documentos depende dela, e uma inscrição sem modalidade num Perfil que só
    tem uma deixaria de pedir o que aquela modalidade exige (FR-038, FR-040).

    **Mas uma cota ao lado da ampla são duas opções**, e a ampla é o recorte nulo: nesse Perfil
    nada é assumido, e o rascunho nasce na ampla — a ausência de reserva (FR-039), que a pessoa
    troca pela cota se for cotista (DP-14, decidido em 27/09).
    """
    if oferece_a_ampla_sem_modalidade(conteudo, profile_id):
        return None
    modalidades = modalidades_publicadas(conteudo, profile_id)
    return str(modalidades[0]["id"]) if len(modalidades) == 1 else None


def o_nulo_e_a_ampla(conteudo, profile_id) -> bool:
    """Se, naquele Perfil, a inscrição sem Modalidade concorre na ampla — e não está por escolher.

    Duas formas, e só elas: o Perfil sem Modalidade nenhuma, onde não há outra lista a que
    concorrer, e o que oferece a ampla sem Modalidade ao lado das cotas (DP-14). Com a ampla
    declarada ao lado de uma cota, ou com duas cotas sem vaga na linha geral, o nulo é escolha
    ainda não feita — e chamá-lo de ampla afirmaria uma concorrência que a pessoa não escolheu.
    """
    return not modalidades_publicadas(conteudo, profile_id) or oferece_a_ampla_sem_modalidade(
        conteudo, profile_id
    )


def nome_da_modalidade(conteudo, profile_id, modality_id) -> str:
    """Como a inscrição concorre, em palavras, para quem a consulta ou avalia.

    Antes, a lista, o detalhe e a Mesa mostravam em branco a inscrição na ampla — no Perfil sem
    Modalidade desde sempre, e no que só declara cotas desde a DP-14, onde ela passou a ser o caso
    comum (A-14.3; FR-067, FR-068). O nulo tem nome onde **é** a ampla (`o_nulo_e_a_ampla`).

    O portal lê a mesma regra, com uma diferença que é dele: no Perfil sem Modalidade nenhuma, a
    revisão não mostra a linha, porque ao candidato nada foi perguntado (FR-038).
    """
    if modality_id is None:
        return NOME_DA_AMPLA if o_nulo_e_a_ampla(conteudo, profile_id) else ""
    return next(
        (
            modalidade.get("name", "")
            for modalidade in modalidades_publicadas(conteudo, profile_id)
            if str(modalidade["id"]) == str(modality_id)
        ),
        "",
    )


def _perfil_publicado(conteudo, profile_id):
    return next(
        (
            perfil
            for perfil in conteudo.get("profiles") or []
            if str(perfil.get("id")) == str(profile_id)
        ),
        None,
    )


def abrir_inscricao(*, identidade, edital_id, profile_id, correlation_id=""):
    """Abre o rascunho, ou devolve o que já existe (FR-029).

    Reabrir a mesma vaga leva à mesma Inscrição — a unicidade é por identidade, Edital e Perfil, em
    todo estado salvo a cancelada (190, FR-9208), e é o banco que a garante. Aqui a consulta vem
    antes para que o caminho comum não dependa de exceção.
    """
    versao = _versao_vigente(edital_id)
    conteudo = versao.content
    perfil = _perfil_publicado(conteudo, profile_id)
    if perfil is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    with command_context() as agora:
        nome_civil, nome_social = _travar_a_identidade(identidade)
        existente = _inscricao_existente(identidade, edital_id, profile_id)
        if existente is not None:
            return existente
        # A suspensão é lida aqui, dentro da transação, e não antes dela (194, FR-9623).
        suspensao = suspensao_aberta(edital_id)
        if not recebe_inscricoes(
            status=versao.edital.status, conteudo=conteudo, agora=agora, suspensao=suspensao
        ):
            raise recusa_do_recebimento(suspensao)
        try:
            # Savepoint próprio: sem ele, a violação de unicidade envenenaria a transação inteira
            # e nem a leitura seguinte seria possível. Duas requisições simultâneas do mesmo
            # convite — dois cliques, duas abas — chegam aqui juntas, e a promessa de FR-029 é que
            # as duas terminem na mesma inscrição, não que uma receba erro de servidor.
            with transaction.atomic():
                inscricao = Inscricao.objects.create(
                    identity_subject=identidade.subject,
                    edital=versao.edital,
                    profile_id=profile_id,
                    modality_id=modalidade_assumida(conteudo, profile_id),
                    # Lidos sob a trava, e não da sessão: um nome social informado noutra aba já
                    # vale aqui (243).
                    nome_civil=nome_civil,
                    nome_social=nome_social,
                    cpf=identidade.cpf,
                    cpf_normalizado=normalizar_cpf(identidade.cpf),
                    email=identidade.email,
                    # Nasce com o telefone da última inscrição da pessoa (206, FR-11011): o envio
                    # passou a exigi-lo, e exigir de novo o que ela já informou é o atrito que a
                    # `009` recusa. É ponto de partida, editável, e o Requerimento aberto em seguida
                    # já o recebe pela regra que a `029` tem.
                    telefone=telefone_de_partida(identidade.subject),
                    versao_reconhecida=versao,
                    created_at=agora,
                    **_residencia_ja_dita(identidade, conteudo),
                )
        except IntegrityError:
            return _inscricao_existente(identidade, edital_id, profile_id)
        record_event(
            actor=ator_do_candidato(identidade, versao.edital),
            permission=ABRIR,
            operation="CRIAR",
            aggregate=inscricao,
            now=agora,
            correlation_id=correlation_id,
        )
        return inscricao


def telefone_de_partida(identity_subject, *, exceto=None) -> str:
    """O telefone da inscrição enviada mais recente desta pessoa, ou `""` (206, FR-11011).

    **Pela identidade, e nunca pelo CPF** (FR-11012): duas identidades podem declarar o mesmo CPF —
    é o caso que a `182` instrui —, e o telefone de uma não pode aparecer na tela da outra.

    Só de inscrição **enviada ou cancelada**: o rascunho de outra vaga não é ato, e o que está nele
    pode ser um número pela metade que a pessoa abandonou. E só o que passa na validação de hoje —
    uma enviada de antes da `206` pode guardar um DDD que não existe, e oferecê-lo seria a tela
    sugerir um número que ela mesma recusa.
    """
    anteriores = Inscricao.objects.filter(
        identity_subject=identity_subject,
        status__in=[Inscricao.Status.SUBMETIDA, Inscricao.Status.CANCELADA],
    ).exclude(telefone="")
    if exceto is not None:
        anteriores = anteriores.exclude(pk=exceto.pk)
    # Uma dúzia de linhas no pior caso — as inscrições de uma pessoa —, e a validade é regra de
    # domínio, que o banco não sabe aplicar.
    for telefone in anteriores.order_by("-submitted_at", "-created_at", "-pk").values_list(
        "telefone", flat=True
    ):
        if telefone_serve_para_enviar(telefone):
            return telefone
    return ""


def _residencia_ja_dita(identidade, conteudo) -> dict:
    """O que a pessoa já respondeu sobre onde mora, para ela conferir em vez de repetir (205).

    Só na **criação**, e só quando o Edital pergunta aqui: preencher a cada abertura apagaria a
    correção dela, e preencher sem pergunta guardaria dado que ninguém pediu (FR-10918). O import é
    tardio pela razão do `_conferir_o_requerimento`: `requerimentos` já importa esta app.
    """
    if pergunta_do_municipio.onde_se_pergunta(conteudo) != pergunta_do_municipio.NA_INSCRICAO:
        return {}
    from processo_seletivo.requerimentos.application.residencia import declaracao_mais_recente

    return declaracao_mais_recente(identidade.subject).colunas()


def _travar_a_identidade(identidade):
    """Serializa a abertura de rascunho contra a retomada da reconciliação (FR-055, D-010).

    `Inscricao` não referencia a identidade por chave estrangeira — e não passa a referenciar, que
    a `010` tem proibição expressa de tocar naquele campo. Sem integridade referencial, nada
    impediria este rascunho de nascer entre a verificação de "identidade vazia" e o descarte dela,
    deixando uma inscrição órfã de uma identidade que deixou de existir.

    Os dois caminhos tomam **a mesma** linha, e é isso que os serializa. O custo é nulo aqui: a
    abertura de rascunho já é uma escrita, e já está numa transação.

    **E travar não basta: é preciso exigir que a linha exista.** Um `select_for_update` sobre um
    filtro que não casa com nada não trava nada. Se a retomada chegar primeiro, ela descarta a
    identidade e libera; a abertura então encontra zero linhas, não espera por ninguém, e cria a
    inscrição apontando para um `subject` que não é mais de ninguém. Foi o que o teste de
    concorrência encontrou. Exigir a linha fecha os dois lados: quem chega depois do descarte é
    recusado, e quem chega antes faz a retomada esperar e encontrar a inscrição.

    A exceção que existia aqui — deixar passar a identidade sem registro, da identificação por
    declaração — saiu junto com ela: toda identidade agora tem linha.
    """
    from processo_seletivo.identidade.models import CandidateIdentity

    travada = (
        CandidateIdentity.objects.select_for_update()
        .filter(subject=identidade.subject)
        .values_list("nome_civil", "nome_social")
        .first()
    )
    if travada is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    return travada


def _inscricao_existente(identidade, edital_id, profile_id):
    """A inscrição viva desta pessoa neste Perfil — e a cancelada não é viva (190, FR-9208).

    Sem a exclusão, quem cancelou para refazer no mesmo Perfil seria devolvido à cancelada em vez
    de ganhar rascunho novo: exatamente o caminho que a `190` existe para abrir.
    """
    return (
        Inscricao.objects.filter(
            identity_subject=identidade.subject, edital_id=edital_id, profile_id=profile_id
        )
        .exclude(status=Inscricao.Status.CANCELADA)
        .first()
    )


def gravar_dados(*, identidade, inscricao, dados, descartes_confirmados=(), correlation_id=""):
    """Grava os campos da tela, sem `Salvar` — e o descarte, quando houver, vai junto (FR-041).

    **Um comando, uma transação.** Mudar a modalidade e descartar o que ela torna inaplicável são
    a mesma decisão da pessoa, e separá-las em duas transações deixa o meio termo alcançável: a
    modalidade nova gravada com descarte pela metade, ou o descarte feito sobre uma gravação que
    não aconteceu. A Inscrição é travada, os dois efeitos acontecem juntos, e os arquivos só saem
    do disco depois do commit.

    **O descarte é o confirmado, e nada além.** A lista recomputada sob trava tem de coincidir com
    a que a pessoa viu; divergindo, a confirmação está velha e a gravação é recusada em vez de
    apagar o que ninguém confirmou.
    """
    versao = _versao_vigente(inscricao.edital_id)
    conteudo = versao.content
    with command_context() as agora:
        travada = _rascunho_travado(inscricao, conteudo, agora)
        modalidade = _modalidade_escolhida(conteudo, travada.profile_id, dados.get("modality_id"))
        inaplicaveis = _documentos_inaplicaveis(conteudo, travada, modalidade)
        if set(inaplicaveis) != {str(item) for item in descartes_confirmados}:
            raise DomainError(
                "discard_not_confirmed",
                "A lista de documentos a descartar mudou. Revise a alteração antes de confirmar.",
                409,
            )
        caminhos = []
        for documento in DocumentoSubmetido.objects.filter(
            inscricao=travada, requirement_id__in=inaplicaveis
        ):
            caminhos.append(documento.arquivo.name)
            qual = {"tamanho": documento.tamanho, "resumo": documento.content_hash}
            documento.delete()
            record_event(
                actor=ator_do_candidato(identidade, travada.edital),
                permission=REMOVER,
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
            modality_id=modalidade,
            # Confirmar os dados é reconhecer a versão que está na tela (FR-059a): o aviso de
            # Retificação passa a comparar com esta, e não volta a aparecer pela mesma alteração.
            versao_reconhecida=versao,
            **_campos_informados(dados),
            **_residencia_informada(conteudo, dados),
            **_grupo_informado(conteudo, dados),
            # Sempre, e não só quando vieram: confirmar a tela é reconhecer a versão, e o que ela
            # deixou de exigir não fica no rascunho (280, FR-18504).
            fatos_do_rascunho=_fatos_no_rascunho(conteudo, travada, dados.get("fatos") or {}),
        )
        travada.refresh_from_db()
        record_event(
            actor=ator_do_candidato(identidade, travada.edital),
            permission=GRAVAR,
            operation="GRAVAR",
            aggregate=travada,
            now=agora,
            correlation_id=correlation_id,
        )
        for caminho in caminhos:
            _apagar_depois_do_commit(caminho)
        return travada


def guardar_campos(*, identidade, inscricao, dados, antes=None, correlation_id="") -> dict:
    """Guarda o que a pessoa acabou de responder, sem ela avançar (275, FR-18007).

    **Não é `gravar_dados`.** Aquela confirma a tela inteira: reconhece a Retificação que está
    nela, grava a modalidade e leva junto o descarte. Nada disso pode acontecer enquanto a pessoa só
    passa de um campo a outro. Aqui entra o que veio, e mais nada: uma aba antiga não devolve ao
    banco o que outra já mudou.

    `antes` diz, por campo, os valores que a tela sabia poderem estar guardados quando a pessoa
    respondeu. Encontrado outro, alguém respondeu depois — este pedido é que se atrasou —, e o campo
    fica como está. Devolve os que ficaram, com o valor guardado. Conferido sob a trava, e sem
    relógio: o do aparelho anda para trás.
    """
    desconhecidos = set(dados) - {"telefone", "grupo_id", "residencia", "fatos"}
    if desconhecidos:
        raise TypeError(f"Campos que só se confirmam ao avançar: {sorted(desconhecidos)}")
    dados = dict(dados)
    conteudo = _versao_vigente(inscricao.edital_id).content
    with command_context() as agora:
        travada = _rascunho_travado(inscricao, conteudo, agora)
        superados = {}
        antes = dict(antes or {})
        fatos, superados_dos_fatos = _fatos_sem_os_superados(
            conteudo, travada, dados.pop("fatos", {}), antes.pop("fatos", {})
        )
        for campo, possiveis in antes.items():
            guardado = str(getattr(travada, campo) or "")
            # Sem nada guardado, não há resposta mais nova a proteger.
            if guardado and possiveis and guardado not in {*possiveis, str(dados.get(campo) or "")}:
                superados[campo] = guardado
        dados = {campo: valor for campo, valor in dados.items() if campo not in superados}
        mudam = {
            campo: valor
            for campo, valor in {
                **_campos_informados(dados),
                **_residencia_informada(conteudo, dados),
                **_grupo_informado(conteudo, dados),
                **(
                    {"fatos_do_rascunho": _fatos_no_rascunho(conteudo, travada, fatos)}
                    if fatos
                    else {}
                ),
            }.items()
            if getattr(travada, campo) != valor
        }
        if superados_dos_fatos:
            superados["fatos"] = superados_dos_fatos
        if not mudam:
            return superados
        compare_and_swap(
            Inscricao.objects, pk=travada.pk, expected_revision=travada.revision, **mudam
        )
        record_event(
            actor=ator_do_candidato(identidade, travada.edital),
            permission=GRAVAR,
            operation="GRAVAR",
            aggregate=travada,
            now=agora,
            correlation_id=correlation_id,
        )
        return superados


def _campos_informados(dados) -> dict:
    """Só o que veio é gravado.

    Sobrescrever o que não foi informado é o defeito silencioso desta camada: uma chamada que só
    muda a modalidade apagaria nome, CPF e e-mail, e a tela seguinte mostraria os campos vazios
    sem que nada tivesse falhado.
    """
    campos = {}
    if "nome" in dados:
        # `nome` é como a pessoa é tratada, e gravá-lo aqui poria o social no lugar do civil (243).
        raise TypeError("Informe `nome_civil`.")
    for chave in ("nome_civil", "cpf", "email", "telefone"):
        if chave in dados:
            campos[chave] = dados[chave] or ""
    if "cpf" in dados:
        campos["cpf_normalizado"] = normalizar_cpf(dados["cpf"] or "")
    return campos


def _fatos_no_rascunho(conteudo, inscricao, informados) -> dict:
    """Os dados do Edital como ficam no rascunho: os que ainda valem, com os que vieram por cima.

    Vazio apaga — a pessoa limpou o campo e seguiu —, e o que não passa na conferência não entra nem
    apaga: quem chama já disse por quê, e o último valor bom continua lá (280, D-002).
    """
    exigidos = fatos_do_edital.do_perfil(conteudo, inscricao.profile_id)
    ficam = fatos_do_edital.ainda_valem(exigidos, inscricao.fatos_do_rascunho)
    for chave, valor in informados.items():
        if not valor:
            ficam.pop(chave, None)
    return {**ficam, **fatos_do_edital.para_guardar(exigidos, informados)}


def _fatos_sem_os_superados(conteudo, inscricao, informados, antes):
    """A regra de `guardar_campos` para o pedido atrasado, dado a dado (275, D-005; 280)."""
    guardados = fatos_do_edital.ainda_valem(
        fatos_do_edital.do_perfil(conteudo, inscricao.profile_id), inscricao.fatos_do_rascunho
    )
    ficam, superados = {}, {}
    for chave, valor in informados.items():
        guardado = guardados.get(chave, {}).get("valor", "")
        possiveis = antes.get(chave) or []
        if guardado and possiveis and guardado not in {*possiveis, valor}:
            superados[chave] = guardado
        else:
            ficam[chave] = valor
    return ficam, superados


def _residencia_informada(conteudo, dados) -> dict:
    """A resposta sobre onde mora, conferida — e só quando este Edital a pergunta aqui (205).

    O valor que chegar sem pergunta é ignorado, e não recusado (FR-10918): um `POST` antigo ou
    montado à mão não pode gravar dado que o Edital não pediu, nem impedir o resto da gravação.
    """
    if (
        "residencia" not in dados
        or pergunta_do_municipio.onde_se_pergunta(conteudo) != pergunta_do_municipio.NA_INSCRICAO
    ):
        return {}
    informada = dados["residencia"]
    return residencia.ler(informada.get("estado"), informada.get("municipio")).colunas()


def _grupo_informado(conteudo, dados) -> dict:
    """O grupo de prioridade marcado na tela — só num Edital que os declara (204, FR-10807).

    **O vazio se guarda, e não se recusa**: quem ainda não escolheu pode sair e voltar, e a troca de
    modalidade submete o formulário sozinha. Quem exige a escolha é o envio
    (`_grupo_escolhido`). O valor que chegar sem que o Edital tenha grupos é ignorado, como o do
    município (205).
    """
    if "grupo_id" not in dados or not grupos_de_prioridade.tem_grupos(conteudo):
        return {}
    grupo_id = dados["grupo_id"]
    return {"grupo_id": _grupo_escolhido(conteudo, grupo_id) if grupo_id else None}


def _grupo_escolhido(conteudo, grupo_id):
    """O grupo com que a inscrição concorre, ou `None` num Edital sem grupos (204, FR-10807).

    **Campo próprio, e não Modalidade** (FR-10804, FR-10810): num Edital com os dois, a pessoa
    escolhe os dois, e nenhum responde pelo outro. É aqui que a regra vale para o `POST` montado à
    mão; a tela só oferece os grupos do Edital.
    """
    if not grupos_de_prioridade.tem_grupos(conteudo):
        return None
    if not grupo_id:
        raise DomainError("group_required", FALTA_ESCOLHER_O_GRUPO, 422)
    if not grupos_de_prioridade.escolha_valida(conteudo, grupo_id):
        raise DomainError(
            "group_not_available",
            "O grupo escolhido não é deste Edital. Escolha de novo em qual grupo você concorre.",
            422,
        )
    return str(grupo_id)


def _documentos_inaplicaveis(conteudo, inscricao, modalidade_nova) -> list[str]:
    """Os requisitos já enviados que a modalidade nova deixaria de exigir.

    **Só quando a modalidade muda.** Um requisito que a Retificação removeu ou restringiu também
    fica inaplicável, e apagá-lo aqui seria apagar arquivo em silêncio a cada `Continuar` — sem
    que a pessoa tivesse mudado nada. A reconciliação por Retificação é decisão explícita e
    pertence ao aviso da entrega 5 (FR-059).
    """
    if str(modalidade_nova or "") == str(inscricao.modality_id or ""):
        return []
    depois = {
        str(requisito["id"])
        for requisito in aplicaveis(
            conteudo,
            profile_id=str(inscricao.profile_id),
            modality_id=str(modalidade_nova) if modalidade_nova else None,
        )
    }
    return [
        str(documento.requirement_id)
        for documento in DocumentoSubmetido.objects.filter(inscricao=inscricao)
        if str(documento.requirement_id) not in depois
    ]


def _modalidade_escolhida(conteudo, profile_id, modality_id):
    """Qual modalidade fica gravada — e quando a ausência dela é recusa.

    Quatro casos, e a diferença entre eles é o que separa "não perguntar o óbvio" de "aceitar
    inscrição incompleta":

    - **nenhuma publicada**: não há o que escolher, e escolher seria inventar (FR-039);
    - **a ampla sem Modalidade ao lado das declaradas**: a ausência de modalidade **é** a escolha
      da ampla concorrência, e é a resposta de quem não marcou cota (FR-039; DP-14);
    - **uma publicada, e nenhuma ampla ao lado**: é assumida, com ou sem envio do formulário — a
      pergunta não existe;
    - **duas ou mais, sem a ampla sem Modalidade**: a escolha é obrigatória. Deixar em branco
      pareceria inofensivo e não é: a aplicabilidade dos documentos depende dela, e o candidato
      deixaria de receber o que a sua modalidade exige, sem que nada acusasse (FR-040).

    A tela só oferece as do Perfil; esta função é o que responde ao POST forjado, e é onde a regra
    vale. Identificador de outro Perfil é recusado nos dois casos em que há escolha.
    """
    modalidades = modalidades_publicadas(conteudo, profile_id)
    if not modalidades:
        return None
    ampla = oferece_a_ampla_sem_modalidade(conteudo, profile_id)
    if len(modalidades) == 1 and not ampla:
        return str(modalidades[0]["id"])
    if not modality_id:
        if ampla:
            return None
        raise DomainError(
            "modality_required",
            "Escolha como você concorre nesta vaga.",
            422,
        )
    if str(modality_id) not in {str(modalidade["id"]) for modalidade in modalidades}:
        raise DomainError(
            "modality_not_available",
            "A modalidade escolhida não é deste Perfil.",
            422,
        )
    return str(modality_id)


# ---------------------------------------------------------------------------
# Documentos do rascunho (entrega 4)
# ---------------------------------------------------------------------------

ANEXAR = "inscricao:anexar"
REMOVER = "inscricao:remover"


def requisitos_da_inscricao(conteudo, inscricao) -> list[dict]:
    """Os requisitos que valem para **esta** inscrição, e nenhum além (FR-040).

    A aplicabilidade é função pura sobre o conteúdo publicado e vive no domínio dos Editais, junto
    da regra que a declara. Chamá-la daqui é o que garante que a tela, o envio e a submissão
    respondam a mesma coisa — três leituras da mesma função, e não três interpretações.
    """
    return aplicaveis(
        conteudo,
        profile_id=str(inscricao.profile_id),
        modality_id=None if inscricao.modality_id is None else str(inscricao.modality_id),
    )


def _requisito_aplicavel(conteudo, inscricao, requirement_id):
    return next(
        (
            requisito
            for requisito in requisitos_da_inscricao(conteudo, inscricao)
            if str(requisito.get("id")) == str(requirement_id)
        ),
        None,
    )


def _rascunho_travado(inscricao, conteudo, agora):
    """A Inscrição relida sob trava, e as recusas conferidas sobre o estado **de agora**.

    Sem a releitura, o estado vem do objeto que a view carregou antes: uma requisição que começou
    antes do envio alteraria arquivos depois dele, porque a checagem responderia por um `status`
    obsoleto. A trava também serializa duas requisições do mesmo candidato — dois envios, ou um
    envio e uma mudança de modalidade — em vez de deixá-las se atropelarem.
    """
    # O JOIN traz o Edital somente para leitura. Restringir a trava ao rascunho evita o deadlock
    # com o bloqueio compartilhado do Processo tomado por submissões concorrentes (182, FR-8414).
    travada = (
        Inscricao.objects.select_for_update(of=("self",))
        .select_related("edital")
        .get(pk=inscricao.pk)
    )
    # Lida depois da trava: uma suspensão publicada antes desta leitura já vale aqui (194, FR-9623).
    # O envio, que trava também o Processo, fica serializado com o ato (T-006).
    suspensao = suspensao_aberta(travada.edital_id)
    if not recebe_inscricoes(
        status=travada.edital.status, conteudo=conteudo, agora=agora, suspensao=suspensao
    ):
        raise recusa_do_recebimento(suspensao)
    if travada.status != Inscricao.Status.RASCUNHO:
        raise DomainError(
            "submission_is_final", "Uma inscrição enviada não aceita alterações.", 409
        )
    return travada


def _apagar_depois_do_commit(caminho):
    """O arquivo sai do disco **só** quando o banco confirma.

    O sistema de arquivos não participa da transação: apagar antes do commit significa que um
    rollback devolve o registro apontando para um arquivo que não existe mais. Adiar é o que faz
    o disco seguir o banco, e não o contrário.
    """
    if not caminho:
        return
    armazenamento = ArmazenamentoPrivado()
    after_commit(lambda: armazenamento.delete(caminho))


def anexar_documento(*, identidade, inscricao, requirement_id, arquivo, correlation_id=""):
    """Guarda um arquivo para um requisito — imediatamente, e sem `Salvar` (FR-041).

    Três recusas antes de qualquer escrita, e a ordem importa: fora do período não se anexa nada;
    requisito que não se aplica àquela inscrição não é aceito **ainda que a tela nunca o tenha
    oferecido** (FR-044); e o arquivo é conferido por conteúdo antes de tocar o disco.

    **A ordem entre disco e banco também é regra.** O arquivo novo é escrito primeiro e removido
    no `except` se a transação não chegar ao fim; o registro é atualizado no lugar, sem apagar e
    reinserir; e o arquivo anterior só sai do disco depois do commit. As três coisas juntas são o
    que impede um rollback deixar registro apontando para arquivo inexistente — ou arquivo órfão
    que ninguém mais alcança.
    """
    versao = _versao_vigente(inscricao.edital_id)
    conteudo = versao.content
    with command_context() as agora:
        travada = _rascunho_travado(inscricao, conteudo, agora)
        if _requisito_aplicavel(conteudo, travada, requirement_id) is None:
            raise DomainError("not_found", "Recurso não encontrado.", 404)
        aceitar(
            arquivo,
            nome_original=arquivo.name,
            limite_em_bytes=settings.ARQUIVOS_CANDIDATOS_LIMITE_BYTES,
        )
        conteudo_hash = resumo(arquivo)
        documento = DocumentoSubmetido.objects.filter(
            inscricao=travada, requirement_id=requirement_id
        ).first() or DocumentoSubmetido(inscricao=travada, requirement_id=requirement_id)
        caminho_anterior = documento.arquivo.name if documento.pk else ""
        documento.arquivo.save(arquivo.name, arquivo, save=False)
        caminho_novo = documento.arquivo.name
        try:
            documento.nome_original = arquivo.name[:255]
            documento.tamanho = arquivo.size
            documento.content_hash = conteudo_hash
            documento.uploaded_at = agora
            documento.save()
            record_event(
                actor=ator_do_candidato(identidade, travada.edital),
                permission=ANEXAR,
                operation="ANEXAR",
                aggregate=travada,
                now=agora,
                correlation_id=correlation_id,
                # O requisito atendido, e **não** o nome do arquivo: nome de arquivo carrega dado
                # pessoal com frequência, e a auditoria não precisa dele para responder o que
                # aconteceu (FR-078).
                reason=f"requisito {requirement_id}",
                # Qual arquivo, sem dizer o nome (235, FR-13752): substituído, a linha e o arquivo
                # somem, e só o evento conta que o primeiro existiu.
                detalhe={"tamanho": documento.tamanho, "resumo": conteudo_hash},
            )
        except Exception:
            ArmazenamentoPrivado().delete(caminho_novo)
            raise
        if caminho_anterior and caminho_anterior != caminho_novo:
            _apagar_depois_do_commit(caminho_anterior)
        return documento


def remover_documento(*, identidade, inscricao, requirement_id, correlation_id=""):
    versao = _versao_vigente(inscricao.edital_id)
    with command_context() as agora:
        travada = _rascunho_travado(inscricao, versao.content, agora)
        documento = DocumentoSubmetido.objects.filter(
            inscricao=travada, requirement_id=requirement_id
        ).first()
        if documento is None:
            raise DomainError("not_found", "Recurso não encontrado.", 404)
        caminho = documento.arquivo.name
        qual = {"tamanho": documento.tamanho, "resumo": documento.content_hash}
        documento.delete()
        record_event(
            actor=ator_do_candidato(identidade, travada.edital),
            permission=REMOVER,
            operation="REMOVER",
            aggregate=travada,
            now=agora,
            correlation_id=correlation_id,
            reason=f"requisito {requirement_id}",
            detalhe=qual,
        )
        # Depois do commit: se a transação voltar atrás, o registro volta — e o arquivo precisa
        # continuar lá para que ele não aponte para o vazio.
        _apagar_depois_do_commit(caminho)


def descartes_por_mudanca_de_modalidade(conteudo, inscricao, modality_id) -> list[dict]:
    """O que deixaria de ser exigido se a modalidade mudasse — e por isso seria descartado.

    Existe para que a confirmação possa **enumerar** o que se perde antes de perder (FR-031).
    Descartar em silêncio e reaproveitar em silêncio são os dois erros simétricos; a lista é o que
    permite não cometer nenhum dos dois.

    **A modalidade comparada é a que `gravar_dados` vai gravar, e não a que veio no formulário.**
    A tela de Modalidade única não tem o campo, e o vazio que chega dela era comparado como se
    fosse a ampla: quem já enviara o documento da cota via a confirmação de um descarte que a
    gravação, assumindo a cota, não fazia — e confirmar dava `discard_not_confirmed`, sem saída
    (A-14.1 da DP-14; FR-031, FR-041). A recusa do que não se pode gravar é de `gravar_dados`, e
    aqui não há descarte a anunciar para ela.
    """
    try:
        modality_id = _modalidade_escolhida(conteudo, inscricao.profile_id, modality_id)
    except DomainError:
        return []
    if str(modality_id or "") == str(inscricao.modality_id or ""):
        return []
    depois = {
        str(requisito["id"])
        for requisito in aplicaveis(
            conteudo,
            profile_id=str(inscricao.profile_id),
            modality_id=str(modality_id) if modality_id else None,
        )
    }
    enviados = {
        str(documento.requirement_id): documento
        for documento in DocumentoSubmetido.objects.filter(inscricao=inscricao)
    }
    por_id = {
        str(requisito["id"]): requisito for requisito in conteudo.get("documentRequirements") or []
    }
    return [
        {
            "id": requirement_id,
            "requisito": por_id.get(requirement_id, {}).get("name", ""),
            "arquivo": documento.nome_original,
        }
        for requirement_id, documento in enviados.items()
        if requirement_id not in depois
    ]
