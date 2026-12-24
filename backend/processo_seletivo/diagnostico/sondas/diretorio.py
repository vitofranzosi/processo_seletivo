"""O diretório institucional, pela verificação que a `186` já tem (222, FR-12430).

Não usa senha de pessoa: confere a segurança da conexão, a conta técnica e o acesso à base, por
endereço configurado. **Não prova a entrada de uma pessoa** — isso é a própria entrada.
"""

from django.conf import settings

from processo_seletivo.diagnostico.domain import nomes
from processo_seletivo.diagnostico.sondas.base import Leitura

PROVEDOR_LDAP = "processo_seletivo.seguranca.provedores.ldap_ifes.ProvedorLDAPIfes"


def diretorio_institucional(contexto) -> Leitura:
    enderecos = tuple(getattr(settings, "LDAP_IFES_URIS", ()))
    if getattr(settings, "GESTAO_PROVEDOR_INSTITUCIONAL", "") != PROVEDOR_LDAP or not enderecos:
        return Leitura(
            nomes.NAO_CONFIGURADO,
            "Este ambiente não tem o diretório institucional declarado como entrada da equipe.",
        )
    from processo_seletivo.seguranca.provedores.ldap_ifes import verificar_endpoint

    reprovados = []
    for indice, endereco in enumerate(enderecos, start=1):
        if contexto.esgotou():
            reprovados.append(f"endereço {indice}: sem tempo para conferir")
            continue
        resultado = verificar_endpoint(indice, endereco)
        if not resultado.aprovado:
            categoria = getattr(resultado.categoria, "value", "indisponivel")
            reprovados.append(f"endereço {indice}: falha em {resultado.etapa} ({categoria})")
    total = len(enderecos)
    limite = " Não prova a entrada de uma pessoa: isso é a própria entrada."
    if not reprovados:
        return Leitura(
            nomes.OPERACIONAL,
            f"Segurança da conexão, conta técnica e acesso à base conferidos nos {total} "
            f"endereços.{limite}",
        )
    frase = f"{total - len(reprovados)} de {total} endereços aprovados; {'; '.join(reprovados)}."
    return Leitura(nomes.FALHA if len(reprovados) == total else nomes.ATENCAO, frase + limite)
