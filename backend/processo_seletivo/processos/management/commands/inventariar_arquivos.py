"""Os arquivos sem registro e os registros sem arquivo, na raiz privada (225, FR-12703).

Disco e banco não participam da mesma transação: uma queda no momento errado deixa um arquivo que
ninguém cita, ou um registro cujo arquivo não existe. O `ps-conferir-documentos` acha só o segundo
caso; o primeiro ocupava espaço, com dado pessoal dentro, sem que nada o mostrasse.

**Só lê, e não apaga.** Um arquivo sem registro pode ser o que falta depois de restaurar o banco de
um dia e os documentos de outro: quem decide é uma pessoa.

**Os campos são descobertos pelo armazenamento**, e não por uma lista escrita aqui: um campo novo
que guarde arquivo de candidato entra sozinho. O vídeo da verificação é o único que guarda o caminho
num campo de texto, e por isso é nomeado.
"""

import os
import time
from pathlib import Path

from django.apps import apps
from django.core.management.base import BaseCommand
from django.db.models import FileField

from processo_seletivo.inscricoes.storage import ArmazenamentoPrivado

# O arquivo é gravado antes do registro: o envio em curso ainda não tem quem o cite.
FOLGA_DO_ENVIO_EM_CURSO = 60 * 60


def _no_disco(raiz):
    limite = time.time() - FOLGA_DO_ENVIO_EM_CURSO
    for pasta, subpastas, nomes in os.walk(raiz):
        # A área de teste do diagnóstico (222) e a do próprio volume: nenhuma guarda documento.
        subpastas[:] = [nome for nome in subpastas if nome not in (".diagnostico", "lost+found")]
        for nome in nomes:
            arquivo = Path(pasta) / nome
            try:
                recente = arquivo.stat().st_mtime > limite
            except FileNotFoundError:
                continue  # apagado entre a listagem e a leitura
            if not recente:
                yield arquivo.relative_to(raiz).as_posix()


def _nos_registros():
    """`(origem, caminho)` de cada arquivo que o banco cita."""
    from processo_seletivo.verificacao.models import EnvioDoVideo, VideoDaVerificacao

    for modelo in apps.get_models():
        for campo in modelo._meta.local_fields:
            if isinstance(campo, FileField) and isinstance(campo.storage, ArmazenamentoPrivado):
                caminhos = modelo._base_manager.values_list(campo.name, flat=True).order_by()
                for caminho in caminhos.iterator():
                    if caminho:
                        yield modelo._meta.label, caminho
    # O vídeo eliminado pelo prazo de retenção (166) não tem arquivo, e é o esperado.
    for caminho in VideoDaVerificacao.objects.filter(eliminacao__isnull=True).values_list(
        "arquivo", flat=True
    ):
        yield VideoDaVerificacao._meta.label, caminho
    for caminho in EnvioDoVideo.objects.values_list("arquivo", flat=True):
        yield EnvioDoVideo._meta.label, caminho


class Command(BaseCommand):
    help = "Lista os arquivos sem registro e os registros sem arquivo, sem apagar nada."

    def handle(self, *args, **options):
        raiz = Path(ArmazenamentoPrivado().location)
        # O disco primeiro: o arquivo que nascer durante a leitura do banco não entra na lista.
        no_disco = set(_no_disco(raiz))
        citados, sem_arquivo = set(), 0
        for origem, caminho in _nos_registros():
            citados.add(caminho)
            if not (raiz / caminho).is_file():
                sem_arquivo += 1
                self.stdout.write(f"SEM ARQUIVO {origem}: {caminho}")
        sem_registro = sorted(no_disco - citados)
        for caminho in sem_registro:
            self.stdout.write(f"SEM REGISTRO {caminho}")
        self.stdout.write(
            f"Registros: {len(citados)}, {sem_arquivo} sem arquivo. "
            f"Arquivos sem registro: {len(sem_registro)}. Nada foi apagado."
        )
