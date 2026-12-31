"""Pessoas e inscrições para testar o cancelamento à mão, no ambiente local (190).

Só desenvolvimento: recusa rodar com `DEBUG` desligado. Usa os comandos da aplicação — abrir,
gravar, anexar, enviar e cancelar —, e não grava direto no banco: o que aparece nas telas é o que
o produto produziria. Roda de novo sem duplicar: quem já tem inscrição no Edital fica como está.

Uso, com o ambiente do compose de pé:

    docker compose exec app python manage.py shell \
        -c "exec(open('scripts/semear_cancelamento.py').read())"

Por padrão usa o primeiro Edital que recebe inscrições e tem o Perfil sem documento de Perfil nem
fato declarado (no `seed_demo`, o 01/2026 e o "Técnico de Laboratório"). Para escolher outro,
defina `EDITAL_DO_CANCELAMENTO=<uuid>` antes de rodar.
"""

import os

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from processo_seletivo.identidade.application import desafio
from processo_seletivo.identidade.domain.enderecos import canonizar
from processo_seletivo.identidade.models import CandidateEmail, CandidateIdentity
from processo_seletivo.inscricoes.application import cancelamento
from processo_seletivo.inscricoes.application.rascunho import (
    abrir_inscricao,
    anexar_documento,
    gravar_dados,
    requisitos_da_inscricao,
)
from processo_seletivo.inscricoes.application.submissao import enviar_inscricao
from processo_seletivo.inscricoes.domain.periodo import recebe_inscricoes
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.portal.identidade import IdentidadeDoCandidato
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application import selectors
from processo_seletivo.treinamento.construcao import arquivo_ficticio

NASCIMENTO = timezone.datetime(1995, 3, 14).date()

#: Quem é quem no roteiro. `estado`: o que o script deixa pronto.
PESSOAS = (
    {
        "chave": "ana",
        "nome": "Ana Lima Cancelamento",
        "cpf": "52998224725",
        "emails": ["ana.cancelamento@exemplo.test"],
        "estado": "enviada",
        "para": "caminho feliz; depois, nova inscrição no mesmo Perfil",
    },
    {
        "chave": "bruno",
        "nome": "Bruno Costa Cancelamento",
        "cpf": "16899535009",
        "emails": ["bruno.cancelamento@exemplo.test"],
        "estado": "enviada",
        "para": "limite de inscrições: cancelar e se inscrever no outro Perfil",
    },
    {
        "chave": "carla",
        "nome": "Carla Mendes Cancelamento",
        "cpf": "11144477735",
        "emails": ["carla.cancelamento@exemplo.test", "carla.trabalho@exemplo.test"],
        "estado": "enviada",
        "para": "duas credenciais: o código vai à principal, o aviso às duas",
    },
    {
        "chave": "daniel",
        "nome": "Daniel Rocha Cancelamento",
        "cpf": "39053344705",
        "emails": ["daniel.cancelamento@exemplo.test"],
        "estado": "cancelada",
        "para": "já cancelada: lista, comprovantes e gestão, sem fazer o fluxo",
    },
    {
        "chave": "eva",
        "nome": "Eva Souza Cancelamento",
        "cpf": "07068093868",
        "emails": ["eva.cancelamento@exemplo.test"],
        "estado": "enviada",
        "para": "recusas: sem declaração, código errado, código de outra conta",
    },
)


def _cpf_formatado(cpf):
    return f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"


def _edital_e_perfil():
    """O Edital aberto e o Perfil mais simples: sem documento de Perfil nem fato declarado."""
    agora = timezone.now()
    escolhido = os.environ.get("EDITAL_DO_CANCELAMENTO")
    editais = (
        Edital.objects.filter(pk=escolhido) if escolhido else Edital.objects.order_by("number")
    )
    for edital in editais:
        try:
            versao = selectors.selecao_publica(edital_id=edital.id)
        except Exception:
            continue
        conteudo = versao.content
        if not recebe_inscricoes(status=edital.status, conteudo=conteudo, agora=agora):
            continue
        perfis = conteudo.get("profiles") or []
        documentos_de_perfil = {
            str(item.get("profileId"))
            for item in conteudo.get("documentRequirements", [])
            if item.get("profileId")
        }
        for perfil in perfis:
            if perfil.get("declaredFacts") or str(perfil["id"]) in documentos_de_perfil:
                continue
            outros = [p for p in perfis if p["id"] != perfil["id"]]
            return edital, conteudo, perfil, outros
    raise SystemExit("Nenhum Edital recebendo inscrições com um Perfil simples. Rode o seed_demo.")


def _conta(pessoa):
    """A identidade e as credenciais já provadas, como o portal as cria ao entrar (seed_demo)."""
    agora = timezone.now()
    identidade, _ = CandidateIdentity.objects.get_or_create(
        subject=f"cand:cancelamento-{pessoa['chave']}",
        defaults={
            "nome_civil": pessoa["nome"],
            "cpf_normalizado": pessoa["cpf"],
            "data_nascimento": NASCIMENTO,
            "created_at": agora,
        },
    )
    for ordem, email in enumerate(pessoa["emails"]):
        CandidateEmail.objects.get_or_create(
            email_canonico=canonizar(email),
            defaults={
                "identidade": identidade,
                "email_como_informado": email,
                "principal": ordem == 0,
                "verified_at": agora,
                "created_at": agora,
            },
        )
    contrato = IdentidadeDoCandidato(
        identidade.subject,
        pessoa["nome"],
        _cpf_formatado(pessoa["cpf"]),
        pessoa["emails"][0],
        NASCIMENTO,
    )
    return identidade, contrato


def _modalidade(perfil):
    """A ampla: a linha do quadro de vagas sem Modalidade, quando houver."""
    linhas = perfil.get("vacancyTable") or []
    if any(linha.get("modalityId") is None for linha in linhas):
        return None
    return linhas[0].get("modalityId") if linhas else None


def _enviar(edital, conteudo, perfil, contrato, chave):
    inscricao = abrir_inscricao(
        identidade=contrato, edital_id=edital.id, profile_id=perfil["id"], correlation_id=chave
    )
    inscricao = gravar_dados(
        identidade=contrato,
        inscricao=inscricao,
        dados={
            "nome_civil": contrato.nome,
            "cpf": contrato.cpf,
            "email": contrato.email,
            # Exigido no envio desde a `206`; fictício.
            "telefone": "(27) 99999-0000",
            "modality_id": _modalidade(perfil),
        },
        correlation_id=chave,
    )
    for requisito in requisitos_da_inscricao(conteudo, inscricao):
        if requisito.get("required", True):
            anexar_documento(
                identidade=contrato,
                inscricao=inscricao,
                requirement_id=requisito["id"],
                arquivo=arquivo_ficticio(
                    f"{requisito.get('name', 'Documento')} de {contrato.nome}",
                    "documento-ficticio.pdf",
                ),
                correlation_id=chave,
            )
    inscricao.refresh_from_db()
    _requerimento_se_exigido(inscricao, contrato, chave)
    return enviar_inscricao(
        identidade=contrato,
        inscricao=inscricao,
        declaracoes={"veracidade": True, "ciencia": True},
        idempotency_key=f"semear-cancelamento-{chave}",
        correlation_id=chave,
    )


def _requerimento_se_exigido(inscricao, contrato, chave):
    """O Requerimento de Matrícula, quando o Edital o pede na inscrição (029), como o seed_demo."""
    from processo_seletivo.requerimentos.application import preencher
    from processo_seletivo.requerimentos.application.exigencia import (
        inscricao_exige_requerimento_enviado,
    )
    from processo_seletivo.requerimentos.domain import nomes as requerimento

    if not inscricao_exige_requerimento_enviado(inscricao):
        return
    rascunho = preencher.abrir_rascunho(inscricao=inscricao, correlation_id=chave)
    preencher.gravar(
        inscricao=inscricao,
        expected_revision=rascunho.revision,
        correlation_id=chave,
        dados={
            "data_de_nascimento": NASCIMENTO.isoformat(),
            "municipio_natal": "Vitória",
            "uf_natal": "ES",
            "nacionalidade": requerimento.BRASIL,
            "sexo": requerimento.FEMININO,
            "cor_raca": requerimento.PARDA,
            "estado_civil": requerimento.SOLTEIRO,
            "nome_da_mae": "Maria Fictícia",
            "nome_do_pai": "",
            "rg": "1234567",
            "rg_orgao_emissor": "SSP-ES",
            "rg_expedido_em": "2015-06-01",
            "titulo_eleitoral": "0123 4567 8901",
            "zona_eleitoral": "34",
            "secao_eleitoral": "128",
            "telefone_celular": "(27) 98888-7766",
            "necessidade_especifica": "NENHUMA",
            "renda_por_pessoa_faixa": requerimento.DE_UM_E_MEIO_A_DOIS_E_MEIO,
            "cep": "29040860",
            "logradouro": "Rua Barão de Mauá",
            "numero": "s/n",
            "bairro": "Jucutuquara",
            "municipio": "Vitória",
            "uf": "ES",
        },
    )
    versao = selectors.effective_version(edital_id=inscricao.edital_id)
    preencher.enviar(
        identidade=contrato,
        inscricao=inscricao,
        versao_exibida_id=str(versao.id),
        declaracao_exibida=preencher.declaracao_publicada(versao.content),
        aceite=True,
        correlation_id=chave,
    )


def _cancelar(registro, contrato, inscricao):
    """O cancelamento pelo comando, com o código que a titular receberia."""
    principal = cancelamento.principal_da_conta(registro)
    _recibo, codigo = desafio.solicitar(
        email_canonico=principal.email_canonico,
        finalidade=cancelamento.FINALIDADE,
        alvo=inscricao.pk,
    )
    return cancelamento.cancelar(
        identidade=contrato,
        registro=registro,
        inscricao=inscricao,
        codigo=codigo,
        ciente=True,
        motivo="PERFIL_ERRADO",
        idempotency_key=f"semear-cancelamento-{inscricao.pk}",
    ).inscricao


def semear():
    if not settings.DEBUG:
        raise SystemExit("Só no ambiente de desenvolvimento (DEBUG ligado).")
    edital, conteudo, perfil, outros = _edital_e_perfil()
    print(f"\nEdital {edital.number}/{edital.year} — Perfil “{perfil.get('name')}”")
    if outros:
        print(f"Outro Perfil, para o teste do limite: “{outros[0].get('name')}”")
    print(f"Limite por pessoa: {conteudo.get('maxInscricoesPorCandidato') or 'sem limite'}\n")
    for pessoa in PESSOAS:
        registro, contrato = _conta(pessoa)
        existente = Inscricao.objects.filter(
            identity_subject=registro.subject, edital=edital
        ).first()
        if existente is None:
            with transaction.atomic():
                existente = _enviar(edital, conteudo, perfil, contrato, pessoa["chave"])
            if pessoa["estado"] == "cancelada":
                existente = _cancelar(registro, contrato, existente)
        emails = " + ".join(pessoa["emails"])
        print(f"- {emails}")
        print(f"    {existente.get_status_display()} · {existente.protocolo} · {pessoa['para']}")
    print("\nEntre no portal com o e-mail e leia o código em http://localhost:8025.\n")


semear()
