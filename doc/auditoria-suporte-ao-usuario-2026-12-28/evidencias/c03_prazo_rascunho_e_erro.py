"""Prazo encerrado, rascunho abandonado, recurso, convocação, troca de e-mail e erro 500."""

import re
import sys
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
from c02_inscricao import pessoa  # noqa: E402
from sup import Pessoa, correio, mostra, recados, sql, tabela, texto, ultimo_codigo  # noqa: E402

from django.test import override_settings  # noqa: E402

correio("normal")
EDITAIS = {linha["number"]: str(linha["id"]) for linha in sql("select id, number from processos_edital")}
TRILHA = (
    "select to_char(occurred_at at time zone 'America/Sao_Paulo','HH24:MI:SS') as quando, operation,"
    " aggregate_type, institution_scope as escopo, reason from auditoria_registroauditoria"
    " where aggregate_id = %s order by occurred_at"
)


def inscricao_de(email, edital):
    achado = sql(
        "select id, protocolo, status from inscricoes_inscricao where email = %s and edital_id = %s",
        [email, EDITAIS[edital]],
    )
    return achado[0] if achado else None


def antes():
    return sql("select count(*) as n from auditoria_registroauditoria")[0]["n"]


print("\n================ A. erro 500: o que a pessoa vê e o que o log guarda")
carla = Pessoa("carla.menezes@exemplo.test")
with override_settings(DEBUG=False):
    carla.c.raise_request_exception = False
    with mock.patch("processo_seletivo.portal.views._selecao", side_effect=RuntimeError("falha de mentira")):
        r = carla.c.get(f"/selecoes/{EDITAIS['SIM02']}/")
    print("    HTTP", r.status_code, "| X-Correlation-ID:", r.headers.get("X-Correlation-ID"))
    print("    tela:", texto(r, 600))
    print("    a página traz o identificador?", (r.headers.get("X-Correlation-ID") or "?") in r.content.decode())

print("\n================ B. prazo encerrado (SIM03)")
n = antes()
mostra("entra", carla.entrar(), 0)
pagina = carla.get(f"/selecoes/{EDITAIS['SIM03']}/")
print("    tela da seleção:", texto(pagina, 420))
rota = re.search(r'action="(/selecoes/[^"]+/inscrever)"', pagina.content.decode())
print("    botão de inscrever na página:", bool(rota))
perfil = sql(
    "select distinct profile_id from inscricoes_inscricao where edital_id = %s", [EDITAIS["SIM03"]]
)[0]["profile_id"]
r = carla.post(f"/selecoes/{EDITAIS['SIM03']}/vagas/{perfil}/inscrever")
mostra("força o POST de inscrever fora do prazo", r, 500)
print("    eventos novos na trilha:", antes() - n)

print("\n================ C. rascunho abandonado (SIM02)")
diego = pessoa("Diego Farias Lopes", "diego.farias@exemplo.test", 222333444)
mostra("entra", diego.entrar(), 0)
pagina = diego.get(f"/selecoes/{EDITAIS['SIM02']}/")
rota = re.search(r'action="(/selecoes/[^"]+/inscrever)"', pagina.content.decode()).group(1)
r = diego.post(rota)
rascunho = re.search(r"inscricoes/([0-9a-f-]{36})", r.redirect_chain[-1][0]).group(1)
modalidade = re.findall(r'value="([0-9a-f-]{36})"[^>]*', r.content.decode())[0]
diego.post(f"/selecoes/inscricoes/{rascunho}/", {"modalidade": modalidade, "telefone": "(27) 99777-4321", "acao": "guardar"})
print("    Minhas inscrições:", texto(diego.get("/selecoes/inscricoes/"), 420))
tabela("rascunho do Diego", sql("select protocolo, status, revision, to_char(created_at at time zone 'America/Sao_Paulo','HH24:MI:SS') as criada, submitted_at from inscricoes_inscricao where id = %s", [rascunho]))
tabela("trilha do rascunho", sql(TRILHA, [rascunho]))

print("\n================ D. recurso: prazo aberto (SIM08) e sem recurso (SIM09)")
alice8 = Pessoa("cefor-c08r1p08@treinamento.exemplo.test")
mostra("entra", alice8.entrar(), 0)
i8 = inscricao_de(alice8.email, "SIM08")
acomp = alice8.get(f"/selecoes/inscricoes/{i8['id']}/acompanhamento")
print("    acompanhamento:", texto(acomp, 700))
print("    link de recorrer:", "/recorrer" in acomp.content.decode())
form = alice8.get(f"/selecoes/inscricoes/{i8['id']}/recorrer")
objetos = re.findall(r'name="objeto"[^>]*value="([^"]+)"', form.content.decode()) or re.findall(r'value="([^"]+)"[^>]*name="objeto"', form.content.decode())
print("    objetos recorríveis:", objetos)
if objetos:
    n = antes()
    r = alice8.post(f"/selecoes/inscricoes/{i8['id']}/recorrer", {"objeto": objetos[0], "fundamentacao": ""})
    mostra("recorre sem fundamentação", r, 0)
    print("    erro na tela:", re.findall(r'class="[^"]*erro[^"]*"[^>]*>(.*?)<', r.content.decode(), re.S)[:2])
    print("    eventos novos na trilha:", antes() - n)
    r = alice8.post(f"/selecoes/inscricoes/{i8['id']}/recorrer", {"objeto": objetos[0], "fundamentacao": "Peço a revisão da pontuação do critério 2: o certificado anexado comprova 360 horas (dado fictício)."})
    mostra("recorre com fundamentação", r, 350)
    print("    eventos novos na trilha:", antes() - n)

alice9 = Pessoa("cefor-c09r1p06@treinamento.exemplo.test")
mostra("entra (SIM09)", alice9.entrar(), 0)
i9 = inscricao_de(alice9.email, "SIM09")
acomp = alice9.get(f"/selecoes/inscricoes/{i9['id']}/acompanhamento")
print("    acompanhamento:", texto(acomp, 800))
print("    link de recorrer:", "/recorrer" in acomp.content.decode())
r = alice9.get(f"/selecoes/inscricoes/{i9['id']}/recorrer")
print("    GET /recorrer leva a:", r.redirect_chain[-1][0] if r.redirect_chain else r.status_code)
n = antes()
r = alice9.post(f"/selecoes/inscricoes/{i9['id']}/recorrer", {"objeto": "resultado:00000000-0000-0000-0000-000000000000", "fundamentacao": "quero recorrer"})
print("    POST /recorrer sem objeto válido: HTTP", r.status_code, "|", texto(r, 300))
print("    eventos novos na trilha:", antes() - n)

print("\n================ E. convocação: quem foi chamado (SIM26) e quem não foi (SIM10)")
bernardo = Pessoa("cefor-c26r1p02@treinamento.exemplo.test")
mostra("entra", bernardo.entrar(), 0)
print("    Minhas inscrições:", texto(bernardo.get("/selecoes/inscricoes/"), 500))
i26 = inscricao_de(bernardo.email, "SIM26")
n = antes()
r = bernardo.get(f"/selecoes/inscricoes/{i26['id']}/convocacao")
print("    convocação:", texto(r, 900))
print("    eventos novos na trilha ao abrir a convocação:", antes() - n)
tabela("leitura da convocação na trilha", sql("select to_char(occurred_at at time zone 'America/Sao_Paulo','HH24:MI:SS') as quando, operation, actor_subject from auditoria_registroauditoria where operation = 'CONVOCACAO_LER' order by occurred_at desc limit 2"))

fernando = Pessoa("cefor-c10r1p06@treinamento.exemplo.test")
mostra("entra (SIM10, 6º)", fernando.entrar(), 0)
i10 = inscricao_de(fernando.email, "SIM10")
r = fernando.get(f"/selecoes/inscricoes/{i10['id']}/acompanhamento")
print("    acompanhamento:", texto(r, 900))
r = fernando.get(f"/selecoes/inscricoes/{i10['id']}/convocacao")
print("    GET /convocacao: HTTP", r.status_code, "|", r.redirect_chain[-1][0] if r.redirect_chain else "", "|", texto(r, 300))
r = fernando.get(f"/selecoes/inscricoes/{i10['id']}/requerimento")
print("    GET /requerimento: HTTP", r.status_code, "|", texto(r, 300))

print("\n================ F. troca de e-mail pela própria pessoa")
identidade = sql("select identidade_id from identidade_candidateemail where email_canonico = %s", [carla.email])[0]["identidade_id"]
n = antes()
r = carla.post("/selecoes/conta/emails", {"email": "carla.duarte@exemplo.test"})
mostra("pede para acrescentar outro e-mail", r, 260)
codigo = ultimo_codigo("carla.duarte@exemplo.test")
r = carla.c.post("/selecoes/acesso/codigo", {"codigo": codigo, "email": "carla.duarte@exemplo.test"}, follow=True)
mostra("prova o endereço novo", r, 400)
novo = sql("select id from identidade_candidateemail where email_canonico = 'carla.duarte@exemplo.test'")
if novo:
    r = carla.post(f"/selecoes/conta/emails/{novo[0]['id']}/principal")
    mostra("torna o novo o principal", r, 300)
tabela("e-mails da conta", sql("select email_canonico, principal, to_char(verified_at at time zone 'America/Sao_Paulo','HH24:MI:SS') as provado from identidade_candidateemail where identidade_id = %s order by created_at", [identidade]))
tabela("trilha da identidade", sql(TRILHA, [identidade]))
print("    eventos novos na trilha:", antes() - n)
tabela("e-mail que a ficha da inscrição mostra", sql("select protocolo, email from inscricoes_inscricao where identity_subject = (select subject from identidade_candidateidentity where id = %s)", [identidade]))
tabela("mensagens à conta antiga", [{"para": m.get("para"), "assunto": m.get("assunto")} for m in __import__("sup").caixa("carla.menezes@exemplo.test")][-3:])

print("\n================ G. entrou com outro e-mail: nasce outra pessoa")
outra = Pessoa("carla.m.duarte@exemplo.test")
r = outra.entrar()
mostra("primeiro acesso com endereço nunca usado", r, 400)
print("    identidades com este endereço:", sql("select count(*) as n from identidade_candidateemail where email_canonico = %s", [outra.email]))
