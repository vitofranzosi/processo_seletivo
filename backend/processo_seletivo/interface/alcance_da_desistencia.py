"""O que uma desistência expressa alcança, dito antes de registrá-la (208, FR-11209).

**A leitura é a do comando**: as convocações vêm de `desfechar.alcancadas_no_perfil`, a mesma função
que o registro percorre. A tela que calculasse por conta própria poderia nomear duas listas e o ato
encerrar três.

**Na conferência do texto, e não no formulário.** A espécie só é conhecida depois do envio, a CSP
recusa o script que mostraria o quadro ao escolhê-la, e a conferência já é passo obrigatório do
desfecho (125).
"""

from django.utils import timezone

from processo_seletivo.convocacao.application import liberacao
from processo_seletivo.convocacao.application.desfechar import alcancadas_no_perfil
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.editais.domain.recortes import recortes_do_perfil
from processo_seletivo.formalizacao.application.saida_da_pessoa import ultima_saida
from processo_seletivo.ocupacao.domain.nomes import ALCANCE_PERFIL
from processo_seletivo.publicacoes.application.selectors import effective_version


def da_conferencia(edital, convocacao_id, especie):
    """O quadro do alcance, em texto, ou `None` quando o desfecho vale só nesta lista.

    Só texto, porque a sessão é o portador da conferência. `ciencia` é a frase que quem conduz marca
    quando há aceite em **outra** lista, e `saida`, a que se marca quando os dados da pessoa já
    saíram do GPS (FR-11262). Vazias, nada se pede.
    """
    if liberacao.alcance_do_desfecho(especie) != ALCANCE_PERFIL:
        return None
    convocacao = Convocacao.objects.filter(id=convocacao_id, edital=edital).first()
    if convocacao is None:
        return None
    conteudo = effective_version(edital_id=edital.id).content
    rotulos = {
        str(lista or ""): rotulo
        for lista, rotulo in recortes_do_perfil(conteudo, perfil_id=convocacao.perfil_id)
    }
    encerradas, com_aceite = [], []
    for alvo, desfecho in alcancadas_no_perfil(
        edital=edital, perfil_id=convocacao.perfil_id, inscricao_id=convocacao.inscricao_id
    ):
        lista = rotulos.get(str(alvo.lista_id or ""), "outra lista deste curso")
        if desfecho is None:
            encerradas.append(f"{lista}: convocação em aberto")
            continue
        encerradas.append(
            f"{lista}: {desfecho.get_especie_display().lower()} de "
            f"{timezone.localtime(desfecho.registrado_em):%d/%m/%Y}, que deixa de valer"
        )
        if alvo.id != convocacao.id:
            com_aceite.append(lista)
    saida = ultima_saida(edital=edital, inscricao_id=convocacao.inscricao_id)
    return {
        "listas": list(rotulos.values()),
        "encerradas": encerradas,
        "ciencia": (
            f"Sei que a vaga já aceita em {' e em '.join(com_aceite)} também deixa de valer."
            if com_aceite
            else ""
        ),
        "saida": (
            f"Sei que os dados desta pessoa já saíram do GPS em "
            f"{timezone.localtime(saida):%d/%m/%Y} e que o setor precisa ser avisado."
            if saida
            else ""
        ),
    }


__all__ = ["da_conferencia"]
