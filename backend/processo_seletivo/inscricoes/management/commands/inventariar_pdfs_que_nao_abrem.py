"""Quantos arquivos dos rascunhos não abrem, recebidos antes de o GPS recusá-los (285).

**Só lê.** O que não abre é dito à pessoa na inscrição e na revisão, e o envio o recusa: isto serve
para a equipe saber antes quantas inscrições vão parar ali. Não imprime nome, CPF nem nome de
arquivo, só o identificador da inscrição: a saída vai para o registro do servidor.
"""

from collections import Counter

from django.core.management.base import BaseCommand

from processo_seletivo.inscricoes.models import DocumentoSubmetido, Inscricao
from processo_seletivo.shared import pdf_que_abre
from processo_seletivo.shared.arquivos import NAO_ABRE, situacao_do_guardado

EM_PALAVRAS = {
    pdf_que_abre.INCOMPLETO: "incompleto",
    pdf_que_abre.PEDE_SENHA: "pede senha",
    pdf_que_abre.DUVIDA: "talvez com defeito",
    "": "não pôde ser lido",
}


class Command(BaseCommand):
    help = "Conta os arquivos dos rascunhos que não abrem, sem mudar nada."

    def handle(self, *args, **options):
        contagem = Counter()
        documentos = DocumentoSubmetido.objects.filter(inscricao__status=Inscricao.Status.RASCUNHO)
        for documento in documentos.order_by("inscricao_id", "id").iterator():
            situacao = situacao_do_guardado(documento.arquivo, documento.content_hash)
            contagem[situacao] += 1
            if situacao in NAO_ABRE:
                self.stdout.write(f"{documento.inscricao_id}: {EM_PALAVRAS[situacao]}")
        total = sum(contagem.values())
        partes = [f"{contagem[qual]} {texto}" for qual, texto in EM_PALAVRAS.items()]
        self.stdout.write(f"{total} arquivos em rascunhos: {', '.join(partes)}.")
