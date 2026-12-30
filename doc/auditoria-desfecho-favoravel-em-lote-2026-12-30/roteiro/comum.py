"""Cenario da auditoria: convocacao real, pelos comandos, com pessoas ficticias."""
from datetime import timedelta
from django.utils import timezone
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures import jornada_do_convocado as j
from tests.fixtures.convocacao import habilitar_na_etapa_governada, apurar
from tests.fixtures.corte import MARCO, regra
from tests.fixtures.edital import PROFILE_ID, identificador
from tests.fixtures.ocupacao import montar_cenario_da_ocupacao
from processo_seletivo.convocacao.application import fluxo
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.inscricoes.models import Inscricao

REQ_DOC = identificador(2481, 0)
IDENT = identificador(2482, 0)
FAC = identificador(2483, 0)
COND = identificador(2484, 0)
NOMES = ["Alice Moraes Teixeira", "Bruno Siqueira Prado", "Camila Nunes Barreto", "Davi Lacerda Pinto",
 "Elisa Fontes Amaral", "Fábio Rezende Couto", "Gisele Prates Lima", "Heitor Valadares Cruz",
 "Iara Medeiros Sales", "Joel Tavares Brandão", "Kátia Olímpio Rocha", "Lauro Pimenta Dias"]

def docs(extra=False):
    base = [d._documento(d.IDENTIDADE, "identidade", "Documento da inscrição", 1),
      d._documento(REQ_DOC, "requerimento-doc", "Requerimento de Matrícula", 2, momento="AT_CALL"),
      d._documento(IDENT, "identificacao", "Documento de Identificação (frente e verso)", 3, momento="AT_CALL")]
    if extra:
        base += [d._documento(FAC, "facultativo", "Certificado de cursos (facultativo)", 4, momento="AT_CALL", obrigatorio=False),
                 d._documento(COND, "reservista", "Quitação militar", 5, momento="AT_CALL", requiredWhen="Se homem entre 18 e 45 anos")]
    return base

def certame(gestor, api, headers, payload, n, *, extra=False, vagas=None, requerimento=True, prefixo="aud"):
    vagas = vagas or n
    edital, _, inscricoes = montar_cenario_da_ocupacao(gestor, api, headers, payload, prefixo=prefixo,
        geral=vagas, cut=regra(targetCount=n), pontuacoes=tuple(f"{99 - i*0.5:.4f}" for i in range(n)),
        forma="INDIVIDUAL_MESSAGE", documentos=docs(extra),
        publicar=j.publicar_com_requerimento if requerimento else None)
    gente = inscricoes[:n]
    # Banco de teste descartavel: so os nomes ficticios, com os gatilhos suspensos nesta transacao.
    from django.db import connection, transaction
    with transaction.atomic(), connection.cursor() as c:
        c.execute("SET LOCAL session_replication_role = replica")
        for i, x in enumerate(gente):
            c.execute("UPDATE inscricoes_inscricao SET nome=%s WHERE id=%s", [NOMES[i % len(NOMES)], str(x.pk)])
    habilitar_na_etapa_governada(edital, gente)
    apurar(edital, gestor, chave=f"{prefixo}-apurar")
    return edital, [Inscricao.objects.get(pk=x.pk) for x in gente]

def convocar(edital, gestor, n, dias=5, chave="aud-titulares"):
    r = dict(edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO)
    previa = fluxo.previa_dos_titulares(**r)
    fluxo.convocar_titulares(actor=gestor, processo_id=edital.processo_id, edital_id=edital.id,
        perfil_id=PROFILE_ID, marco_id=MARCO, alcance_confirmado=previa["assinatura"],
        idempotency_key=chave, vencimento=timezone.now() + timedelta(days=dias))
    return {c.inscricao_id: c for c in Convocacao.objects.filter(edital=edital)}

def enviar(pessoa, conv, *itens, req=True):
    if req: j.enviar_requerimento(pessoa)
    for i in itens: d.apresentar(pessoa, conv, i, corpo=str((pessoa.id, i)).encode())

def conformar(ator, conv, *itens, resultado="CONFORME", **kw):
    for i in itens: d.conferir(ator, conv, i, resultado, chave=f"c-{conv.id}-{i}-{resultado}", **kw)
