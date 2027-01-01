from decimal import Decimal, InvalidOperation
from uuid import NAMESPACE_URL, uuid5

from processo_seletivo.editais.domain import fatos as tipos_de_dado
from processo_seletivo.editais.domain import marcos, nomes_do_sorteio
from processo_seletivo.editais.domain.alcance import enumerar


class RecusaDeCampo(ValueError):
    """Uma recusa do domínio que sabe **a que campo pertence**.

    FR-033 pede que a recusa apareça em resumo ancorado e junto do campo. A interface não tinha
    como fazer isso porque estas exceções carregavam mensagem e nada mais — e ancorar exige saber
    qual campo, de qual linha.

    `campo` é o nome canônico (`name`, `startAt`, `reserveLimit`); `identidade` é o `id` da entidade
    quando ela tem um, para que a interface encontre a linha certa. Os dois são **opcionais**: as
    regras que valem para a coleção inteira — "o Edital deve possuir ao menos um Perfil" — não
    pertencem a campo nenhum, e forçá-las a apontar um seria pior do que não apontar.
    """

    def __init__(self, mensagem, *, campo="", identidade=""):
        super().__init__(mensagem)
        self.campo = campo
        self.identidade = str(identidade or "")


class ProfileValidationError(RecusaDeCampo):
    pass


def validate_normative_rule(rule: dict) -> None:
    """A faixa do percentual vive aqui, e não no serializer (FR-030).

    A interface administrativa invoca o command diretamente e não atravessa o serializer da API:
    validar apenas ali deixaria sem verificação justamente o canal onde o dado é digitado.

    **Zero não é reserva de nenhuma vaga: é ausência de reserva.** Modalidade sem percentual
    exprime-se pela ausência da regra ou do campo, e um zero afirmaria uma reserva que reserva
    nada. Não se valida soma entre modalidades — cotas não somam cem por cento (PPI 20% e PcD 5%
    convivem), e a regra de composição pertence à jornada do candidato, que está fora de escopo.
    """
    bruto = rule.get("percentage")
    if bruto is None:
        return
    try:
        percentual = Decimal(str(bruto))
    except InvalidOperation as exc:
        raise ProfileValidationError(
            f"'{bruto}' não é um percentual válido para a Regra Normativa."
        ) from exc
    if not 0 < percentual <= 100:
        raise ProfileValidationError(
            "O percentual da Regra Normativa, quando informado, deve ser maior que zero e "
            "menor ou igual a cem."
        )


MODALIDADE_REPETIDA = "Modalidades de Concorrência não podem se repetir no Perfil."
CRITERIO_COM_ORDEM_REPETIDA = (
    "Critérios de desempate não podem compartilhar a mesma ordem: "
    "a ordem é a norma, e duas na mesma posição exigiriam desempatar o desempate."
)
CRITERIO_SEM_ALVO = (
    "Todo critério de desempate deve declarar o que compara: uma Etapa ou um fato declarado."
)
CRITERIO_SEM_COMPORTAMENTO_NA_AUSENCIA = (
    "Todo critério de desempate deve declarar o que fazer quando o valor "
    "que ele consome não existe."
)


def validar_modalidade(modalidade: dict, *, codigos_do_perfil) -> None:
    """A Modalidade que uma Retificação acrescenta vale o que a composição exigiria dela (048).

    **As exigências da composição estão em dois lugares, e esta função junta os dois.** A forma
    — código e denominação preenchidos, fundamento e versão juntos quando há regra — é do
    serializer da API; a unicidade do código e a faixa do percentual são de `validate_profile`. A
    Retificação não atravessa nenhum dos dois: ela escreve no conteúdo canônico, e a publicação não
    confere unicidade de código (`validation.py`: "a Retificação não passa por
    `validate_profiles`"). Sem esta função, a API publicava Modalidade só com `id` e `code`.

    **Só para o que o ato acrescenta**, e nunca sobre o conteúdo inteiro: julgar o acervo pela regra
    de hoje tornaria irretificável, em qualquer campo, o Edital que publicou dado antigo imperfeito.

    `codigos_do_perfil` são os códigos das **demais** Modalidades do Perfil: as vigentes e as que o
    mesmo ato já acrescentou antes desta.
    """
    identidade = modalidade.get("id", "")
    codigo = str(modalidade.get("code") or "").strip()
    if not codigo:
        raise ProfileValidationError(
            "Toda Modalidade de Concorrência precisa de código.",
            campo="code",
            identidade=identidade,
        )
    if codigo in {str(outro).strip() for outro in codigos_do_perfil}:
        raise ProfileValidationError(
            f"{MODALIDADE_REPETIDA} O Perfil já tem uma Modalidade com o código {codigo}: use "
            "outro código.",
            campo="code",
            identidade=identidade,
        )
    if not str(modalidade.get("name") or "").strip():
        raise ProfileValidationError(
            f"Modalidade {codigo}: informe a denominação.",
            campo="name",
            identidade=identidade,
        )
    regra = modalidade.get("normativeRule")
    if regra:
        if not str(regra.get("foundation") or "").strip():
            raise ProfileValidationError(
                f"Modalidade {codigo}: a Regra Normativa precisa do fundamento. Sem regra, deixe "
                "fundamento, versão e percentual em branco.",
                campo="foundation",
                identidade=identidade,
            )
        if not str(regra.get("version") or "").strip():
            raise ProfileValidationError(
                f"Modalidade {codigo}: o fundamento declarado precisa da versão.",
                campo="version",
                identidade=identidade,
            )
        validate_normative_rule(regra)


def validar_criterio(criterio: dict, *, ordens_do_marco) -> None:
    """O critério que uma Retificação acrescenta vale o que a composição exigiria dele (048).

    Junta, pela mesma razão de `validar_modalidade`, o vocabulário do serializer da API e as regras
    de `validate_classification_milestones`, com as mesmas frases. O vocabulário vem de quem o
    executa, `classificacao/domain/desempate`. Se o alvo existe no Edital — a Etapa, o fato — é
    conferido pela publicação sobre o conteúdo resultante, e não aqui.

    `ordens_do_marco` são as ordens dos critérios que **continuam** no marco depois do ato:
    remover um critério e acrescentar outro na mesma posição é a troca que esta função existe para
    permitir.
    """
    from processo_seletivo.classificacao.domain import desempate

    identidade = criterio.get("id", "")
    ordem = criterio.get("order")
    if not isinstance(ordem, int) or isinstance(ordem, bool) or ordem < 1:
        raise ProfileValidationError(
            "A ordem de aplicação do critério de desempate é um número inteiro a partir de 1.",
            campo="order",
            identidade=identidade,
        )
    if ordem in set(ordens_do_marco):
        raise ProfileValidationError(
            CRITERIO_COM_ORDEM_REPETIDA, campo="order", identidade=identidade
        )
    tipo = criterio.get("type")
    por_etapa = {desempate.MAIOR_PONTUACAO_NA_ETAPA}
    por_fato = {desempate.MAIOR_VALOR_DE_FATO, desempate.MENOR_VALOR_DE_FATO}
    if tipo not in por_etapa | por_fato:
        raise ProfileValidationError(
            "O critério de desempate precisa dizer o que compara: a pontuação numa Etapa, ou o "
            "valor de um fato declarado.",
            campo="type",
            identidade=identidade,
        )
    parametros = criterio.get("parameters") or {}
    alvo = parametros.get("stageId") if tipo in por_etapa else parametros.get("factId")
    if not alvo:
        raise ProfileValidationError(CRITERIO_SEM_ALVO, campo="parameters", identidade=identidade)
    if criterio.get("whenMissing") not in {
        desempate.ULTIMO_NO_CRITERIO,
        desempate.CRITERIO_NAO_SE_APLICA,
    }:
        raise ProfileValidationError(
            CRITERIO_SEM_COMPORTAMENTO_NA_AUSENCIA, campo="whenMissing", identidade=identidade
        )


def validate_profile(profile: dict, *, modalidades_do_edital: set[str] | None = None) -> None:
    """As regras que se decidem olhando um Perfil só.

    `modalidades_do_edital` é o **escopo** de que a referência cruzada do quadro precisa e que um
    Perfil isolado não tem: distinguir "a Modalidade é de outro Perfil" de "a Modalidade não é de
    Perfil nenhum deste Edital" exige conhecer os irmãos. `validate_profiles` o calcula e o passa
    adiante; o serializer da API, que valida Perfil a Perfil, não o tem — e ali a conferência é
    **adiada**, e não afrouxada: `replace_draft` chama `validate_profiles` logo em seguida, com o
    escopo inteiro, e é lá que a recusa acontece com a mensagem certa (025, FR-158).
    """
    immediate = profile.get("immediateVacancies", 0)
    reserve_type = profile.get("reserveType")
    reserve_limit = profile.get("reserveLimit")
    if immediate < 0:
        raise ProfileValidationError(
            "Vagas imediatas não podem ser negativas.",
            campo="immediateVacancies",
            identidade=profile.get("id", ""),
        )
    if reserve_type == "NONE" and reserve_limit is not None:
        raise ProfileValidationError(
            "Cadastro Reserva inexistente não admite limite.",
            campo="reserveLimit",
            identidade=profile.get("id", ""),
        )
    # **O número do limitado não se digita** (162, FR-6931, T-003). Ele vem do corte do marco que
    # convoca, e um número digitado ao lado seria a segunda fonte que o documento contradizia —
    # "até 6" e "os 10 primeiros" no mesmo Perfil. A recusa vale para todo caminho que grava: a
    # tela não envia mais o campo, e a API e o assistente de elaboração ouvem de onde ele vem.
    if reserve_type == "LIMITED" and reserve_limit is not None:
        raise ProfileValidationError(
            "O número do cadastro de reserva limitado não se digita: ele vem do corte do marco "
            "que convoca deste Perfil.",
            campo="reserveLimit",
            identidade=profile.get("id", ""),
        )
    if reserve_type == "UNLIMITED" and reserve_limit is not None:
        raise ProfileValidationError(
            "Cadastro Reserva ilimitado não admite limite.",
            campo="reserveLimit",
            identidade=profile.get("id", ""),
        )
    if reserve_type not in {"NONE", "LIMITED", "UNLIMITED"}:
        raise ProfileValidationError("Tipo de Cadastro Reserva inválido.")
    modalities = profile.get("competitionModalities", [])
    modality_codes = [item["code"] for item in modalities]
    if len(modality_codes) != len(set(modality_codes)):
        raise ProfileValidationError(MODALIDADE_REPETIDA)
    for modality in modalities:
        rule = modality.get("normativeRule")
        if rule:
            validate_normative_rule(rule)
    validate_declared_facts(profile.get("declaredFacts", []))
    validate_classification_milestones(profile.get("classificationMilestones", []))
    validate_vacancy_table(profile, modalidades_do_edital=modalidades_do_edital)


def validate_vacancy_table(profile: dict, *, modalidades_do_edital: set[str] | None = None) -> None:
    """O quadro de vagas do Perfil: uma linha geral, uma linha por Modalidade (025, D-002).

    **A validação mora no domínio, e não só no serializer**, pela razão que este módulo já registra
    acima: a interface administrativa invoca o command diretamente e não atravessa o serializer da
    API. Validar só ali deixaria sem verificação justamente o canal onde o dado é digitado.

    **A soma não é conferida aqui.** A conferência contra o total de vagas imediatas do Perfil é
    achado da operação de publicar — `editais/domain/validation.py` —, porque ela precisa alcançar
    também o conteúdo que uma Retificação produziria (FR-161, FR-177). O que se decide olhando só o
    Perfil é o que está abaixo: identidade, unicidade e forma da quantidade.

    **Ausência de linha nunca é zero** (FR-159, D-006). Um quadro sem linha para a PcD diz que o
    Edital não declarou aquela quantidade; quem quiser dizer zero declara a linha com `0`. Por isso
    não há verificação alguma de completude aqui: quadro parcial é legítimo, e quadro ausente
    também.
    """
    linhas = profile.get("vacancyTable") or []
    if not linhas:
        return

    identidade_do_perfil = profile.get("id", "")
    modalidades_do_perfil = {
        str(modalidade["id"])
        for modalidade in profile.get("competitionModalities") or []
        if modalidade.get("id")
    }

    gerais = 0
    reservadas: set[str] = set()
    for linha in linhas:
        identidade = linha.get("id", "")
        quantidade = linha.get("immediateVacancies")
        # `bool` é `int` em Python, e `True` passaria por inteiro não negativo sem esta recusa.
        if isinstance(quantidade, bool) or not isinstance(quantidade, int) or quantidade < 0:
            raise ProfileValidationError(
                "A quantidade de vagas de uma linha do quadro deve ser um número inteiro maior ou "
                "igual a zero.",
                campo="immediateVacancies",
                identidade=identidade or identidade_do_perfil,
            )

        modalidade_id = linha.get("modalityId")
        if not modalidade_id:
            gerais += 1
            if gerais > 1:
                raise ProfileValidationError(
                    "A ampla concorrência tem uma linha só no quadro de vagas do Perfil.",
                    campo="modalityId",
                    identidade=identidade or identidade_do_perfil,
                )
            continue

        modalidade_id = str(modalidade_id)
        if modalidade_id in reservadas:
            raise ProfileValidationError(
                "Uma Modalidade de Concorrência tem no máximo uma linha no quadro de vagas.",
                campo="modalityId",
                identidade=identidade or identidade_do_perfil,
            )
        reservadas.add(modalidade_id)

        if modalidade_id in modalidades_do_perfil:
            continue
        if modalidades_do_edital is None:
            # Escopo desconhecido: quem sabe distinguir os dois casos é `validate_profiles`, e
            # errar a mensagem seria pior do que adiá-la por uma chamada.
            continue
        # A mensagem separa os dois casos porque a correção é outra — é a mesma frase que
        # `documentos.py` já monta para o Documento Exigido, com o sujeito trocado (FR-158).
        motivo = (
            "não pertence ao Perfil declarado"
            if modalidade_id in modalidades_do_edital
            else "não é de nenhum Perfil deste Edital"
        )
        raise ProfileValidationError(
            f"A linha do quadro aponta uma modalidade que {motivo}.",
            campo="modalityId",
            identidade=identidade or identidade_do_perfil,
        )


# O espaço de nomes do `uuid5` da linha geral derivada, fixo pela mesma razão que o das Seções: é o
# que torna a identidade reproduzível entre execuções e entre máquinas. Derivá-lo do ambiente faria
# a mesma linha do mesmo Perfil nascer com duas identidades em dois lugares.
NAMESPACE_DA_LINHA_GERAL = uuid5(NAMESPACE_URL, "https://cefor.ifes.edu.br/editais/vacancy-table")


def identidade_da_linha_geral(perfil_id):
    """A identidade da linha geral derivada de um Perfil (027, T-001).

    Pública porque é reproduzível por quem precisa endereçá-la sem ler o conteúdo publicado — e é
    exatamente essa reprodutibilidade que faz a gravação ser idempotente.
    """
    return uuid5(NAMESPACE_DA_LINHA_GERAL, f"{perfil_id}:general")


def listas_reservadas(profile: dict) -> set[str]:
    """As Modalidades deste Perfil que exigem linha própria no quadro (027, FR-317).

    **Lista reservada não é linha reservada, e a diferença de uma letra é cara.** A *lista* é a
    Modalidade — um recorte de concorrência; a *linha* é o que o quadro escreve sobre ela. Esta
    função responde quantas listas existem, e não quantas linhas foram declaradas.

    **A Modalidade declarada como ampla concorrência fica de fora**, porque a quantidade dela mora
    na linha geral (025, D-004): exigir linha própria dela seria exigir que o Edital declarasse o
    mesmo número duas vezes, e a `_ampla_concorrencia_declarada` já recusa quem o fizer.

    **A identificação vem da declaração do Edital, e nunca do nome.** Casar a denominação "Ampla
    concorrência" foi recusado por escrito na `025` (R-006) e continua recusado: um Perfil que
    declara Modalidade e não aponta qual é a da ampla tem, para o sistema, todas elas reservadas —
    e é sobre isso que a advertência da FR-325 existe para avisar.

    Conjunto vazio significa **uma lista de concorrência só**, e é o que autoriza a derivação da
    linha geral (FR-318).
    """
    ampla = profile.get("generalCompetitionModalityId")
    ampla = str(ampla) if ampla else None
    return {
        str(modalidade["id"])
        for modalidade in profile.get("competitionModalities") or []
        if isinstance(modalidade, dict) and modalidade.get("id") and str(modalidade["id"]) != ampla
    }


def derivar_linha_geral(profile: dict) -> dict:
    """A linha geral de um Perfil sem lista reservada é a vaga imediata dele (027, D-001, FR-318).

    O Princípio II proíbe que vaga exista como dado independente e divergente, e era isso que o
    Perfil fazia: o número que o Edital publicava morava num campo, o que a apuração usava morava
    noutro, e nada os relacionava. Enquanto há **uma** lista de concorrência, o segundo não é uma
    segunda declaração — é uma projeção da primeira, e por isso ninguém o digita.

    **Derivar não é calcular.** A fonte é o total que quem compõe declarou no próprio Perfil, e
    nunca percentual, fundamento ou campo da Regra Normativa (FR-319, e a FR-157 da `025` antes
    dela). O total continua declarado e não é tocado (FR-320): a projeção tem uma direção só.

    **A identidade recebida é preservada, e a que falta é derivada do Perfil** — e é o ponto em que
    esta função seria fácil de errar. `replace_draft` apaga e recria o rascunho inteiro, de modo que
    uma linha que ganhasse `uuid4()` a cada gravação ficaria inalcançável pela Retificação e faria o
    resumo canônico mudar sem o conteúdo mudar (FR-168 da `025`). A interface devolve o `id` que já
    gravou, mas **quem grava por API não devolve**: enviar duas vezes a mesma carga sem quadro
    mintaria duas identidades, e o contrato promete que a mesma carga produz o mesmo conteúdo. O
    `uuid5` sobre a identidade do Perfil fecha isso sem consultar o banco — é o mesmo recurso, e
    pela mesma razão, que a Seção já usa sobre `(edital, chave)`.

    Isso **não** é derivar na emissão, que ficou recusado: a linha continua sendo gravada, e é ela
    que a conferência confere, a Revisão exibe e a Retificação alcança.

    **Idempotente, e reafirmando a quantidade a cada gravação.** É o que cumpre a FR-322: removida
    a última lista reservada, a linha geral volta a valer o total, em vez de ficar num número que
    a repartição de ontem deixou para trás.

    Devolve o Perfil com a coleção ajustada; quando há lista reservada, devolve o que recebeu — ali
    a repartição é declarada, e derivar apagaria declaração de quem compõe.
    """
    if listas_reservadas(profile):
        return profile

    total = profile.get("immediateVacancies")
    # Total malformado não é problema desta função: `validate_profile` o recusa com mensagem que
    # aponta o campo, e inventar uma linha a partir de lixo esconderia a recusa boa atrás de outra.
    if isinstance(total, bool) or not isinstance(total, int):
        return profile

    linhas = [linha for linha in profile.get("vacancyTable") or [] if isinstance(linha, dict)]
    geral = next((linha for linha in linhas if not linha.get("modalityId")), None)
    # A linha geral vem primeiro no quadro, como os Editais reais a exibem (025, D-009). As demais
    # sobrevivem: um Perfil pode ter linha reservada de uma Modalidade que ele acabou de remover no
    # mesmo POST, e é `validate_vacancy_table` quem tem a mensagem certa para esse caso.
    reservadas = [linha for linha in linhas if linha.get("modalityId")]
    geral = {
        **(geral or {"id": str(identidade_da_linha_geral(profile.get("id")))}),
        "modalityId": None,
        "immediateVacancies": total,
    }
    return {**profile, "vacancyTable": [geral, *reservadas]}


def validate_declared_facts(facts: list[dict]) -> None:
    """Código único no Perfil, e tipo entre os que existem (D-2; 281).

    O tipo é verificado aqui **além** do serializer porque a interface administrativa invoca o
    command diretamente e não atravessa aquele caminho — é a mesma razão pela qual a faixa do
    percentual é verificada no domínio.
    """
    codes = [fato.get("code") for fato in facts]
    if len(codes) != len(set(codes)):
        raise ProfileValidationError("Fatos declarados não podem repetir código no Perfil.")
    for fato in facts:
        if fato.get("type") not in tipos_de_dado.TIPOS:
            raise ProfileValidationError(
                "O tipo de um fato declarado deve ser data, número inteiro ou a data de nascimento "
                "do cadastro."
            )
    if sum(fato.get("type") == tipos_de_dado.NASCIMENTO for fato in facts) > 1:
        raise ProfileValidationError(
            "A data de nascimento do cadastro só pode ser exigida uma vez no Perfil."
        )


def validate_classification_milestones(milestones: list[dict]) -> None:
    """O que a elaboração do marco recusa antes de a publicação sequer ser tentada (015, D-001).

    Aqui não se verifica se a Etapa enumerada existe ou é classificatória — isso depende do conteúdo
    inteiro, e mora em `validate_for_publication`. O que se verifica é o que se decide olhando só o
    Perfil: identidade legível, ordem sem empate e comportamento declarado para valor ausente.
    """
    # **Cada recusa diz de que marco ou critério é, e em que campo** (053, FR-973). A mensagem é a
    # mesma de sempre; o que se acrescenta é o que `validar_criterio` já dava à Retificação (048), e
    # o que faltava à composição: sem a identidade, a tela não tinha como ancorar a recusa, e com um
    # Perfil à vista por vez o operador não acharia o marco recusado. Não atravessa a API.
    vistos = set()
    for marco in milestones:
        if marco.get("code") in vistos:
            raise ProfileValidationError(
                "Marcos classificatórios não podem repetir código no Perfil.",
                campo="code",
                identidade=marco.get("id", ""),
            )
        vistos.add(marco.get("code"))
    for marco in milestones:
        # **A exigência de Etapa é condicionada à forma da ordem** (030, FR-432). Ela valia para
        # todo marco porque não havia como distinguir quem sorteia de quem pontua — a forma era
        # inferida da presença do método, e método é coisa que se declara depois. A ajuda da
        # própria tela mandava deixar a habilitação em nenhuma quando o sorteio precede a análise
        # documental, e a validação recusava o Edital que a seguisse.
        #
        # A regra mora em `editais/domain/marcos`, e é a mesma que a publicação aplica: duas
        # cópias divergiriam na primeira que mudasse, e esta é a que recusa o rascunho.
        if not marco.get("stages") and marcos.exige_etapa(
            marco.get("orderProduction") or "",
            metodo_declarado=bool(marco.get("drawMethod")),
        ):
            raise ProfileValidationError(
                "Um marco classificatório que ordena pela pontuação deve enumerar ao menos uma "
                "Etapa: sem Etapa não há pontuação a combinar, e a ordem não sai.",
                campo="stages",
                identidade=marco.get("id", ""),
            )
        criterios = marco.get("tiebreakers", [])
        ordens = set()
        for criterio in criterios:
            if criterio.get("order") in ordens:
                raise ProfileValidationError(
                    CRITERIO_COM_ORDEM_REPETIDA, campo="order", identidade=criterio.get("id", "")
                )
            ordens.add(criterio.get("order"))
        for criterio in criterios:
            # A ausência é declarada, nunca inferida: o silêncio não vira zero nem último lugar
            # — ele impede a publicação da regra (FR-018).
            parametros = criterio.get("parameters") or {}
            if not (parametros.get("stageId") or parametros.get("factId")):
                raise ProfileValidationError(
                    CRITERIO_SEM_ALVO, campo="parameters", identidade=criterio.get("id", "")
                )
            if not criterio.get("whenMissing"):
                raise ProfileValidationError(
                    CRITERIO_SEM_COMPORTAMENTO_NA_AUSENCIA,
                    campo="whenMissing",
                    identidade=criterio.get("id", ""),
                )
        try:
            _validar_janela_recursal(marco.get("appealWindow"))
            # **Só a gravação do rascunho chama esta função, e ela admite o método que espera a
            # extração** (116, FR-3716). A publicação e a Retificação chamam
            # `_validar_metodo_de_sorteio` direto, e lá a extração continua exigida (FR-3717).
            try:
                _validar_metodo_de_sorteio(
                    marco.get("drawMethod"),
                    etapas=marco.get("stages") or [],
                    exigir_a_extracao=False,
                )
            except ProfileValidationError as exc:
                # De qual sorteio a recusa fala (207, FR-11116): o do Edital está na mesma tela.
                nomeado = marco.get("code") or marco.get("name") or ""
                raise ProfileValidationError(
                    f"{nomes_do_sorteio.sorteio_do_marco(nomeado).strip()}: {exc}",
                    campo=exc.campo,
                    identidade=exc.identidade,
                ) from exc
            _validar_regra_de_corte(marco.get("cutRule"))
        except ProfileValidationError as exc:
            # Os três blocos não sabem de que marco são; quem os chama sabe.
            if not exc.identidade:
                exc.identidade = str(marco.get("id") or "")
            raise


def validate_common_draw_method(
    metodo, *, conferir_forma_da_ocorrencia=True, exigir_a_extracao=True
) -> None:
    """O método comum do Edital vale inteiro, ou não é declarado (030, FR-429).

    **A mesma regra do método do marco**, e a mesma função: um método comum pela metade prometeria
    conduta mecânica numa hipótese que ninguém escreveu, e no dia da indisponibilidade a escolha
    voltaria para a mesa — com o agravante de valer para todos os marcos de uma vez.

    **Sem Etapa de habilitação.** Ela é do marco: qual Etapa habilita a participar do sorteio
    depende de quais Etapas aquele marco enumera, e um valor comum a todos endereçaria Etapa que
    parte deles não mede. É por isso que o contrato do conteúdo normativo dá nove campos ao método
    do Edital, e dez ao do marco — e `etapas=()` aqui é o que recusa o décimo.
    """
    _validar_metodo_de_sorteio(
        metodo or None,
        etapas=(),
        conferir_forma_da_ocorrencia=conferir_forma_da_ocorrencia,
        exigir_a_extracao=exigir_a_extracao,
    )


#: Os sete campos do método do sorteio: a chave, e como **o documento** a rotula na redação 1.
#:
#: **O rótulo entrou com a `032`** (FR-465), quando o documento publicado passou a imprimir o
#: método, e a Revisão e a tela do sorteio o liam daqui. Desde a `207` as telas leem
#: `nomes_do_sorteio`, e esta posição é só do documento: renomear aqui reescreveria a redação que
#: prova documento já publicado (207, FR-11143). A frase que completava as recusas saiu, porque elas
#: passaram a dizer o nome do campo.
#:
#: A ordem é a em que a falta é acusada, e um oitavo campo acrescentado aqui é conferido e impresso.
CAMPOS_DO_METODO = (
    ("algorithm", "Algoritmo"),
    ("source", "Fonte"),
    ("occurrence", "Ocorrência"),
    ("occurrenceAt", "Quando"),
    ("derivation", "Derivação"),
    ("normalization", "Semente"),
    ("substitutionRule", "Se faltar"),
)


#: Os dois campos que dizem **qual** extração semeia: o concurso e quando ele acontece. São o que
#: aconteceu num certame, e não regra: o reaproveitamento não os copia (116, FR-3715, D-009).
CAMPOS_DA_EXTRACAO = ("occurrence", "occurrenceAt")

#: Dita sem supor de onde o Edital partiu (207, FR-11118): ela aparece também em quem partiu de um
#: modelo, e "Edital reaproveitado" não era ele.
METODO_SEM_A_EXTRACAO = (
    f"Falta declarar a extração: em «{nomes_do_sorteio.nome('occurrenceAt')}», o dia e a hora, "
    f"e em «{nomes_do_sorteio.nome('occurrence')}», o número dela. Cada Edital declara a sua: a "
    "de um modelo ou de um Edital anterior não vem junto. Declare-a na etapa Classificação, "
    "conferindo o número e a data no calendário oficial."
)

#: A sobra comum às recusas de ausência. Curta: a frase dizia que o método pela metade "devolve ao
#: dia do sorteio a escolha que ele existe para eliminar", e quem lia queria saber o que preencher.
_VALE_INTEIRO = "O sorteio vale por inteiro: preencha todos os campos, ou deixe todos em branco."

#: As três recusas do instante da ocorrência, pelo rótulo da tela (202, FR-10509, R-003).
#:
#: **Elas citavam `occurrenceAt` e "RFC 3339 com fuso — como 2026-11-20T20:00:00-03:00"**, e
#: quem as lia era a comissão, na composição: o identificador técnico e o nome de um padrão, e não
#: o campo nem o que fazer. A composição e a Retificação pedem o instante num campo de data e hora,
#: no fuso institucional, e o nome do campo é o que a pessoa procura na tela. Ficam no domínio, e
#: não traduzidas na interface, porque a composição mostra a recusa como veio: traduzir por texto
#: quebraria na primeira revisão da frase. O que a validação aceita não muda (FR-10510).
#: O nome do campo vem da tabela única (207, FR-11141).
_O_QUE_FAZER_COM_O_INSTANTE = (
    f"Em «{nomes_do_sorteio.nome('occurrenceAt')}», informe a data e a hora da extração "
    "ou escolha o Evento do Cronograma que a marca."
)
INSTANTE_AUSENTE = (
    f"Falta «{nomes_do_sorteio.nome('occurrenceAt')}». {_O_QUE_FAZER_COM_O_INSTANTE} "
    f"{_VALE_INTEIRO}"
)
INSTANTE_ILEGIVEL = (
    f"«{nomes_do_sorteio.nome('occurrenceAt')}» não é uma data e hora válida. "
    f"{_O_QUE_FAZER_COM_O_INSTANTE} É esse instante que separa 'a fonte ainda não publicou' de "
    "'a fonte não publicará'."
)
INSTANTE_SEM_FUSO = (
    f"«{nomes_do_sorteio.nome('occurrenceAt')}» precisa dizer em que fuso horário a data e a hora "
    "estão: sem isso, o mesmo texto designaria momentos diferentes conforme quem lê, e a fronteira "
    "entre 'ainda não' e 'não haverá' mudaria de lugar."
)


SO_A_ETAPA_QUE_HABILITA = (
    f"Escolher só «{nomes_do_sorteio.nome('qualifyingStageId')}» criou um sorteio próprio neste "
    "marco, e ele substitui o deste Edital por inteiro: preencha também os demais campos. Para "
    "usar o sorteio deste Edital, deixe todos em branco, inclusive a Etapa."
)


def _so_a_etapa_que_habilita(metodo) -> bool:
    """O sorteio próprio nasceu só da Etapa que habilita? (207, FR-11117)

    A recusa dizia faltar o algoritmo, que estava à vista, declarado, no sorteio do Edital.
    """
    if not metodo.get("qualifyingStageId"):
        return False
    regras = [metodo.get("normalization") or {}, metodo.get("substitutionRule") or {}]
    return not any(
        metodo.get(campo) for campo in ("algorithm", "source", *CAMPOS_DA_EXTRACAO, "derivation")
    ) and not any(isinstance(r, dict) and any(r.values()) for r in regras)


def espera_a_extracao(metodo) -> bool:
    """O método declara a regra, e nenhum dos dois campos da extração (116, FR-3716)."""
    return isinstance(metodo, dict) and not any(metodo.get(campo) for campo in CAMPOS_DA_EXTRACAO)


def _validar_metodo_de_sorteio(
    metodo, *, etapas=(), conferir_forma_da_ocorrencia=True, exigir_a_extracao=True
) -> None:
    """O método declarado vale inteiro, ou não é declarado (021, FR-013, FR-015).

    **A ausência é válida e significa alguma coisa**: marco que não sorteia não declara método, e a
    maioria não sorteia. O que se recusa é a declaração pela metade — um método sem regra de
    substituição prometeria conduta mecânica numa hipótese que ninguém escreveu, e no dia da
    indisponibilidade a escolha voltaria para a mesa, que é exatamente o que a FR-015 proíbe.

    **A regra de normalização e a de substituição são pares**: o identificador, que a máquina
    aplica e o terceiro reimplementa, e a frase, que é o que a pessoa lê. Prosa sozinha não atende
    à FR-015 nem à FR-027 — ninguém executa uma frase, e duas pessoas lendo "os dígitos sorteados"
    produzem seis grafias da mesma semente.

    **`conferir_forma_da_ocorrencia` é o recorte que a FR-514 obriga** (035). A sexta guarda é a
    única das seis que alcança conteúdo que **nunca passou por ela**: as outras cinco existem desde
    que o método existe, e todo Edital publicado já as atravessou. Esta não — e esta função é
    chamada tanto na elaboração quanto na aferição, que roda também no ato de **Retificação**.
    Deixá-la ligada ali tornaria irretificável todo Edital do acervo cuja ocorrência não satisfaça
    a forma, inclusive por uma Retificação que só corrige uma data; e um Edital do qual não se sai é
    pior do que um método que não roda.

    **O padrão é ligado**, pela mesma razão que o padrão de `ato` em `validate_for_publication`:
    esquecer de passá-lo erra pelo lado que **recusa**, e não pelo que deixa passar.

    **`exigir_a_extracao` é a admissão do rascunho que espera a extração** (116, FR-3716, D-009), e
    também é ligada por padrão. Desligada, o método sem **os dois** campos da extração passa — é a
    forma do método que o reaproveitamento produz, e a que quem compõe grava antes de saber o
    concurso. Sem um só, é método pela metade, e a recusa é a de sempre. Ligada, a ausência dos dois
    tem frase própria, que diz o que declarar e onde, na ordem dos campos.
    """
    if metodo is None:
        return
    if not isinstance(metodo, dict):
        raise ProfileValidationError(
            "O sorteio deve ser declarado por inteiro, ou não ser declarado."
        )
    if _so_a_etapa_que_habilita(metodo):
        raise ProfileValidationError(SO_A_ETAPA_QUE_HABILITA)
    aguarda_a_extracao = espera_a_extracao(metodo)
    # **Todas as faltas numa recusa só** (225, FR-12717): parar na primeira fazia quem compõe gravar
    # uma vez por campo.
    faltas = []
    for campo, _ in CAMPOS_DO_METODO:
        if campo in ("normalization", "substitutionRule"):
            regra = metodo.get(campo)
            faltas += [
                f"{campo}/{parte}"
                for parte in ("rule", "text")
                if not isinstance(regra, dict) or not regra.get(parte)
            ]
        elif not metodo.get(campo) and (
            exigir_a_extracao or not aguarda_a_extracao or campo not in CAMPOS_DA_EXTRACAO
        ):
            faltas.append(campo)
    # As duas faltas que têm frase própria, porque ela diz o que fazer — quando são a falta inteira.
    if faltas == list(CAMPOS_DA_EXTRACAO):
        raise ProfileValidationError(METODO_SEM_A_EXTRACAO)
    if faltas == ["occurrenceAt"]:
        raise ProfileValidationError(INSTANTE_AUSENTE)
    if faltas:
        nomeadas = enumerar(f"«{nomes_do_sorteio.nome(campo)}»" for campo in faltas)
        verbo = "Falta" if len(faltas) == 1 else "Faltam"
        raise ProfileValidationError(f"{verbo} {nomeadas}. {_VALE_INTEIRO}")
    _validar_algoritmo_publicado(metodo["algorithm"])
    _validar_fonte_publicada(metodo["source"])
    if not aguarda_a_extracao:
        _validar_instante_da_ocorrencia(metodo["occurrenceAt"])
    _validar_regra_publicada(metodo["normalization"]["rule"])
    _validar_substituicao_publicada(metodo["substitutionRule"]["rule"])
    if conferir_forma_da_ocorrencia and not aguarda_a_extracao:
        _validar_forma_da_ocorrencia(
            metodo["occurrence"], metodo["substitutionRule"]["rule"], fonte=metodo["source"]
        )
    _validar_etapa_de_habilitacao(metodo.get("qualifyingStageId"), etapas)


def _validar_regra_de_corte(regra) -> None:
    """A forma da regra de corte, e só ela (014, FR-179, FR-180).

    **O que mora aqui é o que o Perfil sozinho consegue responder**: a espécie do alvo e a
    aritmética das quantidades. O que depende do conteúdo inteiro — a Etapa governada existir, o
    quadro ter linha para cada recorte, dois marcos não governarem a mesma Etapa — é achado de
    publicação, em `domain/validation.py`, pela mesma razão que a coerência dos marcos já está lá.

    A validação mora no domínio, e não só no serializer, porque a interface administrativa invoca o
    command diretamente e não atravessa o DRF.
    """
    from processo_seletivo.classificacao.domain import faixa

    if not regra:
        return
    if not isinstance(regra, dict):
        raise ProfileValidationError(
            "A regra de corte deve ser declarada como um objeto, ou não ser declarada."
        )
    especie = regra.get("targetKind")
    if especie not in faixa.ESPECIES_DE_ALVO:
        raise ProfileValidationError(
            "A regra de corte deve declarar a espécie do alvo: uma quantidade fixa, ou a "
            "quantidade que o quadro de vagas do recorte publica."
        )
    # **O alvo tem uma fonte só.** Declarar os dois faria o conteúdo publicado afirmar duas origens
    # para a mesma quantidade, e deduzir a espécie de qual campo veio preenchido faria
    # `targetCount: 0` ser indistinguível de "derivado" — e o zero é legítimo.
    if especie == faixa.ALVO_DO_QUADRO and regra.get("targetCount") is not None:
        raise ProfileValidationError(
            "A regra de corte deriva o alvo do quadro de vagas e ainda assim declara uma "
            "quantidade fixa: o alvo tem uma fonte só."
        )
    # **O alvo fixo sem quantidade não é recusado aqui**, e a assimetria é deliberada: quem escolhe
    # a espécie no seletor ainda não digitou o número, e recusar já derrubaria o rascunho inteiro do
    # Perfil — inclusive o que nada tem a ver com o corte. Os outros quatro campos da mesma regra
    # gravam em branco pela mesma razão. Quem cobra é a publicação (`cut_rule_sem_alvo`), como cobra
    # os demais campos sem padrão.
    for campo in ("targetCount", "surplusCount"):
        valor = regra.get(campo)
        if valor is None:
            continue
        if isinstance(valor, bool) or not isinstance(valor, int) or valor < 0:
            raise ProfileValidationError(
                "As quantidades da regra de corte devem ser números inteiros não negativos."
            )


def _validar_etapa_de_habilitacao(etapa_id, etapas) -> None:
    """A Etapa que habilita a participar do sorteio, quando o Edital declara uma (021, R-012).

    **Sétimo campo, e opcional** — `null` significa "nenhuma", e é o caso dos quatro Editais lidos,
    em que a análise documental vem **depois** do sorteio. `null` e conjunto vazio são coisas
    diferentes: o primeiro diz que não há Etapa de habilitação, e o segundo diria que há e ninguém
    passou. Confundi-los esvaziaria um certame inteiro.

    Declarada, ela precisa ser uma das Etapas que o próprio marco enumera: uma Etapa de fora seria
    critério de entrada que a norma do marco não menciona, e ninguém saberia lê-lo no Edital.
    """
    if not etapa_id:
        return
    if str(etapa_id) not in {str(item) for item in etapas}:
        raise ProfileValidationError(
            f"«{nomes_do_sorteio.nome('qualifyingStageId')}» precisa ser uma das Etapas marcadas "
            "neste marco: uma Etapa de fora seria critério de entrada que a norma do marco "
            "não declara."
        )


def _validar_fonte_publicada(fonte) -> None:
    """A fonte declarada precisa ser uma que este sistema consulta (021, FR-076).

    Era texto livre, e o adaptador ignorava o argumento: um Edital podia declarar `Random.org`, o
    sistema consultava a Caixa de qualquer jeito, e o manifesto publicava uma fonte que nunca foi
    consultada. A identidade da fonte é conteúdo normativo — se ela não determina de onde a semente
    vem, não é conteúdo normativo de nada.
    """
    from processo_seletivo.sorteios.infrastructure.fontes import fontes_publicadas

    # O vocabulário **deste ambiente** (046, `FR-757`): em produção a fonte de demonstração não está
    # nele, e o conteúdo que a declara — por API, por reaproveitamento ou por Retificação — é
    # recusado aqui, pela mesma frase de qualquer fonte que o sistema não consulta.
    vocabulario = fontes_publicadas()
    if fonte not in vocabulario:
        raise ProfileValidationError(
            f"«{nomes_do_sorteio.nome('source')}»: este sistema não consulta {fonte!r}. "
            f"As que ele consulta são: {', '.join(sorted(vocabulario))}. Declarar uma fonte que o "
            "sistema não consulta faria o manifesto publicar uma origem que a semente não teve."
        )


def _validar_instante_da_ocorrencia(instante) -> None:
    """Quando a ocorrência acontece, publicado **antes** do congelamento (021, FR-077).

    **É este campo que impede descartar a ocorrência antes da hora.** Sem ele, bastava observar de
    manhã — a fonte ainda não publicou nada —, registrar a ausência como definitiva e deixar a
    regra de substituição avançar sozinha para a extração seguinte: a escolha da ocorrência voltava
    para a mesa, com a aparência de automatismo.

    Declarado, ele é norma: até esse instante, "a fonte não publicou" significa *ainda não*, e não
    *não haverá*.
    """
    from django.utils.dateparse import parse_datetime

    lido = parse_datetime(str(instante))
    if lido is None:
        raise ProfileValidationError(INSTANTE_ILEGIVEL)
    if lido.utcoffset() is None:
        raise ProfileValidationError(INSTANTE_SEM_FUSO)


def _validar_algoritmo_publicado(algoritmo) -> None:
    """O algoritmo declarado precisa ser um que este sistema executa (021, FR-027).

    Sem isto, o Edital declarava um nome, a constituição usava outro, e o manifesto publicava o
    nome declarado: quem reimplementasse a partir do que foi publicado chegaria a outra ordem — e
    concluiria, corretamente, que o sorteio não confere. O algoritmo é conteúdo normativo, e
    conteúdo normativo que o sistema não sabe executar é promessa.
    """
    from processo_seletivo.sorteios.domain.chave import ALGORITMOS

    if algoritmo not in ALGORITMOS:
        raise ProfileValidationError(
            f"«{nomes_do_sorteio.nome('algorithm')}»: este sistema não executa {algoritmo!r}. "
            f"Os que ele executa são: {', '.join(sorted(ALGORITMOS))}. Declarar um algoritmo que o "
            "sistema não executa faria o manifesto publicar um nome e a ordem vir de outro."
        )


def _regra_desconhecida(campo, regra, vocabulario) -> str:
    """A regra fora da lista, com as opções pelo rótulo que a tela mostra (207, FR-11115)."""
    opcoes = "; ".join(
        f"«{nomes_do_sorteio.rotulo_da_opcao(campo, opcao)}»" for opcao in sorted(vocabulario)
    )
    return (
        f"«{nomes_do_sorteio.nome(campo)}»: este sistema não aplica a regra declarada, {regra!r}. "
        f"Escolha entre {opcoes}."
    )


def _validar_substituicao_publicada(regra) -> None:
    """A regra de substituição precisa ser executável, e não só escrita (021, FR-015).

    Prosa não é aplicável "sem escolha humana no momento da execução": no dia da indisponibilidade
    alguém teria de decidir qual é a ocorrência substituta, que é a escolha que a FR-015 proíbe.
    """
    from processo_seletivo.sorteios.domain.substituicao import REGRAS

    if regra not in REGRAS:
        raise ProfileValidationError(_regra_desconhecida("substitutionRule/rule", regra, REGRAS))


def _validar_forma_da_ocorrencia(ocorrencia, regra, *, fonte=None) -> None:
    """A ocorrência declarada tem de ter a forma que a regra de substituição consome (035, FR-512).

    **É a sexta guarda, e ela chegou cinco depois das outras.** O algoritmo, a fonte, o instante e
    as duas regras já eram conferidos aqui; a ocorrência — o único campo cuja má declaração impede
    o sorteio de **rodar** — não era conferida em lugar nenhum, e aparecia neste módulo uma única
    vez, como rótulo. O domínio já a chamava de *concreta*; nada exigia que ela fosse.

    O que a ausência custava: quem escrevia a referência como uma pessoa escreve — com o número no
    meio e a fonte repetida no fim — publicava o Edital, congelava o universo e descobria no dia do
    sorteio, com o cronograma correndo e a única saída sendo Retificação.

    **A regra não é reescrita aqui** (FR-515). Quem responde é `substituicao.derivavel`, que aplica
    a própria derivação do motor. A regra de hoje é de uma linha, e copiá-la custaria menos do que
    importá-la — e as duas cópias divergiriam na primeira mudança, com a divergência aparecendo como
    a composição aceitando o que o sorteio recusa.
    """
    from processo_seletivo.sorteios.domain import conferencia
    from processo_seletivo.sorteios.domain.substituicao import derivavel
    from processo_seletivo.sorteios.infrastructure import fontes

    # **A forma que a fonte aceita vem antes da que a regra deriva** (116, FR-3623, D-001). A
    # Loteria Federal só aceita algarismos: `Concurso 6115` a regra deriva, e a Caixa recusa com
    # HTTP 400 no dia do sorteio. A forma é da fonte (FR-3625): a de demonstração continua aceitando
    # o que aceitava, e a fonte que não declara forma também. A recusa diz o valor e a correção.
    forma = fontes.forma_da_referencia(fonte) if fonte else None
    if forma is not None and conferencia.numero_do_concurso(ocorrencia) is None:
        raise ProfileValidationError(conferencia.mensagem_da_forma(ocorrencia))
    if not derivavel(ocorrencia, regra=regra):
        raise ProfileValidationError(
            f"«{nomes_do_sorteio.nome('occurrence')}» precisa terminar no número da extração, e "
            f"{ocorrencia!r} não termina: é do número final que sai a extração seguinte, "
            "quando a fonte não publica a declarada. A fonte já tem campo próprio; repeti-la "
            "depois do número põe o número no meio, e ali a regra não o encontra."
        )


def _validar_regra_publicada(regra) -> None:
    """Regra de normalização fora do vocabulário publicado é recusada na elaboração.

    Recusar aqui é o que impede o Edital de publicar uma regra que ninguém executa: o defeito
    apareceria no dia do sorteio, ao vivo, e não no dia em que alguém a escreveu.
    """
    from processo_seletivo.sorteios.domain.normalizacao import REGRAS

    if regra not in REGRAS:
        raise ProfileValidationError(_regra_desconhecida("normalization/rule", regra, REGRAS))


RECURSO_SEM_RESPOSTA = (
    "não diz se cabe recurso contra o resultado. Responda, no cartão do marco, se cabe recurso — e "
    "em quantos dias — ou se não cabe: sem a resposta, o Edital não publica."
)
# A mesma falta, dita a quem retifica: ali não há cartão — o campo é do próprio ato —, e o que não
# se publica é a Retificação (209, FR-11312, UX-3003). Achado da revisão do PR da `209`: com uma
# frase só, a recusa mandava procurar uma tela que a Retificação não tem.
RECURSO_SEM_RESPOSTA_NA_RETIFICACAO = (
    "não diz se cabe recurso contra o resultado. Declare nesta Retificação, no campo «Cabe recurso "
    "contra o resultado deste marco», se cabe — e em quantos dias — ou se não cabe: sem a "
    "resposta, a Retificação não é publicada."
)


def _validar_janela_recursal(janela, *, exigir_a_declaracao: bool = False) -> None:
    """A declaração do recurso precisa ser computável — e, para publicar, precisa existir (209).

    **A ausência é "ainda não respondido", e só o rascunho a admite** (209, FR-11305, FR-11310).
    Até a `209` ela era resposta — "o marco não declara nada" —, e o sistema a lia como recurso sem
    prazo (018, FR-028). Quem grava o rascunho chama sem exigir; quem confere o ato de publicação
    chama exigindo. O que se recusa nos dois é a declaração pela metade, que prometeria ao
    candidato um prazo que o sistema não sabe contar.

    `{}` é a ausência, como `None`: o rascunho guarda o campo com `default=dict`.
    """
    if janela is None or janela == {}:
        if exigir_a_declaracao:
            raise ProfileValidationError(RECURSO_SEM_RESPOSTA)
        return
    if not isinstance(janela, dict):
        raise ProfileValidationError(
            "A janela recursal do marco deve ser declarada como um objeto: cabe recurso, com o "
            "prazo em dias, ou não cabe."
        )
    if exigir_a_declaracao and not isinstance(janela.get("admits"), bool):
        # Objeto sem a resposta — `{"unit": …}` — é a ausência com outra roupa.
        raise ProfileValidationError(RECURSO_SEM_RESPOSTA)
    unidade = janela.get("unit", "DIAS_CORRIDOS")
    if unidade != "DIAS_CORRIDOS":
        # Dias úteis exigiriam o calendário de dias sem expediente, que o Edital não publica — e
        # contá-los sem esse calendário produziria um prazo errado com aparência de exato.
        raise ProfileValidationError(
            "A janela recursal só admite contagem em dias corridos: contar em dias úteis exige o "
            "calendário de dias sem expediente, que o Edital não publica."
        )
    if not janela.get("admits"):
        # Marco que não admite recurso não precisa de duração, e declarar uma seria contradição.
        return
    duracao = janela.get("durationDays")
    if duracao is None:
        raise ProfileValidationError(
            "O marco declara que admite recurso e não declara por quantos dias: uma janela sem "
            "duração não é computável, e prometeria ao candidato um prazo que ninguém sabe contar."
        )
    if not isinstance(duracao, int) or isinstance(duracao, bool) or duracao <= 0:
        raise ProfileValidationError(
            "A duração da janela recursal deve ser um número inteiro de dias maior que zero: "
            "prazo de zero dias não é prazo."
        )


def validate_profiles(profiles: list[dict]) -> None:
    if not profiles:
        raise ProfileValidationError("O Edital deve possuir ao menos um Perfil.")
    codes = [profile["code"] for profile in profiles]
    if len(codes) != len(set(codes)):
        raise ProfileValidationError("Códigos de Perfil não podem se repetir no Edital.")
    # O escopo que a referência cruzada do quadro precisa, e que só existe aqui: a distinção entre
    # "de outro Perfil" e "de Perfil nenhum deste Edital" pede conhecer os irmãos (025, FR-158).
    modalidades_do_edital = {
        str(modalidade["id"])
        for profile in profiles
        for modalidade in profile.get("competitionModalities") or []
        if modalidade.get("id")
    }
    for profile in profiles:
        validate_profile(profile, modalidades_do_edital=modalidades_do_edital)
