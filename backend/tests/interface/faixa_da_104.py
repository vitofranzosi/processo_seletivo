"""A faixa da `104` lida sem a Lista (196, Q-MA-2, R-014).

A faixa saiu da lista de Processos: Minhas atividades passou a ser a lista pessoal única. As regras
da `104` (`trabalho.do_ator`) continuam — a página as lê para os atos do documento e os recursos —,
e os testes que as prendiam pela Lista as leem por aqui, com o mesmo ator e os mesmos Editais que a
Lista passava: todos os da unidade.
"""

from processo_seletivo.interface import identidade, trabalho
from processo_seletivo.processos.models import Edital


def faixa_de(resposta):
    ator = identidade.ator_da_sessao(resposta.wsgi_request)
    editais = Edital.objects.filter(
        processo__institution_scope=ator.institution_scope
    ).select_related("processo")
    return trabalho.Faixa(trabalho.do_ator(ator, list(editais)))
