"""A porta do não publicado em toda rota da gestão, antes da view (112, FR-3515, FR-3527).

**Um middleware, e não uma chamada em cada view.** São mais de cem rotas com `edital_id`, e a
próxima feature traz outras: a que esquecesse a pergunta entregaria o rascunho, ou diria por um 409
que ele existe. Aqui a rota nova nasce fechada, e abrir é que exige uma linha.

**A ordem**: identidade, escopo, existência, conteúdo — e só então a view, que confere estado e
capacidade. Sem a existência, a resposta é a do Edital inexistente e a de outra unidade.

**Só lê o caminho.** O Edital que chega por `?edital=` ou pelo formulário é conferido por quem o lê,
com `exigir_a_leitura` ou regra mais estrita; `test_todo_edital_lido_da_query_tem_quem_o_confira`
reprova o leitor novo que não disser qual.
"""

from django.http import Http404

from processo_seletivo.interface import identidade
from processo_seletivo.interface.erros import RecusaDoDominioMiddleware
from processo_seletivo.publicacoes.application import leitura_do_nao_publicado as leitura
from processo_seletivo.seguranca.acessos import ESCOPO_INSTITUCIONAL
from processo_seletivo.seguranca.application.authorization import (
    base_de_permissao,
    require_authorization_base,
)
from processo_seletivo.shared.api.problems import DomainError

#: As rotas de Edital que servem a quem só sabe que ele existe: a página dele, reduzida (FR-3509), o
#: endereço antigo que leva a ela, e a trilha, que tem porta própria. **Toda outra exige o
#: conteúdo**: ou o mostra, ou só trata do que já foi publicado.
BASTA_A_EXISTENCIA = frozenset({"detalhe", "centro-do-edital", "auditoria"})

BASE_DA_LEITURA = base_de_permissao("ler o Edital antes da publicação")


def exigir_a_leitura(ator, edital_id, *, basta_a_existencia=False):
    """404 a quem não sabe do Edital; a recusa explicada a quem sabe e não o lê (FR-3517, FR-3518).

    Devolve o alcance, que a página do Edital usa para escolher a composição.
    """
    alcance = leitura.alcance_do_edital(ator, edital_id)
    if alcance is leitura.Alcance.NENHUM:
        raise Http404
    if not basta_a_existencia:
        require_authorization_base(alcance is leitura.Alcance.CONTEUDO, bases=[BASE_DA_LEITURA])
    return alcance


class PortaDoNaoPublicadoMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        # A exceção de `process_view` não passa pelo `process_exception` de ninguém.
        self.recusa = RecusaDoDominioMiddleware(get_response)

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        rota = request.resolver_match
        if "interface" not in rota.namespaces:
            return None
        ids = [view_kwargs.get(c) for c in ("edital_id", "retificacao_id", "processo_id")]
        if not any(ids):
            return None
        ator = identidade.ator_da_sessao(request)
        # Sem identidade, a view manda identificar-se. O escopo institucional não alcança Edital de
        # unidade nenhuma: as rotas dele têm porta própria, e as demais o recusam pela consulta.
        if ator is None or ator.institution_scope == ESCOPO_INSTITUCIONAL:
            return None
        edital_id, retificacao_id, processo_id = ids
        try:
            if edital_id:
                request.alcance_do_edital = exigir_a_leitura(
                    ator, edital_id, basta_a_existencia=rota.url_name in BASTA_A_EXISTENCIA
                )
            if retificacao_id:
                if leitura.alcance_da_retificacao(ator, retificacao_id) is leitura.Alcance.NENHUM:
                    raise Http404
            if not (edital_id or retificacao_id) and not leitura.conhece_o_processo(
                ator, processo_id
            ):
                raise Http404
        except DomainError as recusa:
            return self.recusa.process_exception(request, recusa)
        return None
