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
from processo_seletivo.convocacao.application.registro_da_renuncia import convocacao_do_registro
from processo_seletivo.convocacao.application.selectors import contexto_do_recorte, identidades_de
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.editais.domain.recortes import com_o_nome_curto, recortes_do_perfil
from processo_seletivo.formalizacao.application.saida_da_pessoa import ultima_saida
from processo_seletivo.ocupacao.domain.apuracao import chave_da_inscricao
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
    return _quadro(edital, convocacao)


def da_renuncia(renuncia):
    """O mesmo quadro para o registro da renúncia (208, FR-11251), com a vaga que fica livre.

    **Não pergunta à chave** (FR-11283): a pessoa já declarou "todas as listas desta inscrição", e o
    registro cumpre a declaração mesmo que a oferta tenha sido desligada depois.
    """
    return {
        **_quadro(renuncia.inscricao.edital, convocacao_do_registro(renuncia)),
        "ato": "renúncia",
        "livres": _vagas_que_ficam_livres(renuncia),
        "definitivo": (
            "Depois do registro, a renúncia não pode ser desfeita pelo GPS. Se a pessoa disse que "
            "não reconhece a renúncia, não registre: torne-a sem efeito."
        ),
    }


def _vagas_que_ficam_livres(renuncia):
    """Uma frase por lista em que a pessoa ocupa vaga, com a próxima da fila.

    Nomear a próxima **e** dizer que chamá-la é outro ato é o que impede quem registra de supor que
    a vaga já tem dono (FR-11258).
    """
    inscricao = renuncia.inscricao
    recortes = {
        (convocacao.marco_id, convocacao.lista_id)
        for convocacao, _ in alcancadas_no_perfil(
            edital=inscricao.edital,
            perfil_id=inscricao.profile_id,
            inscricao_id=inscricao.pk,
        )
    }
    rotulos = _rotulos(inscricao.edital, inscricao.profile_id)
    frases = []
    for marco_id, lista_id in sorted(recortes, key=lambda par: str(par[1] or "")):
        contexto = contexto_do_recorte(
            edital=inscricao.edital,
            perfil_id=inscricao.profile_id,
            marco_id=marco_id,
            lista_id=lista_id,
        )
        dela = str(inscricao.pk)
        if dela not in {str(chave_da_inscricao(i)) for i in contexto["ocupando"]}:
            continue
        lista = rotulos.get(str(lista_id or ""), "outra lista deste curso")
        fila = [i for i in contexto["fila"] if str(chave_da_inscricao(i)) != dela]
        if not fila:
            frases.append(f"{lista}: fica livre uma vaga, e não há mais quem chamar na fila.")
            continue
        proxima = chave_da_inscricao(fila[0])
        [pessoa] = identidades_de([proxima]).values()
        frases.append(
            f"{lista}: fica livre uma vaga. A próxima pessoa da fila é {pessoa['nome']}; "
            "convocá-la é outro ato."
        )
    return frases


def _rotulos(edital, perfil_id):
    conteudo = effective_version(edital_id=edital.id).content
    return {
        str(lista or ""): rotulo
        for lista, rotulo in com_o_nome_curto(recortes_do_perfil(conteudo, perfil_id=perfil_id))
    }


def _listas_dela(convocacao, rotulos):
    """A ampla, a Modalidade declarada e a de alguma convocação da pessoa.

    Dizer todas as do curso faria quem registra ler que ela sai de uma reserva que nunca pediu.
    """
    inscricao = convocacao.inscricao
    chamadas = Convocacao.objects.filter(
        inscricao=inscricao, perfil_id=convocacao.perfil_id
    ).values_list("lista_id", flat=True)
    dela = {"", str(inscricao.modality_id or ""), *(str(lista or "") for lista in chamadas)}
    return [rotulo for lista, rotulo in rotulos.items() if lista in dela]


def _quadro(edital, convocacao):
    rotulos = _rotulos(edital, convocacao.perfil_id)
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
        "ato": "desistência",
        "listas": _listas_dela(convocacao, rotulos),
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


__all__ = ["da_conferencia", "da_renuncia"]
