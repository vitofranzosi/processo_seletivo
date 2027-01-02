"""O inventário dos atos da gestão, e a forma como cada um responde (198, FR-10008 a FR-10010).

**Por que um inventário, e não caso a caso.** A auditoria de 17/12 achou a publicação do resultado
da Etapa levando ao portal e a Distribuição sem volta ao Edital. Os casos de cada tela prendiam o
que cada uma fazia, e nada dizia que **toda** rota de ato responde com as quatro coisas: o que foi
gravado, o que vem, quem age e a volta. Uma rota escrita amanhã, sem bloco, não quebraria nenhum.

**A âncora é o resolvedor de URLs**, e não uma lista de módulos: o guardião da `033` usa lista
literal e registra o defeito — cada módulo novo precisa entrar à mão. Aqui, toda rota do namespace
`interface` cuja view aceita `POST` precisa de uma linha; a que entrar sem ela reprova, e quem a
escreve decide a forma de retorno pela regra (D-003 da `198`).

**Estático de propósito.** Provar com banco a resposta das 129 rotas pediria um cenário por rota. A
regra fica no inventário, a forma é conferida no código da view e no modelo da resposta, e as provas
com banco ficam numa rota por forma (`test_em_seguida.py` e os cenários).
"""

import importlib
import inspect
from pathlib import Path

import pytest
from django.template.loader import get_template
from django.urls import get_resolver

#: As formas de retorno (contracts/inventario-dos-atos.md da `198`).
CENTRO, MARCO, BLOCO, SERIE, FORA = "centro", "marco", "bloco", "serie", "fora"
#: A cadeia da Retificação: o "Em seguida" é o bastão dela ("Aguardando ‹papel›", `103`), e não o
#: andamento do Edital, que não a conhece (R-006 da `198`); a forma pede o bastão e a volta.
BASTAO = "bastao"

#: O que a forma exige no modelo da resposta.
PARCIAL_DO_MARCO = "interface/_proximo_nesta_lista.html"
PARCIAL_DO_EDITAL = "interface/_em_seguida.html"

FORA_PROCESSO = "ato sobre o Processo; a página do Processo é o retorno"
FORA_ELABORACAO = "Edital em elaboração: não há Centro nem andamento; o compositor é o retorno"
FORA_ARQUIVO = "a resposta é um arquivo"
FORA_ADMINISTRACAO = "administração da unidade, sem Edital"
FORA_SESSAO = "entrada, saída e escolha de unidade da sessão"
FORA_ASSISTENTE = "conversa com o assistente, que não é ato do certame"
FORA_RASCUNHO = "grava rascunho, e não ato publicado"
FORA_ACOMPANHAMENTO = "quem acompanha as inscrições (233): não é ato do certame, e volta à lista"
FORA_CONVIDADO = "a porta de quem foi convidado (233), que não tem conta nem Centro"
FORA_LEITURA = "só lê o que a pessoa selecionou (293): nada se grava, e a tela continua a mesma"
FORA_APOIO = "consulta de quem responde ao candidato (236): não é ato do certame, e volta à pessoa"

#: A tela da convocação e a página da pessoa (216): cada ato volta para onde foi praticado.
DA_CONVOCACAO = ("interface/convocacao.html", "interface/convocacao_pessoa.html")

#: rota → (forma, modelos da resposta) ou (FORA, motivo).
INVENTARIO = {
    # Voltam à página do Edital, onde o Centro responde ao resto (FR-10007).
    "ato": (CENTRO, ()),
    "comunicado-rascunho": (CENTRO, ()),
    "comunicado-sem-efeito": (CENTRO, ()),
    "suspender-inscricoes": (CENTRO, ()),
    "retomar-inscricoes": (CENTRO, ()),
    # As telas do marco, com o bloco da `127`/`139` (FR-10006, FR-10027).
    "emitir-ordenacao": (MARCO, ("interface/ordenacao.html", "interface/sorteio.html")),
    "emitir-corte": (MARCO, ("interface/corte.html",)),
    "continuar-corte": (MARCO, ("interface/corte.html",)),
    "gesto-do-marco": (MARCO, ("interface/marco.html",)),
    "publicar-resultado": (MARCO, ("interface/publicacoes_do_marco.html",)),
    "publicar-relacao-do-sorteio": (MARCO, ("interface/sorteio.html",)),
    "observar-ocorrencia-do-sorteio": (MARCO, ("interface/sorteio.html",)),
    "realizar-sorteio": (MARCO, ("interface/sorteio.html",)),
    "anular-sorteio": (MARCO, ("interface/sorteio.html",)),
    "emitir-apuracao": (MARCO, ("interface/ocupacao.html",)),
    "causar-faixa": (MARCO, ("interface/ocupacao.html",)),
    "acrescentar-vagas": (MARCO, ("interface/ocupacao.html",)),
    "desfazer-acrescimo": (MARCO, ("interface/ocupacao.html",)),
    "sequencia-de-convocacao": (MARCO, ("interface/ocupacao.html",)),
    "historia-externa": (MARCO, ("interface/ocupacao.html",)),
    "acrescimo-no-perfil": (MARCO, ("interface/ocupacao.html",)),
    "desfazer-lote": (MARCO, ("interface/ocupacao.html",)),
    "chamada-externa": (MARCO, ("interface/ocupacao.html",)),
    "destinar-vaga": (MARCO, ("interface/ocupacao.html",)),
    "desfazer-destinacao": (MARCO, ("interface/ocupacao.html",)),
    "declarar-nao-preenchida": (MARCO, ("interface/ocupacao.html",)),
    "desfazer-nao-preenchida": (MARCO, ("interface/ocupacao.html",)),
    "convocar": (MARCO, DA_CONVOCACAO),
    "convocar-titulares": (MARCO, ("interface/convocacao.html",)),
    "nao-atendimento-dos-vencidos": (MARCO, ("interface/convocacao.html",)),
    "confirmar-vagas-em-lote": (MARCO, ("interface/convocacao.html",)),
    "emitir-pendentes": (MARCO, ("interface/convocacao.html",)),
    "avisar-pendencias": (MARCO, ("interface/convocacao.html",)),
    "desfechar": (MARCO, DA_CONVOCACAO),
    # O registro da renúncia feita no portal, e a decisão que a torna sem efeito (208).
    "registrar-renuncia": (
        MARCO,
        ("interface/convocacao.html", "interface/convocacao_pessoa.html"),
    ),
    "tornar-renuncia-sem-efeito": (
        MARCO,
        ("interface/convocacao.html", "interface/convocacao_pessoa.html"),
    ),
    # A releitura do não atendimento (212): a mesma volta dos outros atos da pessoa convocada.
    "tornar-nao-atendimento-sem-efeito": (
        MARCO,
        ("interface/convocacao.html", "interface/convocacao_pessoa.html"),
    ),
    "confirmar-nao-atendimento": (
        MARCO,
        ("interface/convocacao.html", "interface/convocacao_pessoa.html"),
    ),
    "comunicar-convocacao": (
        MARCO,
        ("interface/convocacao.html", "interface/convocacao_pessoa.html"),
    ),
    # O aviso que não saiu, reenviado na página da pessoa (214).
    "reenviar-aviso-da-convocacao": (
        MARCO,
        ("interface/convocacao.html", "interface/convocacao_pessoa.html"),
    ),
    "registrar-recebimento": (
        MARCO,
        ("interface/convocacao.html", "interface/convocacao_pessoa.html"),
    ),
    "atestar": (MARCO, DA_CONVOCACAO),
    # O texto para depois da vaga confirmada (241): escrito em tela própria, volta à convocação.
    "depois-da-vaga": (MARCO, ("interface/convocacao.html",)),
    # O ato deixa trabalho na mesma tela: a frase, o "Em seguida" e a volta (FR-10002, FR-10013).
    "distribuicao": (BLOCO, ("interface/distribuicao.html",)),
    "distribuicao-remover": (BLOCO, ("interface/distribuicao.html",)),
    "distribuicao-selecao": (FORA, FORA_LEITURA),
    "consolidar-resultados": (BLOCO, ("interface/distribuicao.html",)),
    "encaminhar-ao-vivo": (BLOCO, ("interface/distribuicao.html",)),
    "impedimentos": (BLOCO, ("interface/impedimentos.html",)),
    "registrar-ocorrencia": (BLOCO, ("interface/ocorrencia.html",)),
    "reabrir-avaliacao": (BLOCO, ("interface/conclusoes.html",)),
    "publicar-resultado-da-etapa": (BLOCO, ("interface/resultados_da_etapa.html",)),
    "recurso-julgar": (BLOCO, ("interface/recurso.html",)),
    "recurso-admitir": (BLOCO, ("interface/recurso.html",)),
    "recurso-instruir": (BLOCO, ("interface/instrucao_do_recurso.html",)),
    "retificar": (BASTAO, ("interface/retificacao_detalhe.html",)),
    "retificacao-editar": (BASTAO, ("interface/retificacao_detalhe.html",)),
    "retificacao-ato": (BASTAO, ("interface/retificacao_detalhe.html",)),
    "publicacao-de-convocados": (BLOCO, ("interface/publicacao_de_convocados.html",)),
    "publicacoes-das-inscricoes": (BLOCO, ("interface/publicacoes_das_inscricoes.html",)),
    "validade-do-processo-seletivo": (BLOCO, ("interface/validade_do_processo_seletivo.html",)),
    "agenda-configurar": (BLOCO, ("interface/agenda_montar.html",)),
    "agenda-publicar": (BLOCO, ("interface/agenda_publicada.html",)),
    "agenda-avisar-avaliadores": (BLOCO, ("interface/agenda_publicada.html",)),
    "agenda-reenviar": (BLOCO, ("interface/agenda_publicada.html",)),
    "agenda-remarcar": (BLOCO, ("interface/agenda_publicada.html",)),
    "agenda-cancelar": (BLOCO, ("interface/agenda_publicada.html",)),
    "aviso-do-resultado": (BLOCO, ("interface/aviso.html",)),
    "aviso-do-passo": (BLOCO, ("interface/aviso.html",)),
    "aviso-da-chamada": (BLOCO, ("interface/aviso.html",)),
    "aviso-reenviar": (BLOCO, ("interface/aviso.html",)),
    "aviso-interromper": (BLOCO, ("interface/aviso.html",)),
    "formalizacao-definicao": (BLOCO, ("interface/formalizacao_definicao.html",)),
    "formalizacao-designar": (BLOCO, ("interface/formalizacao_definicao.html",)),
    "formalizacao-designacao-revogar": (BLOCO, ("interface/formalizacao_definicao.html",)),
    "coincidencias-detalhe": (BLOCO, ("interface/coincidencias/detalhe.html",)),
    # O ato se repete por item na mesma tela: o "próximo" dela e a volta (FR-10028).
    "agenda-preencher": (SERIE, ("interface/agenda_montar.html",)),
    "agenda-agendar": (SERIE, ("interface/agenda_montar.html",)),
    "agenda-liberar": (SERIE, ("interface/agenda_montar.html",)),
    "conferir-documento": (
        SERIE,
        ("interface/convocacao_documentos.html", "interface/_confirmacao_da_conferencia.html"),
    ),
    "pedir-aviso-de-pendencia": (
        SERIE,
        ("interface/convocacao_documentos.html", "interface/_confirmacao_da_conferencia.html"),
    ),
    # Fora: não é ato sobre um Edital publicado, ou não grava ato.
    "processo-ato": (FORA, FORA_PROCESSO),
    "comissao": (FORA, FORA_PROCESSO),
    "processo-criar": (FORA, FORA_ELABORACAO),
    "edital-criar": (FORA, FORA_ELABORACAO),
    "compor-etapa": (FORA, FORA_ELABORACAO),
    "anexos": (FORA, FORA_ELABORACAO),
    "reaproveitar": (FORA, FORA_ELABORACAO),
    "importar": (FORA, FORA_ELABORACAO),
    "importar-confirmar": (FORA, FORA_ELABORACAO),
    # O Edital exportado (255): a importação é da elaboração, e a exportação entrega um arquivo.
    "importar-exportado": (FORA, FORA_ELABORACAO),
    "exportar-edital": (FORA, FORA_ARQUIVO),
    "importacao-conferir-item": (FORA, FORA_ELABORACAO),
    "reprogramar-cronograma": (FORA, FORA_ELABORACAO),
    "modelo-de-edital-aplicar": (FORA, FORA_ELABORACAO),
    # O modelo do GPS (201): a mesma aplicação, com outra fonte; o retorno é o compositor.
    "modelo-de-referencia-aplicar": (FORA, FORA_ELABORACAO),
    "comunicado-novo": (FORA, FORA_RASCUNHO),
    "comunicado-descartar": (FORA, FORA_RASCUNHO),
    "relatorio-do-edital-pdf": (FORA, FORA_ARQUIVO),
    "relatorio-consolidado-pdf": (FORA, FORA_ARQUIVO),
    "kit-de-divulgacao-exportar": (FORA, FORA_ARQUIVO),
    "exportar-matriculas": (FORA, FORA_ARQUIVO),
    "formalizacao-edital": (
        FORA,
        "a busca do setor, por POST para o nome não ir ao endereço (218); não é ato, e nada grava",
    ),
    "formalizacao-verificar": (FORA, FORA_ARQUIVO),
    "formalizacao-baixar": (FORA, FORA_ARQUIVO),
    "formalizacao-exportar-pessoa": (FORA, FORA_ARQUIVO),
    "inscricoes-previa-pdf": (FORA, FORA_ARQUIVO),
    "mesa-video-abrir": (FORA, "abre o vídeo da Mesa, e registra a leitura; não é ato do certame"),
    "mesa-avaliacao-gravar": (
        FORA,
        "trabalho do avaliador na Mesa: o retorno é a próxima inscrição ou a Mesa (012)",
    ),
    "mesa-avaliacao-concluir": (
        FORA,
        "trabalho do avaliador na Mesa: o retorno é a próxima inscrição ou a Mesa (012)",
    ),
    "conferir-identidade": (
        FORA,
        "consulta registrada (o CPF com motivo, 180); não muda o andamento do Edital",
    ),
    "agenda-capacidade": (FORA, "devolve um pedaço de tela, e não é ato"),
    "central-de-captacao-quem-acompanha": (FORA, FORA_ACOMPANHAMENTO),
    "central-de-captacao-convite-reenviar": (FORA, FORA_ACOMPANHAMENTO),
    "central-de-captacao-convite-retirar": (FORA, FORA_ACOMPANHAMENTO),
    "central-de-captacao-convite": (FORA, FORA_CONVIDADO),
    "central-de-captacao-convite-codigo": (FORA, FORA_CONVIDADO),
    "central-de-captacao-sair": (FORA, FORA_CONVIDADO),
    "central-de-captacao-tvs": (FORA, FORA_ADMINISTRACAO),
    "central-de-captacao-tv-gerar-outro": (FORA, FORA_ADMINISTRACAO),
    "central-de-captacao-tv-retirar": (FORA, FORA_ADMINISTRACAO),
    "apoio": (FORA, FORA_APOIO),
    "apoio-reenviar-confirmacao": (FORA, FORA_APOIO),
    "apoio-recuperar": (FORA, FORA_APOIO),
    "acessos-conceder": (FORA, FORA_ADMINISTRACAO),
    "acessos-pessoa-papeis": (FORA, FORA_ADMINISTRACAO),
    "acessos-pessoa-suspender": (FORA, FORA_ADMINISTRACAO),
    "acessos-pessoa-reverter": (FORA, FORA_ADMINISTRACAO),
    "acessos-formalizacao": (FORA, FORA_ADMINISTRACAO),
    "acessos-formalizacao-revogar": (FORA, FORA_ADMINISTRACAO),
    "administracao-de-acessos-conceder": (FORA, FORA_ADMINISTRACAO),
    "administracao-de-acessos-pessoas": (FORA, FORA_ADMINISTRACAO),
    "administracao-de-acessos-reativar": (FORA, FORA_ADMINISTRACAO),
    "administracao-de-acessos-revogar": (FORA, FORA_ADMINISTRACAO),
    "administracao-de-acessos-suspender": (FORA, FORA_ADMINISTRACAO),
    "administracao-do-assistente-edital": (FORA, FORA_ADMINISTRACAO),
    "administracao-do-assistente-piloto": (FORA, FORA_ADMINISTRACAO),
    # O diagnóstico do ambiente (224): do nível institucional, sem Edital. Os gestos voltam à
    # própria página.
    "diagnostico-do-ambiente-verificar": (FORA, FORA_ADMINISTRACAO),
    "diagnostico-do-ambiente-mensagem": (FORA, FORA_ADMINISTRACAO),
    "diagnostico-do-ambiente-recebimento": (FORA, FORA_ADMINISTRACAO),
    "autoridades": (FORA, FORA_ADMINISTRACAO),
    "modelo-de-aviso": (FORA, FORA_ADMINISTRACAO),
    "modelo-de-aviso-novo": (FORA, FORA_ADMINISTRACAO),
    "modelo-de-aviso-situacao": (FORA, FORA_ADMINISTRACAO),
    "modelo-de-edital-atualizar": (FORA, FORA_ADMINISTRACAO),
    "modelo-de-edital-descontinuar": (FORA, FORA_ADMINISTRACAO),
    "modelo-de-edital-disponibilizar": (FORA, FORA_ADMINISTRACAO),
    "modelo-de-edital-editar": (FORA, FORA_ADMINISTRACAO),
    "modelo-de-edital-reativar": (FORA, FORA_ADMINISTRACAO),
    "unidade-cadastrar": (FORA, FORA_ADMINISTRACAO),
    "unidade-desativar": (FORA, FORA_ADMINISTRACAO),
    "unidade-editar": (FORA, FORA_ADMINISTRACAO),
    "unidade-reativar": (FORA, FORA_ADMINISTRACAO),
    "identificar": (FORA, FORA_SESSAO),
    "sair": (FORA, FORA_SESSAO),
    "unidade-ativa": (FORA, FORA_SESSAO),
    "entrar-institucional": (FORA, FORA_SESSAO),
    "assistente": (FORA, FORA_ASSISTENTE),
    "assistente-nova": (FORA, FORA_ASSISTENTE),
    "assistente-prototipo-nova": (FORA, FORA_ASSISTENTE),
    "assistente-prototipo-perguntar": (FORA, FORA_ASSISTENTE),
    "assistente-prototipo-sugestao": (FORA, FORA_ASSISTENTE),
}


#: A rota que grava num módulo e responde pela tela de outro: o "Em seguida" é montado onde a
#: resposta é desenhada.
RESPONDE_EM = {
    "encaminhar-ao-vivo": importlib.import_module("processo_seletivo.interface.views"),
}


def _descer(padrao, namespace):
    if hasattr(padrao, "url_patterns"):
        for filho in padrao.url_patterns:
            yield from _descer(filho, padrao.namespace or namespace)
    else:
        yield namespace, padrao.name, padrao.callback


def aceita_post(view) -> bool:
    """A view aceita `POST`? Lido do decorador e, sem ele, do corpo — que é o que o servidor faz."""
    fonte = inspect.getsource(inspect.unwrap(view))
    cabeca, _, corpo = fonte.partition("def ")
    return (
        '"POST"' in cabeca
        or "require_POST" in cabeca
        or 'request.method == "POST"' in corpo
        or "request.POST" in corpo
    )


def rotas_com_post():
    return {
        nome: inspect.unwrap(view)
        for namespace, nome, view in _descer(get_resolver(), None)
        if namespace == "interface" and nome and aceita_post(view)
    }


def _texto_do_modelo(nome):
    texto = Path(get_template(nome).origin.name).read_text(encoding="utf-8")
    # A convocação e a página da pessoa dizem o resultado do ato pelo mesmo parcial (216).
    comum = "interface/_resultado_do_ato.html"
    return texto + _texto_do_modelo(comum) if comum in texto else texto


def test_toda_rota_que_aceita_post_esta_no_inventario():
    """(a) Rota nova com `POST` e sem linha reprova, dizendo qual (FR-10010, SC-3802)."""
    faltando = sorted(set(rotas_com_post()) - set(INVENTARIO))
    assert not faltando, (
        "rotas que aceitam POST sem forma de retorno no inventário da 198 — decida pela regra "
        f"(Centro, marco, bloco, série ou fora, com o motivo): {faltando}"
    )


def test_o_inventario_nao_guarda_rota_que_nao_existe():
    sobrando = sorted(set(INVENTARIO) - set(rotas_com_post()))
    assert not sobrando, f"linhas do inventário sem rota que aceita POST: {sobrando}"


def test_o_detector_enxerga_uma_view_de_post():
    """O controle: sem ele, um detector que nunca acha nada passaria os dois testes acima."""
    from django.views.decorators.http import require_http_methods

    @require_http_methods(["POST"])
    def ficticia(request):
        return None

    def so_leitura(request):
        return None

    assert aceita_post(ficticia)
    assert not aceita_post(so_leitura)


def test_fora_diz_o_motivo():
    sem_motivo = [
        nome for nome, (forma, motivo) in INVENTARIO.items() if forma == FORA and not motivo
    ]
    assert not sem_motivo


@pytest.mark.parametrize(
    "rota",
    sorted(nome for nome, (forma, _) in INVENTARIO.items() if forma != FORA),
)
def test_nenhum_ato_sobre_o_edital_responde_fora_da_gestao(rota):
    """(c) A publicação do resultado da Etapa levava ao portal (B4; FR-10000, SC-3801)."""
    view = inspect.getsource(rotas_com_post()[rota])
    assert 'redirect("portal:' not in view and "redirect('portal:" not in view, rota


@pytest.mark.parametrize(
    "rota",
    sorted(
        nome for nome, (forma, _) in INVENTARIO.items() if forma in (MARCO, BLOCO, SERIE, BASTAO)
    ),
)
def test_a_resposta_tem_a_forma_do_inventario(rota):
    """(b) O modelo da resposta tem o bloco que a forma exige (FR-10005, FR-10010, FR-10028)."""
    forma, modelos = INVENTARIO[rota]
    for nome in modelos:
        texto = _texto_do_modelo(nome)
        if forma == MARCO:
            # As telas do sorteio (264) e da condução (267) são o próprio próximo passo: a situação
            # e a ação da vez, logo abaixo da mensagem do ato.
            proximo = {
                "interface/sorteio.html": "_sorteio_agora_acoes",
                "interface/marco.html": "_gesto_da_classificacao",
            }.get(nome, PARCIAL_DO_MARCO)
            assert proximo in texto, f"{rota}: {nome} sem o bloco do marco"
        elif forma == BLOCO:
            assert PARCIAL_DO_EDITAL in texto, f"{rota}: {nome} sem o Em seguida"
        elif forma == BASTAO:
            assert 'class="bastao"' in texto, f"{rota}: {nome} sem o bastão da Retificação"
            assert "retorno-ao-centro" in texto, f"{rota}: {nome} sem a volta ao Centro"
        else:
            assert (
                "retorno-ao-centro" in texto
                or PARCIAL_DO_EDITAL in texto
                or PARCIAL_DO_MARCO in texto
            ), f"{rota}: {nome} sem a volta ao Centro"


@pytest.mark.parametrize(
    "rota", sorted(nome for nome, (forma, _) in INVENTARIO.items() if forma == BLOCO)
)
def test_o_modulo_da_view_entrega_o_em_seguida(rota):
    """O parcial sem a variável não desenha nada, e calado: o modelo incluiria o bloco e a tela
    continuaria sem ele. O módulo que responde precisa montá-lo (FR-10002)."""
    modulo = RESPONDE_EM.get(rota) or inspect.getmodule(rotas_com_post()[rota])
    fonte = inspect.getsource(modulo)
    assert "continuidade.em_seguida" in fonte or "continuidade.depois_do_ato" in fonte, rota


@pytest.mark.parametrize(
    "rota", sorted(nome for nome, (forma, _) in INVENTARIO.items() if forma == CENTRO)
)
def test_os_atos_que_voltam_ao_centro_voltam(rota):
    """As cinco que já respondiam assim continuam (FR-10007)."""
    fonte = inspect.getsource(inspect.getmodule(rotas_com_post()[rota]))
    assert '"interface:detalhe"' in fonte, rota
