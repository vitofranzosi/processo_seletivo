"""As rotinas agendadas e a base de CEP (222, FR-12432, FR-12436 a FR-12438).

Cada rotina tem a tolerância **dela** (`domain/tolerancias.py`). A situação sai da idade da última
execução bem-sucedida; desligada por configuração é "não se aplica", e a que nunca registrou
execução é "não verificado" — o temporizador pode nunca ter sido instalado.
"""

from django.conf import settings

from processo_seletivo.diagnostico.domain import nomes, tolerancias
from processo_seletivo.diagnostico.sondas.base import Leitura
from processo_seletivo.diagnostico.sondas.texto import duracao

NUNCA = (
    "Nenhuma execução registrada: o temporizador pode não estar instalado, ou ainda não rodou "
    "desde a implantação."
)


def _limites(tolerancia):
    falha = f"; falha a partir de {duracao(tolerancia.falha)}" if tolerancia.falha else ""
    return f"Atenção a partir de {duracao(tolerancia.atencao)}{falha}."


def _da_rotina(contexto, rotina) -> Leitura:
    from processo_seletivo.diagnostico.models import ExecucaoDeRotina

    registro = ExecucaoDeRotina.objects.filter(rotina=rotina).first()
    if registro is None:
        return Leitura(nomes.NAO_VERIFICADO, NUNCA)
    tolerancia = tolerancias.DAS_ROTINAS[rotina]
    referencia = registro.ultimo_sucesso_em or registro.registrada_desde
    idade = contexto.agora - referencia
    situacao = tolerancias.da_rotina(
        idade_do_ultimo_sucesso=idade, ultimo_desfecho=registro.desfecho, tolerancia=tolerancia
    )
    if registro.ultimo_sucesso_em is None:
        frase = f"Nenhuma execução bem-sucedida desde o primeiro registro, há {duracao(idade)}."
    else:
        frase = f"Última execução bem-sucedida há {duracao(idade)}."
    if registro.desfecho == nomes.FALHOU:
        ha = duracao(contexto.agora - registro.concluida_em)
        frase += f" A execução mais recente, há {ha}, falhou."
    return Leitura(situacao, f"{frase} {_limites(tolerancia)}")


def despacho_dos_avisos(contexto) -> Leitura:
    if not getattr(settings, "AVISOS_AOS_CANDIDATOS", False):
        return Leitura(nomes.NAO_SE_APLICA, "Os avisos aos candidatos estão desligados.")
    return _da_rotina(contexto, nomes.ROTINA_DESPACHO)


def eventos_de_conversao(contexto) -> Leitura:
    if not getattr(settings, "INTEGRACAO_IFES_ADS", False):
        return Leitura(nomes.NAO_SE_APLICA, "A integração está desligada neste ambiente.")
    return _da_rotina(contexto, nomes.ROTINA_EVENTOS)


def limpeza(contexto) -> Leitura:
    return _da_rotina(contexto, nomes.ROTINA_LIMPEZA)


def _base_vigente():
    from processo_seletivo.requerimentos.models import CargaDeCep

    return CargaDeCep.objects.filter(vigente=True, concluida_em__isnull=False).first()


SEM_BASE = "Nenhuma base de CEP carregada: o endereço é digitado à mão, que é um modo previsto."


def atualizacao_da_base_de_cep(contexto) -> Leitura:
    if _base_vigente() is None:
        return Leitura(nomes.NAO_SE_APLICA, SEM_BASE)
    return _da_rotina(contexto, nomes.ROTINA_CEP)


def base_de_cep(contexto) -> Leitura:
    vigente = _base_vigente()
    if vigente is None:
        return Leitura(nomes.NAO_SE_APLICA, SEM_BASE)
    idade = contexto.agora - vigente.concluida_em
    situacao = nomes.ATENCAO if idade > tolerancias.BASE_DE_CEP_ATENCAO else nomes.OPERACIONAL
    return Leitura(
        situacao,
        f"Base carregada há {duracao(idade)}, com {vigente.linhas} endereços. Atenção a partir de "
        f"{duracao(tolerancias.BASE_DE_CEP_ATENCAO)}.",
    )


def verificacao_continua(contexto) -> Leitura:
    """O registro dela é a própria execução contínua mais recente (data-model, §2)."""
    from processo_seletivo.diagnostico.models import ExecucaoDoDiagnostico

    ultima = (
        ExecucaoDoDiagnostico.objects.filter(conjunto=nomes.CONTINUA)
        .order_by("-iniciada_em")
        .first()
    )
    if ultima is None:
        return Leitura(nomes.NAO_VERIFICADO, NUNCA)
    tolerancia = tolerancias.DAS_ROTINAS[tolerancias.ROTINA_VERIFICACAO_CONTINUA]
    idade = contexto.agora - ultima.iniciada_em
    return Leitura(
        tolerancias.por_idade(idade, tolerancia),
        f"Última verificação contínua há {duracao(idade)}. {_limites(tolerancia)}",
    )
