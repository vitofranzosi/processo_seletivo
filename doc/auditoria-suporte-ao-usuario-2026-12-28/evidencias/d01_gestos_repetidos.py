"""Os gestos da auditoria de 28/12, repetidos no sistema com a 235 e a 236. Pessoas novas e fictícias."""
import json, re, sys
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).parent))
from c02_inscricao import pdf, pessoa
from sup import Pessoa, correio, recados, sql, ultimo_codigo, texto
from django.test import override_settings
from django.core.files.uploadedfile import SimpleUploadedFile

REGRAS = Path(__file__).parent / "regras.json"
E = {l["number"]: str(l["id"]) for l in sql("select id, number from processos_edital")}
correio("normal"); REGRAS.write_text("{}")


def diz(rotulo, r=None):
    print(f"- {rotulo}" + (f": HTTP {r.status_code} {recados(r)[:2]}" if r is not None else ""))


def abrir(quem, edital="SIM02"):
    pagina = quem.get(f"/selecoes/{E[edital]}/").content.decode()
    r = quem.post(re.search(r'action="(/selecoes/[^"]+/inscrever)"', pagina).group(1))
    ident = re.search(r"inscricoes/([0-9a-f-]{36})", r.redirect_chain[-1][0]).group(1)
    corpo = r.content.decode()
    modalidade = (re.findall(r'name="modalidade"[^>]*value="([0-9a-f-]{36})"', corpo) or re.findall(r'value="([0-9a-f-]{36})"[^>]*name="modalidade"', corpo) or re.findall(r'<option value="([0-9a-f-]{36})"', corpo))[0]
    requisito = re.findall(rf"inscricoes/{ident}/documentos/([0-9a-f-]{{36}})", corpo)
    base = f"/selecoes/inscricoes/{ident}"
    quem.post(f"{base}/", {"modalidade": modalidade, "telefone": "(27) 99888-1234", "acao": "guardar"})
    return ident, base, requisito[0] if requisito else None


def anexar(quem, base, req, arquivo):
    return quem.post(f"{base}/documentos/{req}", {"arquivo": arquivo} if arquivo else {})


DECL = {"veracidade": "on", "ciencia": "on"}

print("A. acesso")
joana = Pessoa("rita.prates@gmial.com"); diz("código para @gmial.com", joana.pedir_codigo())
hugo = Pessoa("igor.sales@exemplo.test"); hugo.pedir_codigo()
for _ in range(5): r = hugo.informar("000000")
diz("cinco erros", r)
for _ in range(3): r = hugo.pedir_codigo()
diz("pediu de novo sem esperar", r)

print("B. inscrição da Marina")
helena = pessoa("Helena Prado Azevedo", "helena.prado@exemplo.test", 355222333); helena.entrar()
ident, base, req = abrir(helena)
diz("envia sem documento", helena.post(f"{base}/revisao", DECL))
diz("foto renomeada", anexar(helena, base, req, SimpleUploadedFile("identidade.pdf", b"\xff\xd8\xff\xe0" + b"0" * 5000, "image/jpeg")))
diz("PDF de 11 MB", anexar(helena, base, req, pdf("grande.pdf", 11 * 1024 * 1024)))
diz("primeiro arquivo", anexar(helena, base, req, pdf("rg-frente.pdf", 3000)))
diz("substituição", anexar(helena, base, req, pdf("rg-verso.pdf", 5000, b"b")))
diz("sem declarações", helena.post(f"{base}/revisao", {}))
helena.c.raise_request_exception = False
with override_settings(DEBUG=False), mock.patch("processo_seletivo.inscricoes.application.submissao.reserve", side_effect=RuntimeError("falha provocada")):
    r = helena.post(f"{base}/revisao", DECL)
codigo_erro = re.search(r"[2-9A-Z]{4}-[2-9A-Z]{4}", texto(r, 3000)).group(0)
diz(f"o sistema falha no envio; código {codigo_erro}", r)
iris = pessoa("Íris Campelo Rios", "iris.campelo@exemplo.test", 322333444); iris.entrar()
i2, b2, r2 = abrir(iris); anexar(iris, b2, r2, pdf("rg.pdf"))
iris.c.raise_request_exception = False
with override_settings(DEBUG=False), mock.patch("processo_seletivo.inscricoes.application.submissao.reserve", side_effect=RuntimeError("falha provocada")):
    iris.post(f"{b2}/revisao", DECL)
correio("fora")
diz("envia, com o correio fora", helena.post(f"{base}/revisao", DECL))
correio("normal")
diz("fora do prazo no SIM03", helena.post(f"/selecoes/{E['SIM03']}/vagas/{sql('select distinct profile_id from inscricoes_inscricao where edital_id=%s',[E['SIM03']])[0]['profile_id']}/inscrever"))
helena.post("/selecoes/conta/emails", {"email": "helena.azevedo@exemplo.test"})
helena.post("/selecoes/acesso/codigo", {"codigo": ultimo_codigo("helena.azevedo@exemplo.test"), "email": "helena.azevedo@exemplo.test"})
novo = sql("select id from identidade_candidateemail where email_canonico='helena.azevedo@exemplo.test'")
diz("troca o e-mail principal", helena.post(f"/selecoes/conta/emails/{novo[0]['id']}/principal"))

print("C. rascunho parado, remoção e cancelamento")
davi = pessoa("Davi Farias Leme", "davi.leme@exemplo.test", 333444555); davi.entrar()
i3, b3, r3 = abrir(davi); anexar(davi, b3, r3, pdf("rg.pdf")); diz("remove o documento", davi.post(f"{b3}/documentos/{r3}/remover"))
print("  ", re.findall(r"documentos/[^\"]+remov[^\"]*", davi.get(b3 + "/").content.decode())[:2])
lia = pessoa("Lia Torres Brandão", "lia.brandao@exemplo.test", 344555666); lia.entrar()
i4, b4, r4 = abrir(lia); anexar(lia, b4, r4, pdf("rg.pdf")); diz("Lia envia", lia.post(f"{b4}/revisao", DECL))
pag = lia.get(f"{b4}/cancelar"); print("   cancelar:", pag.status_code, re.findall(r'action="([^"]+)"', pag.content.decode())[:4], re.findall(r'name="([^"]+)"', pag.content.decode())[:8])
print("D. outra conta da mesma pessoa"); outra = Pessoa("helena.p.azevedo@exemplo.test"); diz("entra", outra.entrar())
print("E. recurso")
alice = Pessoa("cefor-c08r1p06@treinamento.exemplo.test"); alice.entrar()
i8 = sql("select id from inscricoes_inscricao where email=%s and edital_id=%s", [alice.email, E["SIM08"]])[0]["id"]
form = alice.get(f"/selecoes/inscricoes/{i8}/recorrer").content.decode()
obj = re.findall(r'<option value="([a-z_]+:[0-9a-f-]{36})"', form)
diz("recorre sem fundamentação", alice.post(f"/selecoes/inscricoes/{i8}/recorrer", {"objeto": obj[0], "fundamentacao": ""}))
print("F. convocada com e-mail recusado")
ber = Pessoa("cefor-c26r1p02@treinamento.exemplo.test"); ber.entrar()
i26 = sql("select id from inscricoes_inscricao where email=%s and edital_id=%s", [ber.email, E["SIM26"]])[0]["id"]
ber.get(f"/selecoes/inscricoes/{i26}/convocacao")
sql("select 1")
from django.utils import timezone
from datetime import timedelta
import django.utils.timezone as tz
from processo_seletivo.identidade.models import DesafioDeAcesso
REGRAS.write_text(json.dumps({"550": [ber.email]}))
DesafioDeAcesso.objects.filter(email_canonico=ber.email).update(criado_em=timezone.now() - timedelta(minutes=5))
diz("pede o código e o servidor recusa", Pessoa(ber.email).pedir_codigo())
print("CODIGO", codigo_erro)
Path(__file__).parent.joinpath("codigo_erro").write_text(codigo_erro)
