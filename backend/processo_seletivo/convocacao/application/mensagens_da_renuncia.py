"""O recibo da renúncia e o aviso de que ela não tem efeito: o que cada um leva (208, D-016).

**Um lugar só, porque são dois remetentes de telas diferentes.** O recibo sai do portal, pela
pessoa; o aviso sai da gestão, pela comissão. Os dados são os mesmos, e vêm da renúncia e da versão
que ela cita — não da requisição de quem clicou.

O envio mora em `inscricoes/application/mensagem.py`, com as outras situações da FR-084 da `010`.
"""

from urllib.parse import urljoin

from django.urls import reverse
from django.utils import timezone

from processo_seletivo.identidade.models import CandidateEmail
from processo_seletivo.inscricoes.application.mensagem import (
    enviar_aviso_de_renuncia_sem_efeito,
    enviar_recibo_da_renuncia,
)
from processo_seletivo.publicacoes.application import atendimento as atendimento_do_edital
from processo_seletivo.publicacoes.infrastructure import humano
from processo_seletivo.unidades.application import identificacao


def curso_da(renuncia):
    """O nome do Perfil no conteúdo que valia quando a pessoa renunciou."""
    perfil_id = str(renuncia.inscricao.profile_id)
    perfis = renuncia.versao_vigente.content.get("profiles") or []
    perfil = next((p for p in perfis if str(p.get("id")) == perfil_id), {})
    return perfil.get("name") or "este curso"


def _credenciais(renuncia):
    """Toda credencial provada da conta; sem nenhuma, o e-mail que a inscrição guarda."""
    enderecos = CandidateEmail.objects.filter(
        identidade__subject=renuncia.identity_subject
    ).values_list("email_como_informado", flat=True)
    return list(enderecos) or [renuncia.inscricao.email]


def _dados(renuncia, *, quando, rota, endereco_do_portal):
    conteudo = renuncia.versao_vigente.content
    edital = renuncia.inscricao.edital
    numero = f"{conteudo.get('number', '')}/{conteudo.get('year', '')}"
    unidade = atendimento_do_edital.do_edital(edital)
    return {
        "assinatura": identificacao.do_ato(
            renuncia.versao_vigente.source_publication.unidade_sigla, edital.institution_scope
        ).rotulo,
        "edital": numero,
        "selecao": (
            f"{conteudo.get('processoTitle', '')} ({conteudo.get('processoCode', '')})\n"
            f"Edital {numero}"
        ),
        "curso": curso_da(renuncia),
        "protocolo": renuncia.protocolo,
        "quando": humano.instante(timezone.localtime(quando)),
        "endereco": urljoin(endereco_do_portal or "", reverse(rota, args=[renuncia.inscricao_id])),
        "atendimento": unidade.canal(),
    }


def _contato(renuncia):
    return atendimento_do_edital.contato_vigente(renuncia.inscricao.edital_id).email


def enviar_recibo(renuncia, *, endereco_do_portal):
    """Quantas caixas da conta receberam o recibo (FR-11242)."""
    return enviar_recibo_da_renuncia(
        destinatarios=_credenciais(renuncia),
        dados=_dados(
            renuncia,
            quando=renuncia.confirmada_em,
            rota="portal:renuncia",
            endereco_do_portal=endereco_do_portal,
        ),
        renuncia_id=renuncia.pk,
        inscricao_id=renuncia.inscricao_id,
        pessoa=renuncia.identity_subject,
        contato=_contato(renuncia),
    )


def avisar_sem_efeito(decisao, *, endereco_do_portal):
    """Quantas caixas da conta receberam o aviso (FR-11243)."""
    return enviar_aviso_de_renuncia_sem_efeito(
        destinatarios=_credenciais(decisao.renuncia),
        dados=_dados(
            decisao.renuncia,
            quando=decisao.decidida_em,
            rota="portal:convocacao",
            endereco_do_portal=endereco_do_portal,
        ),
        renuncia_id=decisao.renuncia_id,
        inscricao_id=decisao.renuncia.inscricao_id,
        pessoa=decisao.renuncia.identity_subject,
        contato=_contato(decisao.renuncia),
    )


__all__ = ["avisar_sem_efeito", "curso_da", "enviar_recibo"]
