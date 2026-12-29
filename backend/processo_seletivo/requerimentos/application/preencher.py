"""Abrir, gravar e enviar o Requerimento de Matrícula — os três sob a política do domínio.

**A recusa é do comando, e a tela apenas a antecipa.** A Constituição, no Princípio IV: *"Validações
no frontend PODEM melhorar a experiência, mas **NÃO são fronteira de segurança**"*. Um `POST` que
chegue sem passar pela tela encontra aqui a mesma recusa que ela anuncia.

**Uma trava só, e a escolha custou um deadlock para ser feita.**

`FOR SHARE` no **Processo Seletivo** impede que um desfecho de convocação seja gravado entre a
leitura da chamada em aberto e o commit do envio: os comandos da `019` passam por
`comando_de_comissao`, que trava o Processo com `select_for_update`. Sem compartilhar essa linha, o
envio confirmaria sobre uma chamada que outra transação já fechou — um requerimento válido
pendurado num fato que já não existia.

**E por que *não* há trava no Edital.** A primeira redação tomava as duas, na crença de que só a
trava do Edital impediria um par incoerente: `versao_aceita` apontando uma versão e
`declaracao_hash` resumindo o texto de outra. Duas coisas mudaram isso.

A primeira é que o par deixou de poder divergir. O resumo passou a ser calculado a partir do
**mesmo objeto de versão** que se grava — `declaracao_publicada(versao.content)` —, e não de um
texto recebido no `POST`. Uma Retificação publicada entre a leitura e a gravação faz o requerimento
registrar a versão que a pessoa **leu e aceitou**, com o resumo do texto daquela versão. Isso é
coerente, e é mais verdadeiro do que bloquear a Retificação: o que a `SC-129` pede é reconstituir o
texto que a pessoa leu, não o texto de hoje.

A segunda é que as duas travas juntas produziam *deadlock* real, e não teórico. Este repositório tem
**duas ordens de travamento incompatíveis**: `comando_de_comissao` toma o Processo e depois o
Edital; `replace_draft` e a publicação tomam o Edital com o Processo na mesma consulta. Quem pedisse
as duas linhas deadlockaria contra uma das duas, em qualquer ordem que escolhesse — e o preço, para
o candidato, é um erro interno no envio. Esta feature foi a primeira a precisar das duas, e o teste
de corrida da T036 reproduziu o defeito nas duas ordens antes de esta redação existir.

**A divergência de ordens entre aqueles dois caminhos fica registrada como achado**, e não vira
escopo desta feature: nenhum comando anterior pedia as duas linhas, e ninguém sofria com isso.

`FOR SHARE` e não `FOR UPDATE`: candidatos não se bloqueiam entre si, e ela conflita com o
`FOR UPDATE` de quem registra o desfecho.
"""

import hashlib
import unicodedata

from django.db import IntegrityError, connection, transaction
from django.utils import timezone

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.convocacao.application.selectors import chamada_em_aberto
from processo_seletivo.inscricoes.application.rascunho import ator_do_candidato
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.processos.domain.finalizacao import (
    PROCESSO_FINAL,
    recusa_do_processo_em_estado_final,
)
from processo_seletivo.processos.models import ProcessoSeletivo
from processo_seletivo.requerimentos.application import residencia
from processo_seletivo.requerimentos.application.exigencia import (
    versao_vigente,
    vigente_de,
    vigentes,
)
from processo_seletivo.requerimentos.domain import (
    declaracao,
    disponibilidade,
    endereco,
    menoridade,
    nomes,
    rotulos,
)
from processo_seletivo.requerimentos.models import RequerimentoDeMatricula
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context

# Os campos que a pessoa declara. A lista fechada mora aqui porque é ela que separa o que o
# formulário aceita do que alguém poderia tentar gravar por um `POST` montado à mão.
CAMPOS_DECLARADOS = (
    "data_de_nascimento",
    "municipio_natal",
    "uf_natal",
    "nacionalidade",
    "pais_da_nacionalidade",
    "sexo",
    "cor_raca",
    "estado_civil",
    "emancipado",
    "responsavel_nome",
    "responsavel_cpf",
    "responsavel_vinculo",
    "responsavel_telefone",
    "nome_da_mae",
    "nome_do_pai",
    "rg",
    "rg_orgao_emissor",
    "rg_expedido_em",
    "titulo_eleitoral",
    "zona_eleitoral",
    "secao_eleitoral",
    "telefone_celular",
    "necessidade_especifica",
    # A soma da família (`renda_familiar_faixa`) saiu com a `242`: não se pergunta mais, e por não
    # estar aqui também não se copia para a frente (FR-14432).
    "renda_por_pessoa_faixa",
    "cep",
    "logradouro",
    "numero",
    "complemento",
    "bairro",
    "municipio",
    "uf",
    "codigo_ibge",
    "endereco_conferido_por_referencia",
)

# **Os dois derivados nunca vêm da tela.** O código IBGE porque a `FR-388` o proíbe; a marca de
# conferência porque ela **afirma** que a referência confirmou a localidade, e quem afirma é quem
# conferiu. Aceitar qualquer um dos dois do formulário permitiria plantá-los por um `POST` montado
# à mão — e a marca plantada faria a tela abrir o campo que deveria estar fechado.
DERIVADOS = ("codigo_ibge", "endereco_conferido_por_referencia")
CAMPOS_DA_TELA = tuple(campo for campo in CAMPOS_DECLARADOS if campo not in DERIVADOS)


def _travar(inscricao):
    """A linha que este ato precisa que não mude debaixo dele — e o status dela, lido sob a trava.

    **O status volta porque é a trava que o torna verdadeiro** (FR-373 da `029`, revista). Encerrar
    ou cancelar o Processo grava esta mesma linha, e o `FOR SHARE` a impede de mudar até o commit:
    o status lido aqui é o que vale para o ato inteiro. Lido antes, de um objeto carregado pela
    view, um encerramento entre a leitura e o commit deixaria passar o envio que ele fecha.

    Fora do PostgreSQL não há trava, e é honesto que não haja: o SQLite serializa a escrita
    inteira, e as corridas que ela impede não existem lá. O status é lido do mesmo jeito.
    """
    if connection.vendor != "postgresql":
        return (
            ProcessoSeletivo.objects.filter(editais__id=inscricao.edital_id)
            .values_list("status", flat=True)
            .first()
        )
    with connection.cursor() as cursor:
        # **Uma linha só.** Pedir também o Edital deadlockaria contra uma das duas ordens de
        # travamento que já convivem neste repositório — a razão inteira está no topo do módulo.
        cursor.execute(
            "SELECT p.status FROM processos_processoseletivo p "
            "JOIN processos_edital e ON e.processo_id = p.id WHERE e.id = %s FOR SHARE",
            [str(inscricao.edital_id)],
        )
        linha = cursor.fetchone()
    return linha[0] if linha else None


def _travar_para_enviar(inscricao):
    """A trava do Processo e a da Inscrição, com a recusa de quem renunciou (208, FR-11233).

    **A da Inscrição existe pela renúncia**, que toma as duas nesta mesma ordem: sem ela, o
    requerimento e a renúncia da mesma pessoa, em duas abas, passariam os dois.
    """
    from processo_seletivo.convocacao.application.renuncia import recusar_envio

    status = _travar(inscricao)
    Inscricao.objects.select_for_update().only("id").get(pk=inscricao.pk)
    recusar_envio(inscricao.pk)
    return status


def _conteudo(inscricao):
    return versao_vigente(inscricao)


def apurar(inscricao, conteudo=None, *, status_do_processo=None):
    """A política, com a chamada em aberto e o requerimento injetados — nunca lidos pelo domínio.

    **A chamada é consultada em dois casos, e o segundo faltava.** Para *abrir* no momento na
    convocação — e para *corrigir* um requerimento **já enviado**, seja qual for o momento.

    A primeira redação só consultava no momento na convocação, e com isso quem declarou **na
    inscrição** nunca recebia *conferir e atualizar* ao ser convocado. É exatamente o cenário de
    dado envelhecido que a `FR-410` e o `R-2` existem para mitigar: quem preencheu em março e é
    chamado em setembro pode ter mudado de endereço, e a coleta antecipada é o que torna isso
    provável.

    Fora desses dois casos a consulta não é paga: ler a fila de chamada para descartá-la seria
    custo em toda tela de preenchimento, que é a mais visitada.

    **O status do Processo, só onde ele fecha alguma coisa** (FR-373 e FR-408 da `029`, revistas):
    no momento *na convocação*, com chamada em aberto. Os comandos o passam lido sob a trava
    (`_travar`); as telas não o passam, e ele sai da Inscrição que elas já leram.
    """
    if conteudo is None:
        conteudo = _conteudo(inscricao).content
    momento = disponibilidade.momento_declarado(conteudo)
    vigente = vigente_de(inscricao)
    ja_enviado = vigente is not None and vigente.status == nomes.ENVIADO
    # **O sucessor em rascunho também precisa da chamada** (189, FR-9122): é o legado da
    # atualização em dois atos, e quem o autoriza é a convocação, em qualquer momento declarado.
    sucessor = vigente is not None and vigente.requerimento_anterior_id is not None
    precisa_da_chamada = momento == nomes.NA_CONVOCACAO or ja_enviado or sucessor
    chamada = chamada_em_aberto(inscricao) if precisa_da_chamada else None
    if chamada is not None:
        # **Quem renunciou já respondeu à chamada** (208, FR-11233): ela não abre nem autoriza mais
        # nada, embora só deixe de estar em aberto quando a comissão registrar.
        from processo_seletivo.convocacao.application.renuncia import valida

        chamada = None if valida(inscricao.pk) is not None else chamada
    encerrada = (
        momento == nomes.NA_INSCRICAO
        and not ja_enviado
        and not sucessor
        and not _inscricao_recebe_envio(inscricao, conteudo)
    )
    return disponibilidade.apurar(
        conteudo,
        chamada_em_aberto=chamada,
        requerimento=vigente,
        prazo_decorrido=_prazo_da_chamada_decorrido(chamada),
        estado_final_do_processo=_estado_final_do_processo(
            inscricao, momento, chamada, status_do_processo
        ),
        inscricao_encerrada=encerrada,
        fechamento=_fechamento(inscricao, conteudo) if encerrada else None,
    )


def _fechamento(inscricao, conteudo):
    """Por que a inscrição não pode ser enviada: a mesma leitura do rascunho fechado (194)."""
    from django.utils import timezone

    from processo_seletivo.inscricoes.application.suspensao import (
        fechamento_do_rascunho,
        suspensao_aberta,
    )
    from processo_seletivo.inscricoes.domain.periodo import periodo_de_inscricoes

    periodo = periodo_de_inscricoes(
        conteudo, timezone.now(), suspensao=suspensao_aberta(inscricao.edital_id)
    )
    return fechamento_do_rascunho(inscricao.edital, periodo)


def _inscricao_recebe_envio(inscricao, conteudo):
    """A inscrição ainda pode ser enviada? (189, FR-9124, decisão D-002 da pesquisa.)

    **A mesma pergunta que fecha o rascunho da inscrição**, e não uma releitura do período:
    `recebe_inscricoes` junta o estado do Edital e o período do conteúdo vigente, e por isso uma
    Retificação que prorroga o período reabre as duas coisas juntas, sem passo próprio. Uma segunda
    regra aqui divergiria da da inscrição na primeira Retificação.

    **O estado é relido do banco**, e não do objeto que a view carregou: o Edital encerrado ou a
    inscrição enviada entre a leitura da tela e o ato são exatamente o que esta pergunta existe
    para ver.
    """
    from django.utils import timezone

    from processo_seletivo.inscricoes.application.suspensao import suspensao_aberta
    from processo_seletivo.inscricoes.domain.periodo import recebe_inscricoes

    lido = (
        Inscricao.objects.filter(pk=inscricao.pk)
        .values_list("status", "edital__status", "edital_id")
        .first()
    )
    if lido is None or lido[0] != Inscricao.Status.RASCUNHO:
        return False
    return recebe_inscricoes(
        status=lido[1],
        conteudo=conteudo,
        agora=timezone.now(),
        suspensao=suspensao_aberta(lido[2]),
    )


def _estado_final_do_processo(inscricao, momento, chamada, status_do_processo):
    """O status do Processo quando ele é final e fecha o Requerimento; `""` nos demais casos.

    **Nos dois momentos, desde a `189`** (FR-9125). A decisão de 04/11/2026 alcançou só *na
    convocação* e deixou pendente o *na inscrição*; o usuário a tomou em 15/12/2026: em estado
    final, somente leitura, em qualquer momento.

    **Na convocação, só com chamada**: sem ela, a política já não admite escrita, e ler o Processo
    seria consulta paga para nada.
    """
    if momento == nomes.NA_CONVOCACAO and chamada is None:
        return ""
    if momento not in nomes.MOMENTOS:
        return ""
    if status_do_processo is None:
        status_do_processo = inscricao.edital.processo.status
    return status_do_processo if status_do_processo in PROCESSO_FINAL else ""


def _prazo_da_chamada_decorrido(chamada):
    """**Um prazo só por chamada**, para documentos e requerimento (115, FR-3622; FR-374 revista).

    A leitura é a mesma que admite o não atendimento (`019`): sem envio da comunicação o prazo não
    corre, e sem vencimento não há o que decorrer. Não há segunda contagem — que era o que a
    redação anterior da FR-374 temia.
    """
    if chamada is None:
        return False
    from django.utils import timezone

    from processo_seletivo.convocacao.application.documentos import prazo_decorrido

    return prazo_decorrido(chamada, agora=timezone.now())


def _recusar_escrita_fechada(apurado):
    """O Processo em estado final e o prazo decorrido — **nesta ordem**.

    Com os dois juntos vale o Processo, como nos documentos da convocação (D-015 e D-020 da `118`):
    dizer a quem não pode mais enviar que *"a comissão vai decidir"* prometeria um ato que o
    Processo encerrado já não admite.

    **A recusa do Processo é a mesma dos documentos e do desfecho** (FR-373 da `029`, revista):
    `recusa_do_processo_em_estado_final`, e não uma frase própria desta app.
    """
    if apurado.fechado_pelo_processo:
        raise recusa_do_processo_em_estado_final()
    if apurado.inscricao_encerrada:
        # **A recusa do rascunho da inscrição**, com o mesmo código e a mesma frase (189,
        # FR-9124): é a mesma pergunta, e a pessoa leria duas respostas para o mesmo fato.
        raise DomainError("registration_closed", "Esta seleção não está recebendo inscrições.", 409)
    _recusar_prazo_decorrido(apurado)


def _recusar_prazo_decorrido(apurado):
    if not apurado.prazo_decorrido:
        return
    from processo_seletivo.convocacao.application.documentos import frase_do_prazo_decorrido
    from processo_seletivo.convocacao.domain import nomes as nomes_da_convocacao

    raise DomainError(
        nomes_da_convocacao.PRAZO_DA_CONVOCACAO_DECORRIDO,
        frase_do_prazo_decorrido(apurado.chamada),
        409,
    )


def _exigir_disponibilidade(inscricao, conteudo, status_do_processo):
    apurado = apurar(inscricao, conteudo, status_do_processo=status_do_processo)
    if not apurado.exigido:
        raise DomainError(
            nomes.NAO_EXIGIDO, "Este certame não pede Requerimento de Matrícula.", 404
        )
    if not apurado.disponivel:
        raise DomainError(
            nomes.INDISPONIVEL,
            "O Requerimento de Matrícula ficará disponível na sua convocação.",
            409,
        )
    _recusar_escrita_fechada(apurado)
    return apurado


def _anterior_da_identidade(inscricao):
    """O último requerimento **enviado** desta pessoa, em qualquer certame (`FR-377`).

    Da mesma **identidade**, e não da mesma Inscrição: é o que faz a cópia atravessar Editais e
    anos. Quem já se matriculou antes confere o que declarou; não redigita.
    """
    return residencia.ultimo_requerimento_enviado(
        inscricao.identity_subject, exceto_da_inscricao=inscricao
    )


def _copiar_para_a_frente(inscricao):
    """O que o rascunho novo já sabe — por **cópia**, nunca por referência (`D-005`).

    Editar o novo não pode alcançar o anterior: o requerimento de 2024 continua dizendo o que dizia
    em 2024. É a diferença entre reaproveitar e compartilhar, e é ela que mantém o passado
    reproduzível.

    Sem requerimento anterior, o telefone vem da **Inscrição** — que congelou na submissão e pode
    ter meses, e por isso entra como ponto de partida a confirmar, nunca como verdade (`FR-379`).

    **A nacionalidade é traduzida na cópia, e o anterior fica intacto** (`031`, `D-008`). O campo
    foi texto livre até 18/09/2026, e um `Brasileira` copiado ao pé da letra para uma lista fechada
    produz um rascunho com valor que o `<select>` não tem: a tela abre com o campo em branco, a
    pessoa acha que nunca declarou, e o reaproveitamento que esta função existe para oferecer vira
    um campo a preencher de novo. Traduzir **na cópia** é o único lugar em que a conversão cabe —
    o requerimento enviado é imutável, e reescrevê-lo apagaria o que a pessoa declarou.
    """
    anterior = _anterior_da_identidade(inscricao)
    if anterior is None:
        return {
            "telefone_celular": inscricao.telefone,
            "data_de_nascimento": nascimento_do_cadastro(inscricao),
            **_endereco_pela_inscricao(inscricao, None),
        }
    copiado = {campo: getattr(anterior, campo) for campo in CAMPOS_DECLARADOS}
    copiado["telefone_celular"] = anterior.telefone_celular or inscricao.telefone
    copiado["nacionalidade"] = _nacionalidade_na_lista(anterior.nacionalidade)
    copiado["data_de_nascimento"] = anterior.data_de_nascimento or nascimento_do_cadastro(inscricao)
    copiado.update(_endereco_pela_inscricao(inscricao, anterior))
    return copiado


def _endereco_pela_inscricao(inscricao, anterior) -> dict:
    """O município dito numa inscrição depois do último requerimento (205, FR-10922, FR-10923).

    - **O mesmo município**: nada muda, e o endereço anterior vem completo.
    - **Outro**: a pessoa se mudou, e a rua de antes não é a de agora. Vêm só o município e o estado
      que ela disse; CEP, logradouro e o resto ficam em branco. O código do IBGE e a conferência
      também: quem os afirma é a referência do CEP, e ainda não há CEP (`FR-388`).
    """
    dito = residencia.municipio_dito_na_inscricao(
        inscricao.identity_subject, depois_de=anterior.enviado_em if anterior else None
    )
    if dito is None or (
        anterior is not None
        and residencia.mesmo_lugar(dito, uf=anterior.uf, nome=anterior.municipio)
    ):
        return {}
    return {
        **dict.fromkeys(
            ("cep", "logradouro", "numero", "complemento", "bairro", "codigo_ibge"), ""
        ),
        "endereco_conferido_por_referencia": False,
        "municipio": dito.nome,
        "uf": dito.uf,
    }


def municipio_veio_da_inscricao(requerimento) -> bool:
    """A tela diz a origem enquanto só o município está preenchido (205, contrato de telas, 4).

    Lido, e não guardado: com o CEP informado, quem responde pelo município passa a ser ele.
    """
    if requerimento.status != nomes.RASCUNHO or requerimento.cep or not requerimento.municipio:
        return False
    dito = residencia.municipio_dito_na_inscricao(requerimento.inscricao.identity_subject)
    return dito is not None and residencia.mesmo_lugar(
        dito, uf=requerimento.uf, nome=requerimento.municipio
    )


def nascimento_do_cadastro(inscricao):
    """A data do cadastro como ponto de partida, e nunca como verdade imposta (180, D-003).

    Só na **criação** do rascunho, porque é daqui que ela é chamada: preencher a cada abertura
    apagaria a correção que a pessoa fez no requerimento. O que veio de um requerimento anterior
    vence, porque é declaração mais recente da própria pessoa naquele documento (R6). E corrigir
    aqui não muda o cadastro: são dois registros, e o requerimento enviado é ato à parte.
    """
    from processo_seletivo.identidade.models import CandidateIdentity

    return (
        CandidateIdentity.objects.filter(subject=inscricao.identity_subject)
        .values_list("data_nascimento", flat=True)
        .first()
    )


def _nacionalidade_na_lista(declarada: str) -> str:
    """O valor histórico dito no vocabulário de hoje — e em branco quando ele não basta.

    **Em branco não perde a declaração da pessoa**: o que ela escreveu continua no requerimento
    anterior, que é imutável e legível. Até a `242` o que não era Brasil virava *outro país*; com
    três respostas, isso já não diz qual das duas marcar, e escolher por ela seria inventar.
    """
    valor = (declarada or "").strip()
    if not valor or valor in nomes.NACIONALIDADES:
        return valor
    if valor == nomes.OUTRO_PAIS:
        # Não diz se é a brasileira nascida fora ou o estrangeiro (242): a pessoa responde de novo.
        return ""
    sem_acento = unicodedata.normalize("NFKD", valor)
    limpo = "".join(letra for letra in sem_acento if not unicodedata.combining(letra)).lower()
    return nomes.BRASIL if limpo in nomes.GRAFIAS_HISTORICAS_DE_BRASIL else ""


def abrir_rascunho(*, inscricao, correlation_id=""):
    """O rascunho, criado sob a política e já preenchido com o que o sistema sabe.

    Idempotente: havendo requerimento vigente, ele é devolvido. Abrir duas vezes é o que acontece
    quando a pessoa atualiza a página, e criar duas linhas ali seria a duplicata que a
    `uq_requerimento_raiz_por_inscricao` recusaria — com um erro que ela não causou.
    """
    conteudo = _conteudo(inscricao).content
    with command_context() as agora:
        status_do_processo = _travar(inscricao)
        existente = vigente_de(inscricao)
        if existente is not None:
            # **O rascunho que já existe é devolvido mesmo com a escrita fechada**: devolvê-lo não
            # grava nada, e o rascunho continua legível (FR-373 e FR-374 da `029`).
            return existente
        _travar_para_enviar(inscricao)
        apurado = _exigir_disponibilidade(inscricao, conteudo, status_do_processo)
        return RequerimentoDeMatricula.objects.create(
            inscricao=inscricao,
            status=nomes.RASCUNHO,
            disponibilizado_em=agora,
            created_at=agora,
            # **Persistida também na raiz**, e não só no sucessor: é o que torna reconstituível qual
            # convocação abriu aquele requerimento (`FR-408`).
            convocacao_autorizadora=apurado.chamada,
            **_copiar_para_a_frente(inscricao),
        )


def gravar(*, inscricao, dados, expected_revision, correlation_id=""):
    """Grava o rascunho. Enviado não passa por aqui — a guarda do modelo e o gatilho o barram."""
    conteudo = _conteudo(inscricao).content
    with command_context():
        status_do_processo = _travar_para_enviar(inscricao)
        _exigir_disponibilidade(inscricao, conteudo, status_do_processo)
        requerimento = _rascunho_para_escrita(inscricao, expected_revision)
        # **Saneado antes de encostar no modelo** (`declaracao.sanear`). O Django **não** valida
        # `choices` em `save()`: atribuir o `POST` cru gravava `sexo="X"` e `uf="ZZ"` sem que nada
        # recusasse, e um valor maior que a coluna virava erro 500 em vez de frase legível.
        #
        # **O CEP sai normalizado de lá** (`FR-387`): uma forma só, guardada uma vez. O custo é um
        # CEP digitado pela metade sumir ao gravar — e é o preço certo, porque a coluna é o
        # registro, e registro que guarda não-CEP é pior do que campo que volta vazio.
        if not dados:
            # A conferência envia sem respostas (246): nada mudou, e subir a revisão faria a
            # tentativa seguinte da mesma página parecer obra de outra janela.
            return requerimento
        _com_o_declarado(requerimento, dados)
        requerimento.revision += 1
        requerimento.save()
        return requerimento


def _com_o_declarado(requerimento, dados):
    """O que `gravar` faz com o que a pessoa respondeu, sobre qualquer requerimento em memória."""
    for campo, valor in declaracao.sanear(RequerimentoDeMatricula, dados, CAMPOS_DA_TELA).items():
        setattr(requerimento, campo, valor)
    _tirar_o_que_nao_cabe(requerimento)
    _enriquecer_o_endereco(requerimento)
    return requerimento


def _copia_em_memoria(requerimento):
    return RequerimentoDeMatricula(
        inscricao=requerimento.inscricao,
        **{campo: getattr(requerimento, campo) for campo in CAMPOS_DECLARADOS},
    )


def como_ficaria(requerimento, dados):
    """O requerimento com estas respostas por cima, **sem gravar nada** (246, FR-14813).

    É o que a atualização mostra para conferir: o enviado continua valendo até o ato final, e por
    isso o que a pessoa mudou só existe na página dela. Recusa como `gravar` recusaria.
    """
    return _com_o_declarado(_copia_em_memoria(requerimento), dados)


def ja_gravado(requerimento, dados) -> bool:
    """O que está gravado já é o que se pede para gravar? (246, FR-14810)

    **Conflito é sobrescrever outra resposta, e não repetir a mesma.** Quem clica duas vezes, ou
    tenta de novo depois de a conexão cair no meio da resposta, manda a revisão antiga com o que já
    foi gravado: acusar outra janela mandaria a pessoa procurar uma que não existe.
    """
    if requerimento is None or requerimento.status != nomes.RASCUNHO or not dados:
        # Sem resposta nenhuma é a conferência pedindo para enviar: o que ela mostrava já não é o
        # que está gravado, e isso é conflito.
        return False
    try:
        pretendido = como_ficaria(requerimento, dados)
    except DomainError:
        return False
    return _conteudo_declarado(pretendido) == _conteudo_declarado(requerimento)


def atualizacao_ja_recebida(vigente, dados, *, anterior_id) -> bool:
    """O vigente já é esta atualização, mandada de novo (246, FR-14812)?"""
    if vigente is None or str(vigente.requerimento_anterior_id) != str(anterior_id):
        return False
    try:
        return _conteudo_declarado(como_ficaria(vigente, dados)) == _conteudo_declarado(vigente)
    except DomainError:
        return False


def _enriquecer_o_endereco(requerimento):
    """O que a **referência** afirma sobre o CEP — e nunca o que a tela mandou (`FR-388`).

    **O código IBGE é derivado.** Aceitá-lo do formulário tornaria a proibição uma promessa: um
    `POST` montado à mão o plantaria. Aqui o comando nem olha o que ele mandar.

    **Município e UF também**, quando a referência os traz. A T030 os mantém somente leitura
    enquanto o CEP for reconhecido, e somente leitura na tela é o valor vindo da referência — quem
    montar o `POST` à mão não escolhe outro. Só os campos que a referência **traz** são derivados:
    registro incompleto não apaga o que a pessoa digitou (`FR-390`).

    **`endereco_conferido_por_referencia` afirma conferência, e por isso pede município e UF.**
    Uma redação anterior o ligava pela mera existência da linha, e então um registro sem localidade
    — ou um `POST` com município divergente — dizia *"conferido"* sobre um endereço que ninguém
    conferiu. O campo é lido pela tela para decidir o que fica aberto; mentir nele abre o que
    deveria estar fechado, e fecha o que deveria estar aberto.

    **CEP não reconhecido deixa o IBGE vazio, e isso não bloqueia nada** (`FR-390`): base ausente,
    desatualizada ou sem aquele CEP são o mesmo caso para quem preenche. O município e a UF
    continuam sendo o que a pessoa digitou.
    """
    referencia = endereco.referencia_de_cep(requerimento.cep)
    if referencia is None:
        requerimento.codigo_ibge = ""
        requerimento.endereco_conferido_por_referencia = False
        return
    requerimento.codigo_ibge = referencia.codigo_ibge
    # **Município e UF, e não logradouro e bairro.** Estes dois a referência apenas sugere: CEP de
    # logradouro traz o nome genérico da via, e quem mora lá às vezes o escreve melhor. Derivá-los
    # a cada gravação apagaria a correção da pessoa em silêncio, uma tecla depois de ela a digitar.
    for campo in ("municipio", "uf"):
        afirmado = getattr(referencia, campo)
        if afirmado:
            setattr(requerimento, campo, afirmado)
    requerimento.endereco_conferido_por_referencia = bool(referencia.municipio and referencia.uf)


def _rascunho_para_escrita(inscricao, expected_revision):
    requerimento = vigentes(inscricao).select_for_update().first()
    if requerimento is None:
        raise DomainError(
            nomes.INDISPONIVEL, "Não há requerimento aberto para esta inscrição.", 409
        )
    if requerimento.status == nomes.ENVIADO:
        raise DomainError(
            nomes.JA_ENVIADO, "Requerimento de Matrícula enviado não é alterado.", 409
        )
    if expected_revision is not None and requerimento.revision != expected_revision:
        raise DomainError(
            "revision_conflict",
            "O requerimento mudou em outra janela depois de você abrir esta. Nada foi salvo agora.",
            409,
        )
    return requerimento


# O que o **envio** exige. O rascunho nasce vazio de propósito — obrigatório aqui significa
# obrigatório para enviar, e não para existir.
#
# **A filiação não está nesta lista, e a ausência é a regra** (`FR-384`): pai não declarado é
# situação comum e legítima, e travar o envio por isso inventaria exigência que Edital nenhum faz.
# **O complemento também não**: nem todo endereço tem. **Nem o número**: "s/n" existe. E **nem o
# código IBGE**, que o candidato não digita e que fica vazio quando o CEP não é reconhecido.
#: Os que se exigem de todos. **Nascimento e nacionalidade têm regra própria** em
#: `_do_nascimento`, e os três do RG deixaram de ser exigidos: o CPF basta para identificar, e a Lei
#: 13.460, art. 10-A, § 1º, veda pedir outro número para isso (242, FR-14440).
OBRIGATORIOS_PARA_ENVIAR = (
    ("data_de_nascimento", "a data de nascimento"),
    ("nacionalidade", "a nacionalidade"),
    ("sexo", "o sexo"),
    ("cor_raca", "a cor ou raça"),
    ("estado_civil", "o estado civil"),
    ("telefone_celular", "o telefone celular"),
    ("renda_por_pessoa_faixa", "a faixa de renda por pessoa"),
    ("cep", "o CEP"),
    ("logradouro", "o logradouro"),
    ("municipio", "o município"),
    ("uf", "a UF"),
)


_DE_QUEM_NASCEU_AQUI = (
    ("municipio_natal", "o município de nascimento"),
    ("uf_natal", "a UF de nascimento"),
)
_DE_ESTRANGEIRO = (("pais_da_nacionalidade", "o país da nacionalidade"),)
_SEM_NACIONALIDADE = (
    ("municipio_natal", "o município de nascimento"),
    ("uf_natal", "a UF de nascimento, se você nasceu no Brasil"),
)

#: Todo campo que o envio **pode** exigir, em algum caso. A tela marca como opcional o que não está
#: aqui (246, FR-14807), e por isso a lista sai das mesmas constantes que o envio lê: escrita à
#: parte, ela chamaria de opcional o campo que o comando recusa.
PODEM_SER_EXIGIDOS = frozenset(
    campo
    for campo, _ in (
        *OBRIGATORIOS_PARA_ENVIAR,
        *_DE_QUEM_NASCEU_AQUI,
        *_DE_ESTRANGEIRO,
        *menoridade.DO_RESPONSAVEL,
    )
)


def _do_nascimento(requerimento):
    """O que a nacionalidade declarada ainda pede (242, FR-14421, FR-14422).

    Sem nacionalidade, a cidade e a UF entram já com a condição dita (246, FR-14807): calar deixaria
    quase todo mundo descobrir as duas só na segunda tentativa. O envio não fica mais exigente: sem
    a nacionalidade ele já é recusado.
    """
    if not requerimento.nacionalidade:
        return _SEM_NACIONALIDADE
    if requerimento.nacionalidade == nomes.BRASIL:
        return _DE_QUEM_NASCEU_AQUI
    if requerimento.nacionalidade == nomes.ESTRANGEIRA:
        return _DE_ESTRANGEIRO
    return ()


def _tirar_o_que_nao_cabe(requerimento):
    """O campo que a resposta tornou descabido não se grava (242, FR-14421, FR-14422).

    Sem script a tela mostra a UF e o país a todos, e quem trocou a nacionalidade depois de
    preencher deixaria um requerimento dizendo que a pessoa é francesa e nasceu no Acre.
    """
    for campo in ("uf_natal", "pais_da_nacionalidade"):
        if not rotulos.cabe(campo, requerimento):
            setattr(requerimento, campo, "")


def idade_no_dia(requerimento, inscricao, agora=None):
    """A idade que vale para as regras do menor (242, FR-14450), no dia de Brasília."""
    dia = timezone.localtime(agora or timezone.now()).date()
    return menoridade.idade_considerada(
        dia, requerimento.data_de_nascimento or None, nascimento_do_cadastro(inscricao)
    )


def _fechar_a_menoridade(requerimento, inscricao, agora):
    """Grava se a pessoa é menor no dia do envio, e tira o que não lhe cabe (FR-14450, FR-14451)."""
    idade = idade_no_dia(requerimento, inscricao, agora)
    menor = menoridade.e_menor(idade)
    if menor and requerimento.emancipado and not menoridade.pode_ser_emancipado(idade):
        raise DomainError(
            menoridade.EMANCIPACAO_RECUSADA,
            "Antes dos 16 anos não se declara emancipação. Informe o responsável legal.",
            422,
            campo="emancipado",
        )
    if not menor:
        requerimento.emancipado = False
    if not menor or requerimento.emancipado:
        for campo, _ in menoridade.DO_RESPONSAVEL:
            setattr(requerimento, campo, "")
    elif requerimento.responsavel_cpf and requerimento.responsavel_cpf == (
        inscricao.cpf_normalizado or ""
    ):
        raise DomainError(
            menoridade.RESPONSAVEL_E_A_PROPRIA_PESSOA,
            "O CPF do responsável legal é igual ao seu. Informe o CPF do responsável.",
            422,
            campo="responsavel_cpf",
        )
    requerimento.menor_no_envio = menor
    return menor


def campos_faltando(requerimento, *, menor=False) -> list[tuple[str, str]]:
    """O que ainda falta: `(campo, como se diz)`, para a tela marcar cada um (246, FR-14806).

    **Espaço em branco é ausência.** A primeira redação testava apenas veracidade, e um município
    com três espaços passava por preenchido: o envio concluía, e o dossiê exibia um endereço vazio
    a quem fosse expedir documento de matrícula.
    """
    faltando = []
    do_responsavel = menoridade.DO_RESPONSAVEL if menor and not requerimento.emancipado else ()
    for campo, rotulo in (
        *OBRIGATORIOS_PARA_ENVIAR,
        *_do_nascimento(requerimento),
        *do_responsavel,
    ):
        valor = getattr(requerimento, campo)
        if valor is None or (isinstance(valor, str) and not valor.strip()):
            faltando.append((campo, rotulo))
    return faltando


def faltando_para_enviar(requerimento, *, menor=False) -> list[str]:
    """O que ainda falta, em palavras."""
    return [rotulo for _, rotulo in campos_faltando(requerimento, menor=menor)]


def resumo_da_declaracao(texto: str) -> str:
    """O resumo do texto **exatamente como está publicado** (`FR-393`).

    Sem normalizar: normalizar antes de resumir guardaria o resumo de um texto que ninguém leu, e o
    ponto inteiro é reconstituir o que a pessoa tinha na tela quando aceitou.
    """
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def declaracao_publicada(conteudo) -> str:
    """O texto da declaração no conteúdo vigente — a **única** origem do que se resume."""
    return ((conteudo or {}).get("matriculationRequest") or {}).get("declarationText") or ""


def _conferir_o_aceite(versao, versao_exibida_id, declaracao_exibida, aceite):
    """A versão e o texto que a tela exibiu, e o aceite — e devolve o texto publicado.

    Comum ao envio e ao envio da atualização (189, FR-9117): as duas portas aceitam a mesma
    declaração, e duas conferências escritas em dois lugares divergiriam na primeira correção.
    Conferida **sob a trava**, por quem chama.
    """
    conteudo = versao.content
    if str(versao.id) != str(versao_exibida_id):
        raise DomainError(
            nomes.EDITAL_ATUALIZADO,
            "O Edital foi retificado enquanto você preenchia. Releia a declaração e envie de novo.",
            409,
        )
    # **O resumo sai do conteúdo publicado, e o texto recebido é apenas conferido.** A
    # redação anterior resumia direto o que o `POST` mandava: com o identificador de versão
    # certo — que é público — dava para gravar o resumo de qualquer texto, e a `SC-129`
    # reconstituiria a declaração que o remetente escolheu, não a que o Edital publicou. Um
    # resumo que o cliente escolhe não prova nada sobre o que ele leu.
    #
    # Conferir o texto recebido continua valendo: ele é a prova de que a tela exibiu o mesmo
    # que está publicado agora. Divergência aqui é a mesma situação que a versão obsoleta — a
    # pessoa leu outra coisa —, e a resposta é a mesma: releia e envie de novo.
    publicada = declaracao_publicada(conteudo)
    if resumo_da_declaracao(declaracao_exibida or "") != resumo_da_declaracao(publicada):
        raise DomainError(
            nomes.EDITAL_ATUALIZADO,
            "O texto da declaração mudou enquanto você preenchia. Releia e envie de novo.",
            409,
        )
    if not aceite:
        raise DomainError(
            nomes.DECLARACAO_NAO_ACEITA,
            "Para enviar, é preciso aceitar a declaração de veracidade.",
            422,
        )
    return publicada


def enviar(
    *, identidade, inscricao, versao_exibida_id, declaracao_exibida, aceite, correlation_id=""
):
    """O envio: confere a versão exibida, grava o aceite e registra a trilha.

    **A versão exibida viaja no formulário e é conferida aqui.** Uma Retificação entre o `GET` e o
    `POST` faria a versão gravada não ser a do texto cujo resumo se guarda — e o par ficaria
    incoerente sem que ninguém notasse. É a distinção que a `Inscricao` já carrega em duas colunas,
    `versao_reconhecida` e `versao_aceita`, e pela mesma razão.
    """
    versao = _conteudo(inscricao)
    with command_context() as agora:
        status_do_processo = _travar_para_enviar(inscricao)
        # Relido **sob a trava**: entre a leitura de fora e este ponto, uma Retificação pode ter
        # publicado. Daqui em diante ela não pode mais.
        versao = _conteudo(inscricao)
        conteudo = versao.content
        _exigir_disponibilidade(inscricao, conteudo, status_do_processo)
        publicada = _conferir_o_aceite(versao, versao_exibida_id, declaracao_exibida, aceite)
        requerimento = _rascunho_para_escrita(inscricao, None)
        # **Sucessor que não corrige nada é recusado aqui, e não na tela** (`FR-410`). A cadeia de
        # sucessão é histórico de correções; um elo em que nada mudou faria quem audita ler
        # movimento onde não houve nenhum.
        if nada_mudou(requerimento):
            raise DomainError(
                nomes.SUCESSOR_NAO_AUTORIZADO,
                "Nada mudou em relação ao que você já havia enviado. Altere o que precisa "
                "corrigir, ou volte — o requerimento anterior continua valendo.",
                422,
            )
        menor = _fechar_a_menoridade(requerimento, inscricao, agora)
        faltando = faltando_para_enviar(requerimento, menor=menor)
        if faltando:
            raise DomainError(
                "field_required",
                "Para enviar, ainda falta informar: " + ", ".join(faltando) + ".",
                422,
            )
        requerimento.status = nomes.ENVIADO
        requerimento.enviado_em = agora
        requerimento.versao_aceita = versao
        requerimento.declaracao_hash = resumo_da_declaracao(publicada)
        requerimento.declaracao_aceita_em = agora
        requerimento.revision += 1
        requerimento.save()
        _registrar(
            identidade=identidade,
            inscricao=inscricao,
            requerimento=requerimento,
            agora=agora,
            correlation_id=correlation_id,
        )
        # O comprovante, se o Requerimento era o que faltava na convocação (213, FR-11720).
        from processo_seletivo.avisos.application.recebimentos import ao_receber_requerimento

        ao_receber_requerimento(inscricao, requerimento, agora=agora)
        return requerimento


def _registrar(*, identidade, inscricao, requerimento, agora, correlation_id):
    """A trilha do envio (`FR-397`).

    **O agregado é o requerimento, e não a Inscrição.** `record_event` lê `status` e `revision` do
    que recebe: com a Inscrição ali, o registro dizia o estado e a revisão *dela* — que este ato não
    mudou — e a trilha afirmava, em duas colunas, algo que não aconteceu. Quem auditasse leria a
    revisão da inscrição subindo em ato que não a tocou, ou parada em ato que a tocou; nos dois
    casos a coluna mente. A Inscrição continua no registro, por escrito, porque a `FR-397` a exige.

    **Ela referencia, e não copia** (`FR-401`): aponta o requerimento em vez de repetir cor/raça,
    filiação, documento e endereço dentro do registro. Trilha que duplica dado sensível multiplica a
    superfície em vez de protegê-la. O resumo da declaração entra porque é resumo — ele prova qual
    texto foi aceito sem transcrever nada.

    `permission` aqui é o **rótulo nominal do ato**, e não uma permissão do vocabulário de
    autorização: o ator do candidato nasce *"sem uma permissão sequer"*, e quem governa o acesso é a
    titularidade da Inscrição.
    """
    partes = [
        f"inscrição {inscricao.id}",
        f"edital {inscricao.edital_id}",
        f"versão {requerimento.versao_aceita_id}",
        f"declaração {requerimento.declaracao_hash}",
    ]
    if requerimento.requerimento_anterior_id:
        partes.append(f"sucede {requerimento.requerimento_anterior_id}")
    if requerimento.convocacao_autorizadora_id:
        partes.append(f"convocação {requerimento.convocacao_autorizadora_id}")
    record_event(
        actor=ator_do_candidato(identidade, inscricao.edital),
        permission="requerimento:enviar",
        operation=nomes.OPERACAO_SUCESSAO
        if requerimento.requerimento_anterior_id
        else nomes.OPERACAO_ENVIO,
        aggregate=requerimento,
        now=agora,
        correlation_id=correlation_id,
        reason="; ".join(partes),
    )


def autorizacao_para_atualizar(inscricao, conteudo=None, *, status_do_processo=None):
    """O requerimento enviado e a chamada que autoriza corrigi-lo — **sem gravar nada**.

    **Esta função não cria linha, e a ausência é o conserto de um defeito.** A redação anterior
    criava o sucessor no instante do clique em *Conferir e atualizar*. Como vigente é a folha da
    cadeia, bastava clicar e sair para o requerimento **enviado** sumir da tela da pessoa e do
    dossiê de quem conduz, substituído por um rascunho que ninguém pediu — e a recusa de *"nada
    mudou"* só chegava no envio, tarde demais, com a linha já criada. Contrariava a `FR-406`, que
    manda o enviado continuar legível, e a `FR-410`, que proíbe sucessor sem mudança.

    Quem decide se há sucessor é `enviar_atualizacao`, e só depois de comparar e de colher o aceite
    (189, FR-9117).

    `status_do_processo` é o que `enviar_atualizacao` leu sob a trava; a tela, que só pergunta, não
    o passa.
    """
    if conteudo is None:
        conteudo = _conteudo(inscricao).content
    vigente = vigente_de(inscricao)
    if vigente is None:
        raise DomainError(
            nomes.INDISPONIVEL, "Não há requerimento para corrigir nesta inscrição.", 409
        )
    apurado = apurar(inscricao, conteudo, status_do_processo=status_do_processo)
    if not apurado.exigido:
        raise DomainError(
            nomes.NAO_EXIGIDO, "Este certame não pede Requerimento de Matrícula.", 404
        )
    if vigente.status != nomes.ENVIADO:
        # Já há correção em curso, ou o original nunca foi enviado. Nos dois casos o que existe é um
        # rascunho, e o caminho é continuar preenchendo-o — não abrir outro.
        return vigente, None
    if apurado.chamada is None:
        # **`successor_not_authorized`, e não `matriculation_request_unavailable`.** As duas
        # ausências não são a mesma: `unavailable` diz *"ainda não chegou a sua vez"*, a quem nunca
        # foi chamado; esta diz *"a sua vez passou"*, a quem já enviou e teve a chamada respondida.
        raise DomainError(
            nomes.SUCESSOR_NAO_AUTORIZADO,
            "Só é possível atualizar o Requerimento de Matrícula quando há uma convocação "
            "aguardando a sua resposta.",
            409,
        )
    # O sucessor respeita o prazo da chamada que o autoriza (FR-408 da `029`, revista pela `115`)
    # e, *na convocação*, o Processo em estado final (FR-408, acrescida em 04/11/2026).
    _recusar_escrita_fechada(apurado)
    return vigente, apurado.chamada


def enviar_atualizacao(
    *,
    identidade,
    inscricao,
    dados,
    anterior_exibido_id,
    versao_exibida_id,
    declaracao_exibida,
    aceite,
    correlation_id="",
):
    """A atualização do Requerimento enviado, **num ato só** (189, FR-9117, decisão D-001).

    **O sucessor nasce enviado, ou não nasce.** A redação anterior (`atualizar`) criava o sucessor
    em rascunho e deixava o aceite para a tela seguinte; como vigente é a folha da cadeia, quem
    saía no meio voltava a ser "não enviado" na convocação, no dossiê e na exportação — e, vencido
    o prazo, não saía mais desse estado. Aqui a autorização, a declaração, a mudança e a completude
    são conferidas antes de qualquer linha existir, e a linha nasce com o aceite.

    **O gatilho do enviado protege `UPDATE` e `DELETE`, e não `INSERT`**: a linha nasce enviada sem
    tocar em linha protegida, e o antecessor fica intacto e legível (FR-409 da `029`).

    **Duas abas** (FR-9119): a tela manda o enviado que exibiu, e outro vigente é conflito. Duas que
    passem juntas por essa conferência esbarram na restrição de um sucessor por requerimento; a
    violação, tomada num ponto de salvamento, vira a mesma recusa.
    """
    with command_context() as agora:
        status_do_processo = _travar_para_enviar(inscricao)
        versao = _conteudo(inscricao)
        conteudo = versao.content
        anterior, chamada = autorizacao_para_atualizar(
            inscricao, conteudo, status_do_processo=status_do_processo
        )
        if chamada is None or str(anterior.id) != str(anterior_exibido_id):
            # Sem chamada aqui é o vigente em rascunho: uma atualização antiga, ou o raiz nunca
            # enviado. Os dois casos são de quem está vendo outra coisa que não o vigente.
            raise _conflito()
        sucessor = RequerimentoDeMatricula(
            inscricao=inscricao,
            status=nomes.RASCUNHO,
            disponibilizado_em=agora,
            created_at=agora,
            requerimento_anterior=anterior,
            convocacao_autorizadora=chamada,
            **{campo: getattr(anterior, campo) for campo in CAMPOS_DECLARADOS},
        )
        _com_o_declarado(sucessor, dados)
        # Antes da comparação (242, EC-1): quem fez 18 anos deixa de ter responsável, e isso já é
        # mudança — a atualização é o caminho dela para passar a responder por si.
        menor = _fechar_a_menoridade(sucessor, inscricao, agora)
        if _conteudo_declarado(sucessor) == _conteudo_declarado(anterior):
            raise DomainError(
                nomes.SUCESSOR_NAO_AUTORIZADO,
                "Nada mudou em relação ao que você já havia enviado. Altere o que precisa "
                "corrigir, ou cancele — o requerimento enviado continua valendo.",
                422,
            )
        publicada = _conferir_o_aceite(versao, versao_exibida_id, declaracao_exibida, aceite)
        faltando = faltando_para_enviar(sucessor, menor=menor)
        if faltando:
            raise DomainError(
                "field_required",
                "Para enviar, ainda falta informar: " + ", ".join(faltando) + ".",
                422,
            )
        sucessor.status = nomes.ENVIADO
        sucessor.enviado_em = agora
        sucessor.versao_aceita = versao
        sucessor.declaracao_hash = resumo_da_declaracao(publicada)
        sucessor.declaracao_aceita_em = agora
        try:
            with transaction.atomic():
                sucessor.save(force_insert=True)
        except IntegrityError as violacao:
            raise _conflito() from violacao
        _registrar(
            identidade=identidade,
            inscricao=inscricao,
            requerimento=sucessor,
            agora=agora,
            correlation_id=correlation_id,
        )
        return sucessor


def _conflito():
    return DomainError(
        "revision_conflict",
        "O Requerimento de Matrícula foi atualizado em outra janela. Confira o que vale agora "
        "antes de atualizar de novo.",
        409,
    )


def _conteudo_declarado(requerimento):
    """O que a pessoa declarou, para comparar duas declarações campo a campo."""
    return {campo: getattr(requerimento, campo) for campo in CAMPOS_DECLARADOS}


def nada_mudou(requerimento) -> bool:
    """O sucessor diz exatamente o que o antecessor dizia (`FR-410`).

    **A comparação é do comando, e não do template.** A tela evita oferecer o botão; um `POST`
    montado à mão criaria histórico artificial — uma cadeia de correções em que nada foi corrigido —
    e quem auditasse depois leria movimento onde não houve nenhum.

    **Os derivados entram na conta.** Se o CEP mudou para outro que a base reconhece, o código IBGE
    muda junto, e isso é mudança real de endereço mesmo que os campos digitados coincidam.
    """
    anterior = requerimento.requerimento_anterior
    if anterior is None:
        return False
    return _conteudo_declarado(requerimento) == _conteudo_declarado(anterior)
