"""Só do protótipo: a leitura que a proposta pediria a `equipe.preparo`, das três etapas."""
from django import template
from processo_seletivo.interface import equipe
register = template.Library()
VEZ = (("EM_ELABORACAO", "elaborador", "elaborar", "já pode ser elaborado", "já podem ser elaborados"),
       ("EM_REVISAO", "homologador", "homologar", "aguarda homologação", "aguardam homologação"),
       ("HOMOLOGADO", "publicador", "publicar", "aguarda publicação", "aguardam publicação"))

@register.simple_tag
def orientacoes(processo, editais, meus, conduz, institucional=True):
    # Na demonstração não há vínculo, e "falta definir" seria falso: ali continua a frase de hoje.
    if not conduz or not institucional or processo.status in ("ENCERRADO", "CANCELADO"):
        return []
    linhas = {l["chave"]: l for l in equipe.papeis(processo)}
    adm = equipe.acesso.quem_administra_os_acessos(processo.institution_scope)
    saida = []
    for status, papel, verbo, um, varios in VEZ:
        dela = [e for e in editais if e.status == status]
        if not dela:
            continue
        nomes = [p["nome"] for p in linhas[papel]["pessoas"]]
        mostrados = nomes[:3] + ([f"mais {len(nomes)-3}"] if len(nomes) > 3 else [])
        saida.append({
            "editais": dela, "um": dela[0] if len(dela) == 1 else None, "quantos": len(dela),
            "verbo": verbo, "faz": {"elaborar":"elabora","homologar":"homologa","publicar":"publica"}[verbo], "papel": linhas[papel]["papel"], "falta": not nomes,
            "frase": um if len(dela) == 1 else varios,
            "quem": equipe._em_frase(mostrados) if nomes else "", "varios": len(nomes) > 1,
            "administram": equipe._em_frase(adm) if adm else "",
        })
    faltam = [l["papel"] for l in linhas.values() if l["falta"] and not l["falta_agora"]]
    tres = [linhas[p] for p in equipe.PARA_PUBLICAR]
    if saida and all(l["ids"] for l in tres) and len(set().union(*(l["ids"] for l in tres))) == 1:
        saida[0]["sozinha"] = tres[0]["pessoas"][0]["nome"]
    if saida:
        saida.sort(key=lambda o: not o["falta"])
        saida[0]["depois"] = equipe._em_frase(faltam) if faltam else ""
        saida[0]["depois_varios"] = len(faltam) > 1
    return saida

@register.simple_tag
def algum_publicado(editais):
    return any(e.status in ("PUBLICADO", "ENCERRADO") for e in editais)

@register.simple_tag
def sessao_institucional(request):
    from processo_seletivo.interface import identidade
    return identidade.resolucao_institucional(request).pessoa is not None
