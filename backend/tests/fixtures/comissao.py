"""Um Processo publicado com Etapas — a precondição de tudo na 011.

`complete_draft` e `rascunho_de_selecao` não declaram Etapas: as features anteriores não
precisavam delas. A 011 precisa de duas no mesmo Edital, para que "alocado em A1 e não em A2"
seja demonstrável, e de um segundo Processo para que "Etapa de outro Processo" também seja.
"""

import contextlib

from tests.fixtures.arquivo_pdf import pdf_de
from tests.fixtures.edital import PROFILE_ID, complete_draft, identificador
from tests.fixtures.publicacao import publish_original

ETAPA_A1 = 410
ETAPA_A2 = 411
# Os Documentos Exigidos que a `012` precisa para abrir a inscrição como instrumento de trabalho.
# Ficam aqui, e não em `snapshot.py`, porque estes acompanham o mesmo `seed` das Etapas.
DOCUMENTO_A = 420
DOCUMENTO_B = 421


def etapas(seed=0, *, avaliacoes=None, maxima=None, minima="0.0000", decisoria=False):
    """As duas Etapas dos cenários. `avaliacoes` e `maxima` declaram o que a `012` acrescentou.

    Ficam opcionais de propósito: a maioria dos testes fala de Etapa **sem** declaração, que é o
    caso do Edital publicado antes do incremento — e é ali que a leitura da ausência vale.

    **A nota mínima nasce `"0.0000"`, e não ausente** (046, `FR-746`). A *Análise documental* é
    pontuada e eliminatória, e sem nota mínima a consolidação a recusa por inteiro — é o Edital que
    a `046` deixou de publicar, e esta fixture o publicava por padrão. Zero não elimina ninguém e
    não torna parecer obrigatório (012, `FR-033`): nada do que a Mesa e a distribuição exercitam
    muda.
    Quem precisa da Etapa sem nota mínima declara `minima=None` e publica como acervo
    (`publicar_processo_com_etapas(..., como_acervo=True)`).
    """
    declaracao = {}
    if avaliacoes is not None:
        declaracao["evaluationsPerRegistration"] = avaliacoes
    if maxima is not None:
        declaracao["maximumScore"] = maxima
    if minima is not None:
        declaracao["minimumScore"] = minima
    if decisoria:
        # A primeira Etapa passa a ser a análise documental dos Editais 35/57: eliminatória,
        # decisória e **sem nota** — nem mínima nem máxima, que ali não se aplicam (FR-121).
        declaracao = {
            **{chave: valor for chave, valor in declaracao.items() if "Score" not in chave},
            "forma": "DECISORIA",
            "rotuloFavoravel": "Deferido",
            "rotuloDesfavoravel": "Indeferido",
        }
    return [
        {
            "id": identificador(ETAPA_A1, seed),
            "name": "Análise documental",
            "order": 1,
            "eliminatory": True,
            "classificatory": False,
            "scheduleEventId": identificador(402, seed),
            **declaracao,
        },
        {
            "id": identificador(ETAPA_A2, seed),
            "name": "Prova didática",
            "order": 2,
            "eliminatory": False,
            "classificatory": True,
        },
    ]


def documentos_exigidos(seed=0):
    """Dois requisitos: um obrigatório para todos, um que ninguém precisa apresentar.

    O segundo existe para provar que **a lista é a dos requisitos**, e não a dos arquivos:
    requisito sem arquivo aparece como requisito sem arquivo (FR-025 da `012`).
    """
    return [
        {
            "id": identificador(DOCUMENTO_A, seed),
            "key": "identificacao",
            "name": "Documento de identificação",
            "instructions": "Frente e verso, em arquivo único.",
            "required": True,
            "order": 1,
        },
        {
            "id": identificador(DOCUMENTO_B, seed),
            "key": "diploma",
            "name": "Diploma de graduação",
            "required": True,
            "order": 2,
        },
    ]


def rascunho_com_etapas(seed=0, *, com_documentos=False, **declaracao):
    base = {**complete_draft(seed), "stages": etapas(seed, **declaracao)}
    if com_documentos:
        base["documentRequirements"] = documentos_exigidos(seed)
    return base


def publicar_processo_com_etapas(
    api_client,
    manager_headers,
    process_payload,
    *,
    seed=0,
    com_documentos=False,
    anexos=0,
    antes_de_submeter=None,
    como_acervo=False,
    **declaracao,
):
    """Cria, elabora, submete, homologa e publica — pelo canal administrativo, como a 009 faz.

    `como_acervo` publica o Edital que a `046` recusa — Etapa que a consolidação não conclui —
    como o acervo o tem: publicado antes dela (`tests/fixtures/legado.py`,
    `sem_as_regras_da_046`).
    """
    publicar = publish_original
    if como_acervo:
        from tests.fixtures.legado import publicar_como_acervo as publicar
    return publicar(
        api_client,
        manager_headers,
        process_payload,
        draft=rascunho_com_etapas(seed, com_documentos=com_documentos, **declaracao),
        anexos=anexos,
        antes_de_submeter=antes_de_submeter,
    )


def constituir(gestor, processo, pessoas, *, prefixo="constituir"):
    """Constitui a comissão pelo command, e devolve `{subject: membro}`.

    `prefixo` existe porque a chave de idempotência é derivada da posição: constituir em duas
    chamadas separadas reusaria `...-0` com outro conteúdo, e a reserva recusaria — corretamente.
    """
    from processo_seletivo.comissoes.application.comissao import adicionar_membro

    membros = {}
    for indice, (subject, funcao) in enumerate(pessoas):
        membro, _ = adicionar_membro(
            actor=gestor,
            processo_id=processo.id,
            identity_subject=subject,
            funcao=funcao,
            idempotency_key=f"{prefixo}-{processo.id}-{indice}",
            correlation_id="fixture",
        )
        membros[subject] = membro
    return membros


def alocar_em(gestor, processo, membro, edital, etapa_id, *, chave=None):
    from processo_seletivo.comissoes.application.alocacao import alocar

    alocacao, _ = alocar(
        actor=gestor,
        processo_id=processo.id,
        membro_id=membro.id,
        edital_id=edital.id,
        etapa_id=etapa_id,
        idempotency_key=chave or f"alocar-{membro.id}-{etapa_id}",
        correlation_id="fixture",
    )
    return alocacao


def inscrever(
    edital,
    quantos=1,
    *,
    primeiro=1,
    documentos=(),
    perfil=None,
    modalidades=None,
    grupos=None,
):
    """Inscrições **submetidas** — o único estado atribuível (FR-012).

    O protocolo é o que a tela mostra e o que a trilha guarda, então ele nasce aqui em vez de
    ficar em branco: sem ele, as asserções teriam de falar por UUID.

    **E nasce na forma que o domínio gera** — `INS-<ano>-…`, como `protocolo.gerar` (FR-062) —, com
    o número do candidato no lugar do sorteio para que a asserção que falha diga de quem ela fala.
    Um protocolo de quatro dígitos nus, que é o que esta fixture gravava, é indistinguível de ruído
    hexadecimal: todo dígito decimal também é dígito hex, e a página é cheia de UUID sorteado. Uma
    asserção `outra.protocolo not in corpo` acusava vazamento entre candidatos quando o sorteio
    calhava de conter `0801` — medido em ~1 execução em 1100, e foi o que derrubou
    `test_nada_de_terceiro_atravessa` uma única vez numa suíte completa. O prefixo é o que torna a
    busca por substring honesta; `protocolos_listados`, em `tests/interface/conftest.py`, contornava
    o mesmo defeito lendo a coluna da tabela.

    `perfil` existe porque o Perfil é derivado do `seed` do Edital, e o padrão aqui é o do `seed`
    zero: um cenário que publica dois Editais no mesmo teste — como os da 017 fazem para exercitar
    escopo alheio — precisa de `seed` próprio, e a inscrição tem de nascer no Perfil **daquele**
    Edital. Sem isto ela nasce num Perfil que o Edital não declara, e a classificação não a
    encontra: o universo sai vazio e nada acusa.

    `modalidades` é a autodeclaração, **gravada no envio, e não depois dele**: uma Modalidade só
    para todas, ou `{posição: Modalidade}` para algumas. Antes do A-03 os cenários declaravam pelo
    queryset sobre a inscrição já enviada, e o gatilho `inscricao_enviada_imutavel` recusa isso —
    como recusaria em produção. É o que o produto faz: a Modalidade é escolhida no rascunho.

    `grupos` é o grupo de prioridade de cada uma, `{posição: grupo}`, gravado no mesmo passo e pela
    mesma razão (204).
    """
    from django.utils import timezone

    from processo_seletivo.inscricoes.models import Inscricao
    from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada

    versao = VersaoConsolidada.objects.filter(edital=edital).latest("materialized_at")
    agora = timezone.now()
    criadas = []
    if modalidades is None or isinstance(modalidades, dict):
        por_posicao = modalidades or {}
    else:
        por_posicao = dict.fromkeys(range(quantos), modalidades)
    for posicao, numero in enumerate(range(primeiro, primeiro + quantos)):
        # **Nasce rascunho, e é promovida depois.** Documento de inscrição enviada não é alterado
        # nem criado — a guarda da 009 vale no agregado —, e a transição real acontece por
        # `compare_and_swap`, que atualiza pelo queryset. A fixture faz o mesmo percurso.
        inscricao = Inscricao.objects.create(
            created_at=agora,
            identity_subject=f"cpf:candidato-{numero:04d}",
            edital=edital,
            profile_id=perfil or PROFILE_ID,
            nome_civil=f"Candidata {numero}",
            cpf="111.444.777-35",
            cpf_normalizado="11144477735",
            email=f"candidata{numero}@exemplo.br",
        )
        # `documentos` vale para todas, ou `{posição: [requisitos]}` para algumas (115): o
        # aproveitamento precisa de quem enviou e de quem não enviou o mesmo documento.
        enviados = documentos.get(posicao, ()) if isinstance(documentos, dict) else documentos
        for requirement_id in enviados:
            anexar(inscricao, requirement_id)
        Inscricao.objects.filter(pk=inscricao.pk).update(
            status=Inscricao.Status.SUBMETIDA,
            protocolo=f"INS-{agora.year}-{numero:04d}",
            submitted_at=agora,
            versao_aceita=versao,
            declaracoes_aceitas_em=agora,
            modality_id=por_posicao.get(posicao),
            grupo_id=(grupos or {}).get(posicao),
        )
        inscricao.refresh_from_db()
        criadas.append(inscricao)
    return criadas


@contextlib.contextmanager
def sem_imutabilidade_da_enviada():
    """Desliga, pelo tempo do bloco, os dois gatilhos da `inscricoes/0007` (A-03). **Desvio.**

    Existe para os poucos casos que precisam de um estado que o produto não produz — um envio às
    23h58 de outro dia, uma autodeclaração que muda sobre as **mesmas** linhas para comparar a ordem
    antes e depois. Não é para montar cenário: a Modalidade vai em `inscrever(modalidades=…)`, que
    é o percurso do produto. Quem usar isto diz no próprio caso por que não há outro caminho.

    `ALTER TABLE` só na transação do caso, e religado no `finally`: um gatilho que ficasse desligado
    contaminaria os casos seguintes do mesmo worker sem acusar nada. Fora do PostgreSQL não há
    gatilho, e o bloco só roda.
    """
    from django.db import connection

    if connection.vendor != "postgresql":
        yield
        return
    gatilhos = (
        ("inscricoes_inscricao", "inscricao_enviada_imutavel"),
        ("inscricoes_documentosubmetido", "documento_da_enviada_imutavel"),
    )
    with connection.cursor() as cursor:
        # O PostgreSQL recusa `ALTER TABLE` com verificação de chave estrangeira pendente, que é o
        # que as fixtures deixam — o Django cria toda FK adiada. A razão de `como_producao`.
        cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")
        for tabela, gatilho in gatilhos:
            cursor.execute(f"ALTER TABLE {tabela} DISABLE TRIGGER {gatilho}")
        cursor.execute("SET CONSTRAINTS ALL DEFERRED")
    try:
        yield
    finally:
        # Transação abortada desfaz o `DISABLE` junto com o resto, e não aceita mais comando.
        if not connection.needs_rollback:
            with connection.cursor() as cursor:
                cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")
                for tabela, gatilho in gatilhos:
                    cursor.execute(f"ALTER TABLE {tabela} ENABLE TRIGGER {gatilho}")
                cursor.execute("SET CONSTRAINTS ALL DEFERRED")


def anexar(inscricao, requirement_id, *, corpo=b"conteudo do documento"):
    """Um documento apresentado, com o resumo que a integridade confere depois.

    O `content_hash` nasce do conteúdo real: é ele que sustenta "o que o avaliador abre é o que o
    candidato enviou", e forjá-lo faria o teste de divergência não testar nada.
    """
    import hashlib

    from django.core.files.uploadedfile import SimpleUploadedFile
    from django.utils import timezone

    from processo_seletivo.inscricoes.models import DocumentoSubmetido

    bytes_do_arquivo = pdf_de(corpo)
    return DocumentoSubmetido.objects.create(
        inscricao=inscricao,
        requirement_id=requirement_id,
        arquivo=SimpleUploadedFile(
            "documento.pdf", bytes_do_arquivo, content_type="application/pdf"
        ),
        nome_original="documento.pdf",
        tamanho=len(bytes_do_arquivo),
        content_hash=hashlib.sha256(bytes_do_arquivo).hexdigest(),
        uploaded_at=timezone.now(),
    )


def abrir_arquivo(client, url):
    """Consome a resposta de arquivo e fecha **o arquivo** — não a resposta.

    A cópia verificada é um `SpooledTemporaryFile`, e deixá-la pendurada é o vazamento que a suíte
    trata como erro. Mas `resposta.close()` dispara `request_finished`, que fecha a conexão do
    banco e derruba o resto do teste: fecha-se o que precisa ser fechado.
    """
    resposta = client.get(url)
    resposta.conteudo_servido = b""
    if getattr(resposta, "streaming", False):
        # Os bytes ficam guardados na própria resposta: consumir o iterador uma segunda vez
        # devolveria vazio, e quem quer conferir o que foi servido precisa deles.
        resposta.conteudo_servido = b"".join(resposta.streaming_content)
        arquivo_servido = getattr(resposta, "file_to_stream", None)
        if arquivo_servido is not None:
            arquivo_servido.close()
    return resposta
