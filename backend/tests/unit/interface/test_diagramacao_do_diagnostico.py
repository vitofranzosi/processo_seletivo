"""A composição do relatório do diagnóstico, sem banco (223, FR-12552, FR-12553, FR-12556).

A composição recebe a leitura pronta — aqui, um dicionário montado à mão, na forma do que
`pagina.ler` devolve — e a dispõe em blocos. O que se confere é a ordem dos blocos, as colunas, o
que nunca entra, o determinismo, e que um caractere sem grafia não impede o relatório.
"""

import uuid
from datetime import UTC, datetime

from processo_seletivo.diagnostico.application import pagina
from processo_seletivo.diagnostico.domain import nomes
from processo_seletivo.interface import diagnostico_do_ambiente_pdf as pdf
from processo_seletivo.interface.diagramacao import Tabela, TituloDeSecao
from tests.interface.test_fluxo import texto_de_pdf_bytes

EMISSAO = uuid.UUID("11111111-2222-4333-8444-555555555555")
GERADO_EM = datetime(2026, 12, 24, 13, 11, tzinfo=UTC)
QUANDO = datetime(2026, 12, 24, 13, 2, tzinfo=UTC)


def _linha(codigo, nome, situacao, *, grupo="Banco de dados", critica=False, **outros):
    return {
        "codigo": codigo,
        "ancora": f"v-{codigo}",
        "nome": nome,
        "grupo": grupo,
        "critica": critica,
        "situacao": situacao,
        "rotulo": nomes.ROTULO_DA_SITUACAO[situacao].capitalize(),
        "nivel": "testado",
        "evidencia": outros.pop("evidencia", "Conferido."),
        "pede_acao": situacao not in (nomes.OPERACIONAL, nomes.NAO_SE_APLICA),
        "depende": "Nada funciona sem isto.",
        "o_que_fazer": "No servidor, confira o serviço (`systemctl status`).",
        "responsavel": "infraestrutura",
        "quando": QUANDO,
        "vencido": False,
        **outros,
    }


def _degrau(numero, nome, situacao, *, de_pessoa=False, **outros):
    return {
        **_linha(f"degrau-{numero}", nome, situacao),
        "numero": numero,
        "de_pessoa": de_pessoa,
        "pede_acao": False,
        **outros,
    }


def _dados(**trocas):
    banco = _linha("banco", "Leitura e gravação", nomes.OPERACIONAL, critica=True)
    despacho = _linha(
        "rotina-despacho-dos-avisos",
        "Despacho dos avisos",
        nomes.FALHA,
        grupo="Rotinas agendadas",
        critica=True,
        evidencia="O despacho dos avisos não roda há 42 minutos.",
    )
    backup = _linha(
        "evidencia-backup",
        "Último backup bem-sucedido",
        nomes.NAO_VERIFICADO,
        grupo="Infraestrutura",
    )
    dados = {
        "veredito": {
            "codigo": nomes.COMPROMETIDO,
            "rotulo": "comprometido",
            "titulo": "Ambiente comprometido",
            "classe": "invalido",
            "pesam": [{**despacho, "especie": pagina.EM_FALHA}],
            "sem_execucao": False,
            "operacionais": 1,
            "fora_do_veredito": [],
        },
        "identificacao": {
            "producao": True,
            "ambiente": "Produção — selecao.exemplo.test",
            "versao_verificada": True,
            "versao": "Versão 1a2b3c4d5e6f.",
            "continua": QUANDO,
            "completa": QUANDO,
            "origem_da_completa": "Bia Institucional",
            "completa_de_pessoa": True,
        },
        "fora_de_producao": False,
        "capacidades": [
            {"nome": "Inscrição de candidatos", "rotulo": "Operacional", "determinam": []},
            {
                "nome": "Convocação e notificações",
                "rotulo": "Comprometida",
                "determinam": [despacho],
            },
        ],
        "declaracao": pagina.DECLARACAO_DAS_CAPACIDADES,
        "contagem": "3 verificações: 1 operacional, 1 em falha e 1 não verificada.",
        "grupos": [
            {"nome": "Banco de dados", "linhas": [banco]},
            {"nome": "Correio", "linhas": []},
            {"nome": "Rotinas agendadas", "linhas": [despacho]},
        ],
        "degraus": {
            "lista": [
                _degrau(1, "Configurado", nomes.OPERACIONAL),
                _degrau(2, "Conexão e autenticação", nomes.OPERACIONAL),
                _degrau(
                    3,
                    "Mensagem aceita pelo servidor",
                    nomes.NAO_VERIFICADO,
                    de_pessoa=True,
                    limite="Aceita pelo servidor não é entregue.",
                    quando=None,
                ),
                _degrau(4, "Recebimento confirmado", nomes.NAO_VERIFICADO, de_pessoa=True),
                _degrau(5, "Entrada do candidato concluída", nomes.ATENCAO),
            ]
        },
        "infraestrutura": [backup],
        "nao_verifica": pagina.NAO_VERIFICA,
    }
    dados.update(trocas)
    return dados


def exemplar():
    """O cenário do lote de conformidade de PDF/A (223, FR-12556): as seis situações, uma
    capacidade em cada um dos quatro estados e os cinco degraus, com os dois de pessoa informados.
    """
    despacho = _linha(
        "rotina-despacho-dos-avisos",
        "Despacho dos avisos",
        nomes.FALHA,
        grupo="Rotinas agendadas",
        critica=True,
        evidencia="O despacho dos avisos não roda há 42 minutos.",
    )
    relogio = _linha(
        "data-e-hora",
        "Data e hora",
        nomes.ATENCAO,
        grupo="Ambiente",
        evidencia="Aplicação e banco marcam a hora com 4,20 s de diferença.",
    )
    restauracao = _linha(
        "evidencia-restauracao",
        "Último teste de restauração",
        nomes.NAO_VERIFICADO,
        grupo="Infraestrutura",
        critica=True,
        evidencia="Não há registro de teste de restauração.",
    )
    dados = _dados(
        grupos=[
            {"nome": "Ambiente", "linhas": [relogio]},
            {
                "nome": "Banco de dados",
                "linhas": [_linha("banco", "Leitura e gravação", nomes.OPERACIONAL, critica=True)],
            },
            {
                "nome": "Entrada da equipe",
                "linhas": [
                    _linha(
                        "diretorio-institucional",
                        "Diretório institucional",
                        nomes.NAO_CONFIGURADO,
                        grupo="Entrada da equipe",
                        critica=True,
                        evidencia="Nenhum diretório está declarado para este ambiente.",
                    )
                ],
            },
            {
                "nome": "Rotinas agendadas",
                "linhas": [
                    despacho,
                    _linha(
                        "rotina-eventos-de-conversao",
                        "Envio dos eventos de conversão",
                        nomes.NAO_SE_APLICA,
                        grupo="Rotinas agendadas",
                        evidencia="A integração está desligada.",
                    ),
                ],
            },
        ],
        infraestrutura=[restauracao],
        capacidades=[
            {"nome": "Inscrição de candidatos", "rotulo": "Atenção", "determinam": [relogio]},
            {"nome": "Submissão de documentos", "rotulo": "Operacional", "determinam": []},
            {
                "nome": "Convocação e notificações",
                "rotulo": "Comprometida",
                "determinam": [despacho],
            },
            {
                "nome": "Recuperação de dados",
                "rotulo": "Não comprovada",
                "determinam": [restauracao],
            },
        ],
        contagem="6 verificações: 1 operacional, 1 de atenção, 1 em falha, 1 não verificada, "
        "1 não configurada e 1 que não se aplica.",
    )
    dados["veredito"]["pesam"] = [
        {**despacho, "especie": pagina.EM_FALHA},
        {**restauracao, "especie": pagina.SEM_EVIDENCIA},
    ]
    dados["veredito"]["fora_do_veredito"] = [
        "Recebimento confirmado: Quem pediu informou que a mensagem não chegou."
    ]
    dados["degraus"]["lista"][2:4] = [
        _degrau(
            3,
            "Mensagem aceita pelo servidor",
            nomes.OPERACIONAL,
            de_pessoa=True,
            evidencia="Aceita pelo servidor em 24/12/2026, 10:05.",
            limite="Aceita pelo servidor não é entregue.",
        ),
        _degrau(
            4,
            "Recebimento confirmado",
            nomes.FALHA,
            de_pessoa=True,
            evidencia="Quem pediu informou que a mensagem não chegou, em 24/12/2026, 10:40.",
            limite="A caixa institucional não prova a entrega a outros provedores.",
        ),
    ]
    return pdf.compor(
        dados,
        emissao=EMISSAO,
        gerado_em=GERADO_EM,
        gerado_por="Inês Institucional",
        endereco_publico="selecao.exemplo.test",
    )


def test_o_exemplar_do_lote_tem_as_seis_situacoes_os_quatro_estados_e_os_cinco_degraus():
    """FR-12556: é o que o veraPDF confere no CI, e precisa exercitar o documento inteiro."""
    texto = _texto(exemplar())

    for situacao in nomes.SITUACOES:
        assert nomes.ROTULO_DA_SITUACAO[situacao].capitalize() in texto, situacao
    for estado in ("Operacional", "Atenção", "Comprometida", "Não comprovada"):
        assert estado in texto
    for numero in ("Configurado", "Conexão e autenticação", "Recebimento confirmado"):
        assert numero in texto
    assert "Entrada do candidato concluída" in texto and "Mensagem aceita pelo servidor" in texto


def _documento(dados=None):
    return pdf.documento(
        dados or _dados(),
        emissao=EMISSAO,
        gerado_em=GERADO_EM,
        gerado_por="Inês Institucional",
        endereco_publico="selecao.exemplo.test",
    )


def _compor(dados=None):
    return pdf.compor(
        dados or _dados(),
        emissao=EMISSAO,
        gerado_em=GERADO_EM,
        gerado_por="Inês Institucional",
        endereco_publico="selecao.exemplo.test",
    )


def _texto(conteudo):
    return " ".join(texto_de_pdf_bytes(conteudo).split())


def test_os_blocos_vem_na_ordem_do_contrato():
    """contracts/relatorio.md, §2: do veredito ao que o diagnóstico não verifica."""
    titulos = [b.marcador for b in _documento().blocos if isinstance(b, TituloDeSecao)]

    assert titulos == [
        "Veredito",
        "O que o GPS consegue fazer agora",
        "Fora do veredito",
        "Verificações do GPS, por grupo",
        "Comunicação por e-mail",
        "Infraestrutura",
        "O que o diagnóstico não verifica",
    ]


def test_a_tabela_de_verificacoes_traz_a_criticidade_e_o_nivel_de_evidencia():
    """FR-12552: verificação com a criticidade, situação, nível, evidência e quando."""
    tabelas = [b for b in _documento().blocos if isinstance(b, Tabela)]
    do_grupo = next(t for t in tabelas if t.resumo == "Verificações do grupo Banco de dados")

    assert do_grupo.cabecalho == [
        "Verificação",
        "Situação",
        "Nível de evidência",
        "O que foi verificado",
        "Quando",
    ]
    assert do_grupo.linhas[0][:3] == ["Leitura e gravação (crítica)", "Operacional", "testado"]
    # O grupo sem linha própria — o do correio, cujas verificações são os degraus — não vira tabela.
    assert "Verificações do grupo Correio" not in [t.resumo for t in tabelas]
    assert all(t.resumo for t in tabelas), "toda tabela tem nome para o leitor de tela"


def test_o_arquivo_diz_o_que_e_e_traz_a_emissao_no_pe_de_cada_pagina():
    documento = _documento()
    conteudo = documento.compor()
    texto = _texto(conteudo)

    assert conteudo.startswith(b"%PDF-1.") and b"pdfaid:part" in conteudo
    assert "Relatório técnico. Não é ato do certame." in texto
    # Uma vez na ficha da abertura, e uma no pé de cada página: é o que se confere contra a trilha.
    assert texto.count(str(EMISSAO)) == len(documento.paginas) + 1
    assert f"página 1 de {len(documento.paginas)}" in texto
    assert "Diagnóstico do ambiente · produção" in texto
    assert "selecao.exemplo.test" in texto
    assert pagina.DECLARACAO_DAS_CAPACIDADES in texto
    assert "A verificação operacional não muda esse resultado." in texto
    assert (
        "Crítica em falha — Despacho dos avisos: O despacho dos avisos não roda há 42 minutos."
        in texto
    )
    assert "O que fazer: No servidor, confira o serviço (systemctl status)." in texto
    assert pagina.FORA_DO_VEREDITO in texto
    assert "Aceita pelo servidor não é entregue." in texto
    assert pagina.AVISO_DE_ORIGEM.split(".")[0] in texto


def test_so_quem_gerou_e_nomeado():
    """FR-12553, Q-PAG-4: quem pediu a verificação consta como "pessoa"."""
    texto = _texto(_compor())

    assert "por Inês Institucional" in texto
    assert "Bia Institucional" not in texto
    assert ", por pessoa" in texto


def test_a_mesma_leitura_com_a_mesma_emissao_da_os_mesmos_bytes():
    """FR-12556: nada na composição lê relógio."""
    assert _compor() == _compor()
    outra = pdf.compor(
        _dados(),
        emissao=uuid.UUID("99999999-2222-4333-8444-555555555555"),
        gerado_em=GERADO_EM,
        gerado_por="Inês Institucional",
    )
    assert outra != _compor()


def test_o_caractere_sem_grafia_nao_impede_o_relatorio():
    """contracts/relatorio.md, §5: o relatório é mais necessário quando o ambiente tem problema."""
    assert pdf.grafado("servidor ≥ 99% \u200bok ●") == "servidor [?] 99% ok •"
    estranho = _linha(
        "banco",
        "Leitura e gravação",
        nomes.FALHA,
        evidencia="O servidor respondeu ≥ 3 vezes com ✓ e 日本.",
    )

    texto = _texto(_compor(_dados(grupos=[{"nome": "Banco de dados", "linhas": [estranho]}])))

    assert "O servidor respondeu [?] 3 vezes com [?] e [?][?]." in texto


def test_sem_execucao_o_relatorio_sai_e_diz_que_nada_foi_verificado():
    """O caso-limite "o relatório no primeiro dia"."""
    vazio = _dados(
        grupos=[],
        infraestrutura=[],
        contagem="",
        veredito={
            "codigo": nomes.NAO_COMPROVADO,
            "rotulo": "não comprovado",
            "titulo": "Prontidão não comprovada",
            "classe": "sem-evidencia",
            "pesam": [],
            "sem_execucao": True,
            "operacionais": 0,
            "fora_do_veredito": [],
        },
    )
    vazio["identificacao"] = {
        **vazio["identificacao"],
        "versao_verificada": False,
        "versao": "",
        "continua": None,
        "completa": None,
    }

    texto = _texto(_compor(vazio))

    assert "Prontidão não comprovada" in texto
    assert pagina.SEM_EXECUCAO in texto
    assert texto.count(pdf.SEM_EXECUCAO) >= 2
    assert "não verificada" in texto and "nenhuma registrada" in texto


def test_fora_de_producao_e_com_degrau_em_falha_o_relatorio_o_diz():
    dados = _dados(fora_de_producao=True)
    dados["veredito"]["fora_do_veredito"] = ["Recebimento confirmado: a mensagem não chegou."]

    texto = _texto(_compor(dados))

    assert pagina.FORA_DE_PRODUCAO in texto
    assert "Recebimento confirmado: a mensagem não chegou." in texto
