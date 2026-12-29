"""Chamados da inscrição: salvar, anexar, upload recusado, envio recusado, substituição, envio,
confirmação por e-mail que falha. No fim, o que o banco guarda — e o que não guarda."""

import re
import sys
import uuid
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sup import Pessoa, correio, mostra, recados, sql, tabela, texto  # noqa: E402

from django.core.files.uploadedfile import SimpleUploadedFile  # noqa: E402

from processo_seletivo.portal.identidade import IdentidadeDoCandidato  # noqa: E402
from tests.fixtures.candidato import registrar  # noqa: E402


def cpf_ficticio(semente):
    base = [int(d) for d in f"{semente:09d}"]
    for peso in (10, 11):
        soma = sum(d * (peso - i) for i, d in enumerate(base))
        base.append((soma * 10 % 11) % 10)
    return "".join(map(str, base))


def pessoa(nome, email, semente):
    identidade = IdentidadeDoCandidato(
        f"cand:{uuid.uuid5(uuid.NAMESPACE_DNS, email).hex}", nome, cpf_ficticio(semente), email,
        date(1994, 5, 17),
    )
    registrar(identidade)
    return Pessoa(email)


def pdf(nome, tamanho=2000, marca=b"a"):
    return SimpleUploadedFile(nome, b"%PDF-1.4\n" + marca * tamanho + b"\n%%EOF", "application/pdf")


EDITAL = sql(
    "select e.id from processos_edital e"
    " where e.number = 'SIM02'"
)
if __name__ == "__main__":
    correio("normal")
    edital = EDITAL[0]["id"]
    carla = pessoa("Carla Menezes Duarte", "carla.menezes@exemplo.test", 111222333)

    mostra("entra com o código", carla.entrar(), 160)
    pagina = carla.get(f"/selecoes/{edital}/")
    inscrever = re.search(r'action="(/selecoes/[^"]+/inscrever)"', pagina.content.decode())
    print("    rota de inscrever:", inscrever.group(1))

    r = carla.post(inscrever.group(1))
    caminho = r.redirect_chain[-1][0]
    inscricao = re.search(r"inscricoes/([0-9a-f-]{36})", caminho).group(1)
    mostra("abre a inscrição (rascunho)", r, 0)
    corpo = r.content.decode()
    modalidades = re.findall(r'name="modalidade"[^>]*value="([0-9a-f-]{36})"', corpo) or re.findall(
        r'value="([0-9a-f-]{36})"[^>]*name="modalidade"', corpo
    )
    if not modalidades:
        modalidades = re.findall(r'<option value="([0-9a-f-]{36})"', corpo)
    requisitos = sorted(set(re.findall(rf"inscricoes/{inscricao}/documentos/([0-9a-f-]{{36}})", corpo)))
    print("    modalidades:", modalidades, "| requisitos:", requisitos)
    base = f"/selecoes/inscricoes/{inscricao}"

    print("\n================ 1. telefone inválido ao avançar")
    mostra("avança com telefone truncado", carla.post(f"{base}/", {"modalidade": modalidades[0], "telefone": "2799"}), 0)

    print("\n================ 2. guarda a modalidade e o telefone")
    mostra("guardar", carla.post(f"{base}/", {"modalidade": modalidades[0], "telefone": "(27) 99888-1234", "acao": "guardar"}), 0)

    print("\n================ 3. tenta enviar sem o documento")
    r = carla.get(f"{base}/revisao")
    mostra("abre a revisão", r, 500)
    r = carla.post(f"{base}/revisao", {"veracidade": "on", "ciencia": "on"})
    mostra("envia sem documento", r, 400)

    requisito = requisitos[0]
    print("\n================ 4. uploads recusados")
    foto = SimpleUploadedFile("identidade.pdf", b"\xff\xd8\xff\xe0" + b"0" * 5000, "image/jpeg")
    mostra("foto renomeada para .pdf", carla.post(f"{base}/documentos/{requisito}", {"arquivo": foto}), 0)
    mostra("PDF de 11 MB", carla.post(f"{base}/documentos/{requisito}", {"arquivo": pdf("identidade-grande.pdf", 11 * 1024 * 1024)}), 0)
    mostra("nenhum arquivo", carla.post(f"{base}/documentos/{requisito}"), 0)

    print("\n================ 5. upload aceito, e depois substituído")
    mostra("primeiro arquivo", carla.post(f"{base}/documentos/{requisito}", {"arquivo": pdf("rg-frente.pdf", 3000, b"a")}), 0)
    tabela("documento gravado", sql("select nome_original, tamanho, left(content_hash, 12) as sha, to_char(uploaded_at at time zone 'America/Sao_Paulo','HH24:MI:SS') as quando from inscricoes_documentosubmetido where inscricao_id = %s", [inscricao]))
    mostra("substitui pelo segundo", carla.post(f"{base}/documentos/{requisito}", {"arquivo": pdf("rg-frente-e-verso.pdf", 5000, b"b")}), 0)
    tabela("documento gravado", sql("select nome_original, tamanho, left(content_hash, 12) as sha, to_char(uploaded_at at time zone 'America/Sao_Paulo','HH24:MI:SS') as quando from inscricoes_documentosubmetido where inscricao_id = %s", [inscricao]))

    print("\n================ 6. envia sem marcar as declarações")
    mostra("sem declarações", carla.post(f"{base}/revisao", {}), 0)

    print("\n================ 7. envia, com o correio fora do ar")
    correio("fora")
    r = carla.post(f"{base}/revisao", {"veracidade": "on", "ciencia": "on"})
    mostra("envio", r, 700)
    correio("normal")

    print("\n================ 8. a titular pede a confirmação de novo")
    r = carla.post(f"{base}/comprovante/confirmacao")
    mostra("reenvio logo em seguida", r, 0)

    print("\n================ O QUE FICOU")
    tabela("inscrição", sql("select protocolo, status, email, to_char(created_at at time zone 'America/Sao_Paulo','HH24:MI:SS') as criada, to_char(submitted_at at time zone 'America/Sao_Paulo','HH24:MI:SS') as enviada, revision from inscricoes_inscricao where id = %s", [inscricao]))
    tabela("trilha do agregado Inscricao", sql(
        "select to_char(occurred_at at time zone 'America/Sao_Paulo','HH24:MI:SS') as quando, operation, previous_revision as de, new_revision as para, reason, detalhe"
        " from auditoria_registroauditoria where aggregate_id = %s order by occurred_at, new_revision", [inscricao]))
    print("\nINSCRICAO", inscricao)
