"""O cenário da ocupação e os atalhos que os arquivos de teste da `016` usam.

**Funções ficam aqui, e a fixture fica no `conftest.py` de cada pasta.** Importar uma fixture de
outro módulo de teste a redefine no importador, que é o que o `F811` acusa; importar uma função
comum não tem esse problema. É a mesma regra que `tests/fixtures/corte.py` registra.

O cenário é o do corte da `014`, mais o **quadro de vagas** que esta feature exige: sem linha
publicada não há quantidade a apurar, e a emissão recusa dizendo isso (`FR-242`).
"""

from tests.fixtures.corte import emitir as emitir_corte_do_cenario
from tests.fixtures.corte import montar_cenario_do_corte, rascunho
from tests.fixtures.snapshot import com_cadastro

LINHA_GERAL = "00000000-0000-4000-8000-000000000471"
LINHA_PPI = "00000000-0000-4000-8000-000000000472"
MODALIDADE_PPI = "00000000-0000-4000-8000-000000000473"


def rascunho_com_quadro(
    *,
    geral=3,
    ppi=None,
    reversao=None,
    cut=None,
    forma=None,
    reserva=None,
    documentos=None,
    atendimento=None,
):
    """O rascunho do corte com quadro de vagas publicado.

    `geral` é a linha da ampla concorrência — a de `modalityId` nulo, que é onde a quantidade da
    ampla mora. `ppi` acrescenta a cota, e `reversao` declara a espécie do gatilho.

    `reserva` declara o cadastro de reserva (`LIMITED` ou `UNLIMITED`). Com `geral=0` é o Perfil do
    Edital de remanescentes do TMD, o que a `097` existe para convocar: zero vaga publicada, e as
    vagas chegam depois, por acréscimo.

    **O padrão é 3 vagas na linha geral de propósito**: o cenário da `014` tem quatro inscritos e
    alvo 2, e um quadro com 3 deixa o caso interessante — a faixa alcança 2, a ocupação conta
    quantos deles habilitaram, e sobra vaga a ocupar.
    """
    base, pontuada = rascunho(cut=cut)
    perfil = base["profiles"][0]
    linhas = [{"id": LINHA_GERAL, "modalityId": None, "immediateVacancies": geral}]
    if ppi is not None:
        perfil.setdefault("competitionModalities", []).append(
            # A forma que o rascunho aceita é a de `tests/fixtures/divulgacao.py`: `vacancies`, e
            # não `normativeRule`. Inventar o campo devolve `invalid_payload` na submissão.
            {
                "id": MODALIDADE_PPI,
                "code": "PPI",
                "name": "Pretos, pardos e indígenas",
                "vacancies": 0,
            }
        )
        linhas.append({"id": LINHA_PPI, "modalityId": MODALIDADE_PPI, "immediateVacancies": ppi})
    perfil["vacancyTable"] = linhas
    # **O total do Perfil acompanha o quadro, senão o Edital não publica.** A conferência da `025`
    # exige igualdade quando o quadro é completo — linha geral presente e nenhuma Modalidade
    # declarada sem linha —, e a fixture da `014` declara `immediateVacancies: 1`. Descobri isso
    # pela recusa `blocking_findings` na submissão, que é exatamente onde ela deve aparecer.
    perfil["immediateVacancies"] = geral + (ppi or 0)
    if reversao is not None:
        perfil["vacancyReversion"] = {"kind": reversao}
    if reserva is not None:
        # O número do limitado vem do corte desde a `162`: `com_cadastro` mantém o corte do cenário
        # — a faixa é o que os testes da ocupação medem — e dá ao ilimitado a continuação.
        com_cadastro(perfil, reserva)
    # A forma de comunicar a convocação (019, degrau 15). `None` fica com a do rascunho de base,
    # que a declara desde a `051` (FR-943: quem corta declara como convoca). **`""` é "não
    # declarou"** — o acervo anterior à `019`, que só se publica no instante do acervo.
    if forma is not None:
        perfil["callForm"] = forma or None
    # Os Documentos Exigidos que o Edital publica (115): os da convocação só existem se o rascunho
    # os declarar antes de o snapshot congelar, como a declaração do Requerimento.
    if documentos is not None:
        base["documentRequirements"] = documentos
    # Como a pessoa convocada atende, em que Evento e onde se publica (217).
    if atendimento is not None:
        atendimento.no_rascunho(base)
    return base, pontuada


def montar_cenario_da_ocupacao(
    gestor,
    api_client,
    manager_headers,
    process_payload,
    *,
    prefixo="ocupacao-016",
    cut=None,
    # Repassado a `montar_cenario_do_corte`, e não consumido aqui. A `029` o usa para publicar um
    # Edital que **declara o Requerimento de Matrícula**: a declaração é campo de elaboração, e
    # precisa entrar antes de o snapshot congelar. Sem o repasse, `publicar` cairia em `**quadro` e
    # chegaria a `rascunho_com_quadro` como argumento que ele não conhece.
    publicar=None,
    # Repassado pela mesma razão: a autodeclaração entra no envio, e não depois dele (A-03).
    modalidades=None,
    # E os documentos que cada inscrição já enviou (115): entram antes do envio, como no produto.
    documentos_da_inscricao=None,
    # As notas, para quem precisa de empate (208): sem elas, as três do cenário do corte.
    pontuacoes=("90.0000", "80.0000", "70.0000"),
    **quadro,
):
    """Edital publicado com quadro, ordem emitida e corte emitido.

    Devolve `(edital, etapa_pontuada, inscricoes)` — a mesma forma que a `014` usa, para que quem
    leia os dois arquivos reconheça o cenário.
    """

    def monta(cut=None, _declarado=cut):
        """O `cut` que o chamador declarou vence o que `montar_cenario_do_corte` injeta.

        Quem exercita a faixa seguinte precisa de um Edital que **admita continuação**, e a regra do
        cenário base é a do 14/2026, que não a admite. O parâmetro `_declarado` captura o valor no
        momento da definição — mais legível aqui que fechar sobre a variável externa.
        """
        return rascunho_com_quadro(cut=_declarado if _declarado is not None else cut, **quadro)

    edital, pontuada, inscricoes = montar_cenario_do_corte(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo=prefixo,
        draft_factory=monta,
        publicar=publicar,
        modalidades=modalidades,
        documentos_da_inscricao=documentos_da_inscricao,
        pontuacoes=pontuacoes,
    )
    emitir_corte_do_cenario(edital, gestor, chave=f"{prefixo}-corte")
    return edital, pontuada, inscricoes
