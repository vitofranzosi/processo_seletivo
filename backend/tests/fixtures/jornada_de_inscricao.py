"""Uma pessoa a caminho de uma vaga, pelas rotas do portal, para os testes da medição (266).

Cada `Pessoa` tem a própria sessão; `outro_aparelho` troca de sessão e conserva o e-mail. O relógio
anda por `andar`, e "voltou dois dias depois" é verdade no banco.
"""

import re
from contextlib import contextmanager
from datetime import timedelta
from unittest import mock

from django.core import mail
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.inscricoes.application.rascunho import anexar_documento, gravar_dados
from processo_seletivo.inscricoes.application.submissao import enviar_inscricao
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.portal.identidade import contrato_de
from tests.fixtures.cancelamento import DECLARACOES, cancelar
from tests.fixtures.candidato import MODALIDADE_AC, PERFIL_DOCENTE, PERFIL_TECNICO, TELEFONE, pdf
from tests.fixtures.selecao import DOCUMENTO_DE_TODOS, DOCUMENTO_DO_PERFIL

DOC, TEC = str(PERFIL_DOCENTE), str(PERFIL_TECNICO)


class Relogio:
    def __init__(self):
        self._real, self._desvio = timezone.now, timedelta()

    def __call__(self):
        return self._real() + self._desvio

    def andar(self, **quanto):
        self._desvio += timedelta(**quanto)


@contextmanager
def relogio_que_anda():
    relogio = Relogio()
    with mock.patch("django.utils.timezone.now", relogio):
        yield relogio


def cpf(n):
    base = [int(d) for d in f"{100200300 + n * 7:09d}"]
    for peso in (10, 11):
        base.append(sum(d * (peso - i) for i, d in enumerate(base)) * 10 % 11 % 10)
    return "".join(map(str, base))


class Pessoa:
    _quantas = 0

    def __init__(self, edital, email=""):
        Pessoa._quantas += 1
        self.edital, self.n = edital, Pessoa._quantas
        self.email = email or f"pessoa{self.n}@exemplo.test"
        self.client = Client()

    def outro_aparelho(self):
        self.client = Client()
        return self

    def clicar(self, perfil=DOC):
        self.resposta = self.client.post(reverse("portal:inscrever", args=[self.edital.id, perfil]))
        if "/acesso" in self.resposta.url:
            self.client.get(self.resposta.url)
        return self

    def pedir_codigo(self, email=""):
        mail.outbox.clear()
        self.client.post(reverse("portal:acesso"), {"email": email or self.email})
        return self

    def confirmar(self):
        codigo = re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)
        self.client.post(reverse("portal:acesso-codigo"), {"codigo": codigo})
        return self

    def entrar(self):
        """Pela porta do cabeçalho, sem vaga nenhuma a caminho."""
        self.client.get(reverse("portal:acesso"))
        return self.pedir_codigo().confirmar()

    def completar_dados(self):
        self.client.post(
            reverse("portal:meus-dados"),
            {"nome": "Pessoa de Teste", "cpf": cpf(self.n), "data_nascimento": "01/01/2000"},
        )
        return self

    def ate_abrir(self, perfil=DOC):
        self.clicar(perfil).pedir_codigo().confirmar().completar_dados()
        return self.clicar(perfil)

    def sair(self):
        self.client.post(reverse("portal:sair"))
        return self

    @property
    def conta(self):
        from processo_seletivo.identidade.models import CandidateEmail

        return CandidateEmail.objects.get(email_canonico=self.email).identidade

    def inscricao(self, perfil=DOC):
        return Inscricao.objects.filter(
            identity_subject=self.conta.subject, profile_id=perfil
        ).latest("created_at")

    def enviar(self, perfil=DOC):
        """O preenchimento e o envio pelos comandos: as telas deles não são o que se mede aqui."""
        inscricao, identidade = self.inscricao(perfil), contrato_de(self.conta)
        dados = {"telefone": TELEFONE}
        if perfil == DOC:
            dados["modality_id"] = MODALIDADE_AC
        inscricao = gravar_dados(identidade=identidade, inscricao=inscricao, dados=dados)
        for requisito in (DOCUMENTO_DE_TODOS, DOCUMENTO_DO_PERFIL)[: 2 if perfil == DOC else 1]:
            anexar_documento(
                identidade=identidade, inscricao=inscricao, requirement_id=requisito, arquivo=pdf()
            )
        inscricao.refresh_from_db()
        enviar_inscricao(
            identidade=identidade,
            inscricao=inscricao,
            declaracoes=DECLARACOES,
            idempotency_key=f"envio-da-jornada-{inscricao.pk}",
        )
        return self

    def cancelar(self, perfil=DOC):
        cancelar(self.inscricao(perfil), identidade=contrato_de(self.conta))
        return self
