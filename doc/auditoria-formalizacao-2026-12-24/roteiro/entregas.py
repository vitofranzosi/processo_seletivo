import sys, json; sys.path.insert(0, "/private/tmp/claude-501/s/203744916769/scratchpad/aud")
from comum import *
from processo_seletivo.processos.models import Edital, ProcessoSeletivo
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.requerimentos.application import preencher
from processo_seletivo.requerimentos.domain import nomes as rq
from processo_seletivo.convocacao.application.documentos import apresentar
D = json.load(open(sys.path[0] + "/ids.json"))
ed = Edital.objects.get(pk=D["edital"])
m = Montagem(codigo="C77", rodada=1, unidade=UNIDADE, autoridade_id="", titulo="x"); m.edital, m.processo, m.pessoas = ed, ed.processo, D["pessoas"]
P = {v[2].split()[0]: (k, v[0]) for k, l in D["inscricoes"].items() for v in l}

def requerimento(quem, **x):
    i = Inscricao.objects.get(pk=P[quem][1]); r = preencher.abrir_rascunho(inscricao=i, correlation_id="aud")
    dados = dict(data_de_nascimento="1995-05-20", municipio_natal="Cariacica", uf_natal="ES", nacionalidade=rq.BRASIL, sexo=rq.FEMININO, cor_raca=rq.PARDA, estado_civil=rq.SOLTEIRO, nome_da_mae="Mãe Fictícia", rg="1234567", rg_orgao_emissor="SSP-ES", rg_expedido_em="2015-06-01", telefone_celular="(27) 99999-0000", necessidade_especifica="NENHUMA", renda_familiar_faixa=rq.DE_MEIO_A_UM, cep="29040860", logradouro="Rua Fictícia", numero="30", bairro="Centro", municipio="Vitória", uf="ES", **x)
    preencher.gravar(inscricao=i, expected_revision=r.revision, correlation_id="aud", dados=dados)
    v = effective_version(edital_id=ed.id); pes = next(p for p in m.pessoas if p["subject"] == i.identity_subject)
    preencher.enviar(identidade=m.identidade(pes), inscricao=i, versao_exibida_id=str(v.id), declaracao_exibida=preencher.declaracao_publicada(v.content), aceite=True, correlation_id="aud")

def entregar(quem, nomes_dos_arquivos, versao=1):
    k, pk = P[quem]; m.curso = k; i = Inscricao.objects.get(pk=pk)
    cv = Convocacao.objects.filter(edital=ed, inscricao=i).latest("criado_em"); pes = next(p for p in m.pessoas if p["subject"] == i.identity_subject)
    its = m.itens(cv)
    for chave, nome in nomes_dos_arquivos.items():
        it = its[m.id(DOCS[chave])]
        apresentar(identidade=m.identidade(pes), inscricao_id=i.id, item_id=it.id, arquivo=c.arquivo_ficticio(f"{it.chave} de {pes['nome']} (versao {versao})", nome), nome_original=nome, correlation_id="aud")
