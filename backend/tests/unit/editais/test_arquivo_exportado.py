"""O arquivo de Edital exportado, sem banco: empacotar, abrir e recusar (253, FR-15710 a FR-15714).

O arquivo recebido é entrada não confiável. O que este módulo prende é que **toda** forma de
arquivo ruim termina em `Recusa`, com frase para quem compõe, e nunca em outra exceção.
"""

import io
import json
import zipfile

import pytest

from processo_seletivo.editais.exportacao import Limites, arquivo, instalacao, megabytes, refazer
from processo_seletivo.editais.exportacao import retrato as fotografia
from processo_seletivo.shared.canonical import canonical_sha256

PDF = b"%PDF-1.4\n% anexo\n%%EOF\n"
LIMITES = Limites(
    arquivo=1024 * 1024, descomprimido=2 * 1024 * 1024, conteudo=256 * 1024, anexo=64 * 1024
)
VIGENTE = 34
CONVERTIDAS = frozenset(range(4, VIGENTE + 1))


def conteudo(**extras):
    resumo = __import__("hashlib").sha256(PDF).hexdigest()
    return {
        "schemaVersion": VIGENTE,
        "profiles": [{"id": "p1", "code": "P1", "name": "Polo", "immediateVacancies": 3}],
        "schedule": [],
        "stages": [],
        "attachments": [{"id": "a1", "label": "ANEXO I", "order": 1, "artifactHash": resumo}],
        **extras,
    }


def empacotado(conteudo_=None, anexos=None):
    conteudo_ = conteudo_ or conteudo()
    return arquivo.empacotar(
        conteudo=conteudo_,
        resumo_do_conteudo=canonical_sha256(conteudo_),
        origem={"edital": "1/2027"},
        instalacao={"recursos": {}, "fontes_do_sorteio": []},
        depois_de_publicar=refazer.vazio(),
        anexos=anexos
        if anexos is not None
        else [({"id": "a1", "rotulo": "ANEXO I", "nome": "a.pdf"}, PDF)],
    )


def abrir(dados, limites=LIMITES):
    return arquivo.abrir(
        dados,
        limites=limites,
        versao_vigente=VIGENTE,
        versoes_convertidas=CONVERTIDAS,
        resumir=canonical_sha256,
    )


def regravado(dados, troca):
    """O mesmo zip com os itens que `troca` devolver: `(nome, corpo)` ou `None` para tirar."""
    origem = zipfile.ZipFile(io.BytesIO(dados))
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, "w") as novo:
        for info in origem.infolist():
            item = troca(info.filename, origem.read(info.filename))
            if item is not None:
                novo.writestr(*item)
    return memoria.getvalue()


def test_o_que_se_empacota_e_o_que_se_abre():
    aberto = abrir(empacotado())

    assert aberto.conteudo == conteudo()
    assert list(aberto.anexos.values()) == [PDF]
    assert aberto.dados_do_anexo("a1")["nome"] == "a.pdf"
    assert aberto.versao == VIGENTE and aberto.bytes == len(empacotado())


def test_o_mesmo_conteudo_da_os_mesmos_bytes():
    assert empacotado() == empacotado()


def test_dois_anexos_com_os_mesmos_bytes_sao_um_item_so():
    dois = conteudo()
    dois["attachments"].append({**dois["attachments"][0], "id": "a2", "order": 2})
    dados = empacotado(
        dois,
        [
            ({"id": "a1", "rotulo": "I", "nome": "a.pdf"}, PDF),
            ({"id": "a2", "rotulo": "II", "nome": "b.pdf"}, PDF),
        ],
    )

    assert (
        len([n for n in zipfile.ZipFile(io.BytesIO(dados)).namelist() if n.startswith("anexos/")])
        == 1
    )
    assert abrir(dados).dados_do_anexo("a2")["nome"] == "b.pdf"


def test_o_zip_se_reconhece_pelo_comeco_e_nao_pelo_nome():
    assert arquivo.e_arquivo_exportado(empacotado()[:2])
    assert not arquivo.e_arquivo_exportado(b'{"contrato": "gps.edital.configuracao/1"}')
    assert not arquivo.e_arquivo_exportado(b"")


CASOS = {
    "não é zip": (lambda d: b"%PDF-1.4 qualquer coisa", arquivo.NAO_E_DO_GPS),
    "zip vazio": (lambda d: regravado(d, lambda n, c: None), arquivo.NAO_E_DO_GPS),
    "sem o conteúdo": (
        lambda d: regravado(d, lambda n, c: None if n == "conteudo.json" else (n, c)),
        arquivo.NAO_E_DO_GPS,
    ),
    "item com caminho": (
        lambda d: regravado(
            d, lambda n, c: ("../../etc/passwd", c) if n.startswith("anexos/") else (n, c)
        ),
        arquivo.NAO_E_DO_GPS,
    ),
    "anexo com nome que não é resumo": (
        lambda d: regravado(
            d, lambda n, c: ("anexos/formulario.pdf", c) if n.startswith("anexos/") else (n, c)
        ),
        arquivo.NAO_E_DO_GPS,
    ),
    "anexo trocado sob o mesmo nome": (
        lambda d: regravado(d, lambda n, c: (n, PDF + b"x") if n.startswith("anexos/") else (n, c)),
        arquivo.ALTERADO,
    ),
    "anexo retirado": (
        lambda d: regravado(d, lambda n, c: None if n.startswith("anexos/") else (n, c)),
        arquivo.ALTERADO,
    ),
    "conteúdo com chave repetida": (
        lambda d: regravado(
            d,
            lambda n, c: (n, b'{"schemaVersion": 34, "schemaVersion": 34}')
            if n == "conteudo.json"
            else (n, c),
        ),
        arquivo.NAO_E_DO_GPS,
    ),
    "conteúdo que não é objeto": (
        lambda d: regravado(d, lambda n, c: (n, b"[1, 2, 3]") if n == "conteudo.json" else (n, c)),
        arquivo.NAO_E_DO_GPS,
    ),
    "conteúdo com NaN": (
        lambda d: regravado(
            d, lambda n, c: (n, b'{"schemaVersion": NaN}') if n == "conteudo.json" else (n, c)
        ),
        arquivo.NAO_E_DO_GPS,
    ),
    "conteúdo fundo demais": (
        lambda d: regravado(
            d, lambda n, c: (n, b"[" * 50_000 + b"]" * 50_000) if n == "conteudo.json" else (n, c)
        ),
        arquivo.NAO_E_DO_GPS,
    ),
    "conteúdo que não é UTF-8": (
        lambda d: regravado(d, lambda n, c: (n, b"\xff\xfe{}") if n == "conteudo.json" else (n, c)),
        arquivo.NAO_E_DO_GPS,
    ),
    "versão que não é número": (
        lambda d: regravado(
            d, lambda n, c: (n, b'{"schemaVersion": true}') if n == "conteudo.json" else (n, c)
        ),
        arquivo.NAO_E_DO_GPS,
    ),
}


@pytest.mark.parametrize("caso", sorted(CASOS))
def test_o_arquivo_ruim_e_recusado_com_o_motivo(caso):
    estragar, esperado = CASOS[caso]

    with pytest.raises(arquivo.Recusa) as recusa:
        abrir(estragar(empacotado()))

    assert recusa.value.codigo == esperado
    assert recusa.value.mensagem.endswith(".") and "Traceback" not in recusa.value.mensagem


def test_o_anexo_que_nao_e_pdf_e_recusado():
    import hashlib

    exe = b"MZ isto nao e um pdf"
    com_exe = conteudo()
    com_exe["attachments"][0]["artifactHash"] = hashlib.sha256(exe).hexdigest()

    with pytest.raises(arquivo.Recusa) as recusa:
        abrir(empacotado(com_exe, [({"id": "a1", "rotulo": "I", "nome": "a.pdf"}, exe)]))
    assert recusa.value.codigo == arquivo.ANEXO_INVALIDO


@pytest.mark.parametrize(
    ("limites", "frase"),
    [
        (
            Limites(arquivo=100, descomprimido=10**7, conteudo=10**6, anexo=10**6),
            "o GPS aceita até",
        ),
        (
            Limites(arquivo=10**7, descomprimido=10**7, conteudo=50, anexo=10**6),
            "maior do que o GPS aceita",
        ),
        (
            Limites(arquivo=10**7, descomprimido=10**7, conteudo=10**6, anexo=5),
            "maior do que o GPS aceita",
        ),
        (Limites(arquivo=10**7, descomprimido=200, conteudo=10**6, anexo=10**6), "aceita"),
        (
            Limites(arquivo=10**7, descomprimido=10**7, conteudo=10**6, anexo=10**6, anexos=0),
            "anexos",
        ),
    ],
    ids=["arquivo", "conteúdo", "anexo", "total descomprimido", "quantidade de anexos"],
)
def test_cada_limite_recusa_antes_de_interpretar(limites, frase):
    with pytest.raises(arquivo.Recusa) as recusa:
        abrir(empacotado(), limites)

    assert recusa.value.codigo == arquivo.GRANDE_DEMAIS
    assert frase in recusa.value.mensagem


def test_o_conteudo_que_incha_ao_descomprimir_para_no_limite():
    # 8 MB de zeros cabem em poucos kB comprimidos: o que conta é o que sai, e não o que entra.
    inchado = conteudo(sections=[{"key": "x", "content": "0" * (8 * 1024 * 1024)}])
    dados = empacotado(inchado)
    assert len(dados) < LIMITES.arquivo

    with pytest.raises(arquivo.Recusa) as recusa:
        abrir(dados)
    assert recusa.value.codigo == arquivo.GRANDE_DEMAIS


def test_nenhum_byte_trocado_derruba_a_leitura():
    """Um byte por vez, ao longo do arquivo: recusa ou leitura, e nunca outra exceção."""
    dados = empacotado()
    recusados = 0
    for posicao in range(0, len(dados), 7):
        mexido = bytearray(dados)
        mexido[posicao] ^= 0xFF
        try:
            abrir(bytes(mexido))
        except arquivo.Recusa:
            recusados += 1
    assert recusados > len(dados) // 7 * 0.8


@pytest.mark.parametrize(
    ("versao", "esperado"),
    [(VIGENTE + 1, arquivo.VERSAO_MAIS_NOVA), (3, arquivo.VERSAO_ANTIGA)],
)
def test_a_versao_do_conteudo_e_conferida_antes_do_resumo(versao, esperado):
    de_outra = conteudo(schemaVersion=versao)

    with pytest.raises(arquivo.Recusa) as recusa:
        abrir(empacotado(de_outra))

    assert recusa.value.codigo == esperado
    assert recusa.value.o_que_fazer


def test_o_tamanho_se_diz_como_a_pessoa_le():
    assert megabytes(4_300) == "4 kB"
    assert megabytes(1) == "1 kB"
    assert megabytes(32 * 1024 * 1024) == "32 MB"
    assert megabytes(int(2.5 * 1024 * 1024)) == "2,5 MB"


# ---- os recursos da instalação -------------------------------------------------------------------


def _instalacao(**recursos):
    return {
        "recursos": {chave: False for chave in instalacao.CHAVES} | recursos,
        "fontes_do_sorteio": ["Loteria Federal"],
    }


COM_MARCO = {"profiles": [{"classificationMilestones": [{"id": "m"}]}], "stages": []}


def test_so_as_chaves_da_lista_e_so_sim_ou_nao_sao_lidas_do_arquivo():
    lida = instalacao.declarada(
        {
            "instalacao": {
                "recursos": {
                    "renuncia_a_vaga": True,
                    "avisos_aos_candidatos": "sim",
                    "SECRET_KEY": "x",
                },
                "fontes_do_sorteio": ["Loteria Federal", 7],
                "DATABASE_URL": "postgres://",
            }
        }
    )

    assert lida == {
        "recursos": {"renuncia_a_vaga": True},
        "fontes_do_sorteio": ["Loteria Federal", "7"],
    }
    assert instalacao.declarada({}) is None
    assert instalacao.declarada({"instalacao": {"recursos": {"outra": True}}}) is None


def test_a_diferenca_que_mais_pesa_vem_primeiro_e_a_que_nao_alcanca_nao_vem():
    origem = _instalacao(renuncia_a_vaga=True, central_de_captacao=True, verificacao_por_video=True)
    destino = _instalacao()
    com_video = {**COM_MARCO, "stages": [{"name": "Heteroidentificação", "videoOption": True}]}

    sem_video = instalacao.diferencas(origem, destino, COM_MARCO)
    com = instalacao.diferencas(origem, destino, com_video)

    assert [d["chave"] for d in sem_video] == ["renuncia_a_vaga", "central_de_captacao"]
    assert [d["nivel"] for d in com] == [
        instalacao.IMPEDE_A_PUBLICACAO,
        instalacao.REVISAR,
        instalacao.INFORMA,
    ]
    assert "«Heteroidentificação»" in com[0]["consequencia"]
    # Sem marco, a renúncia não alcança o Edital.
    assert [d["chave"] for d in instalacao.diferencas(origem, destino, {"profiles": [{}]})] == [
        "central_de_captacao"
    ]


def test_instalacoes_iguais_nao_tem_diferenca_e_sem_declaracao_nao_ha_comparacao():
    assert instalacao.diferencas(_instalacao(), _instalacao(), COM_MARCO) == []
    assert instalacao.diferencas(None, _instalacao(), COM_MARCO) is None


def test_a_fonte_ausente_se_troca_em_todo_metodo_e_so_nela():
    edital = {
        "drawMethod": {"source": "Fonte de demonstração", "algorithm": "A"},
        "profiles": [
            {
                "classificationMilestones": [
                    {"id": "m1", "drawMethod": {"source": "Loteria Federal"}}
                ]
            },
            {
                "classificationMilestones": [
                    {"id": "m2", "drawMethod": {"source": "Fonte de demonstração"}}
                ]
            },
        ],
    }
    ausentes = instalacao.fontes_ausentes(edital, ["Loteria Federal"])

    trocado = instalacao.com_a_fonte(edital, ausentes, "Loteria Federal")

    assert ausentes == ["Fonte de demonstração"]
    assert instalacao.fontes_do_edital(trocado) == ["Loteria Federal"]
    assert trocado["drawMethod"]["algorithm"] == "A"
    assert edital["drawMethod"]["source"] == "Fonte de demonstração"  # o original não muda


# ---- o que se refaz e o que mudou ----------------------------------------------------------------


def test_o_que_se_refaz_sai_na_ordem_em_que_o_certame_pede():
    frases = refazer.linhas(
        {
            "documentos_da_formalizacao": True,
            "agendas": ["Entrevista"],
            "textos_depois_da_vaga": ["Polo Serra"],
            "orientacoes_de_atendimento": True,
            "sequencias_transcritas": ["Polo Serra"],
        }
    )

    assert [frase.split()[1] for frase in frases] == [
        "agenda",
        "sequência",
        "orientações",
        "texto",
        "definição",
    ]
    assert refazer.linhas(None) == [] and refazer.linhas({"agendas": "Entrevista"}) == []


def test_o_retrato_conta_o_que_mudou_saiu_e_entrou():
    antes = {
        "schedule": [
            {"id": "e1", "startAt": "2027-03-01", "status": "PLANEJADO"},
            {"id": "e2", "startAt": "2027-03-02"},
        ],
        "drawMethod": {"source": "Loteria Federal", "occurrence": "5900"},
        "profiles": [{"id": "p1", "name": "Polo", "immediateVacancies": 3}],
    }
    foto = fotografia.tirar(antes)
    depois = json.loads(json.dumps(antes))
    depois["schedule"][0]["startAt"] = "2027-04-01"
    depois["schedule"][0]["status"] = "REALIZADO"  # a situação do Evento não é configuração
    depois["schedule"].pop()
    depois["schedule"].append({"id": "e3", "startAt": "2027-05-01"})
    depois["drawMethod"]["occurrence"] = "5901"  # a extração é de cada certame
    depois["profiles"][0]["immediateVacancies"] = 5

    linhas = {linha["parte"]: linha for linha in fotografia.comparar(foto, depois)}

    assert (
        linhas["cronograma"]["frase"]
        == "1 Evento alterado, 1 Evento retirado, 1 Evento acrescentado"
    )
    assert linhas["classificacao"]["preservado"]
    assert linhas["perfis"]["preservado"]  # as vagas contam em "Vagas e reservas"
    assert linhas["vagas"]["frase"] == "1 item alterado"
    assert all(
        len(resumo) == 16
        for chave, parte in foto.items()
        if chave != fotografia.ORDEM
        for resumo in parte.values()
    )


def _com_documentos(ordens):
    return {
        "documentRequirements": [
            {"id": f"d{i}", "name": f"Documento {i}", "order": ordem}
            for i, ordem in enumerate(ordens, start=1)
        ]
    }


def _documentos(foto, depois):
    return next(
        linha for linha in fotografia.comparar(foto, depois) if linha["parte"] == "documentos"
    )


def test_renumerar_a_ordem_nao_e_mudar():
    """A etapa Inscrição grava os documentos de 1 a N; o modelo trazia 7, 8, 9, 12."""
    foto = fotografia.tirar(_com_documentos([7, 8, 9, 12]))

    assert _documentos(foto, _com_documentos([1, 2, 3, 4]))["preservado"]


def test_retirar_um_item_nao_marca_os_seguintes_como_alterados():
    foto = fotografia.tirar(_com_documentos([1, 2, 3, 4, 5, 6, 7]))
    depois = _com_documentos([1, 2, 3, 4, 5, 6, 7])
    del depois["documentRequirements"][1]
    for ordem, documento in enumerate(depois["documentRequirements"], start=1):
        documento["order"] = ordem

    assert _documentos(foto, depois)["frase"] == "1 documento retirado"


def test_trocar_dois_itens_de_lugar_aparece_como_ordem_alterada():
    foto = fotografia.tirar(_com_documentos([1, 2, 3]))

    linha = _documentos(foto, _com_documentos([2, 1, 3]))

    assert not linha["preservado"] and linha["frase"] == "ordem alterada"


def test_a_ordem_do_barema_vale_dentro_de_cada_etapa():
    def etapas(primeira, segunda):
        return {
            "stages": [
                {"id": "e1", "order": primeira, "criteria": [{"id": "c1", "order": 1}]},
                {"id": "e2", "order": segunda, "criteria": [{"id": "c2", "order": 1}]},
            ]
        }

    linhas = {
        linha["parte"]: linha
        for linha in fotografia.comparar(fotografia.tirar(etapas(1, 2)), etapas(2, 1))
    }

    # Trocar as Etapas de lugar é mudança das Etapas, e não do barema de cada uma.
    assert linhas["etapas"]["frase"] == "ordem alterada"
    assert linhas["barema"]["preservado"]


def test_o_retrato_sem_a_ordem_nao_diz_que_a_ordem_mudou():
    foto = fotografia.tirar(_com_documentos([1, 2]))
    del foto[fotografia.ORDEM]

    assert _documentos(foto, _com_documentos([2, 1]))["preservado"]


def test_a_parte_que_o_retrato_nao_tem_nao_e_dita_preservada():
    assert fotografia.comparar({"cronograma": {}}, {"schedule": []})[0]["parte"] == "cronograma"
    assert len(fotografia.comparar({"cronograma": {}}, {})) == 1
    assert fotografia.comparar(None, {}) == []
