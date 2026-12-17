"""O compose usa o correio de homologação e não sobrescreve o servidor real (195, FR-9732, FR-9740).

**Por que existe.** O `environment:` do `app` vence o `backend/.env`. Enquanto ele declarava
`EMAIL_HOST: correio` e afins, apontar a homologação para o SMTP institucional pelo `.env` não tinha
efeito nenhum, e sem aviso (A-1 do estudo de 17/12). Uma linha `EMAIL_*` que volte ao compose traz o
defeito de volta — e, com a conta preenchida no `.env`, derruba até o envio ao coletor (T-002).

**Lê o texto, e não o YAML**: o projeto não depende de biblioteca de YAML, e o bloco é simples. Como
o teste do README, este lê um arquivo da raiz do repositório, que o CI tem e o container não monta.
"""

import re
from pathlib import Path

from django.conf import settings

RAIZ = Path(__file__).resolve().parents[2]
COMPOSE = RAIZ / "compose.yaml"
ENV_EXEMPLO = RAIZ / "backend" / ".env.example"


def _ambiente_do_app():
    texto = COMPOSE.read_text(encoding="utf-8")
    servico = texto.split("\n  app:\n", 1)[1]
    bloco = servico.split("\n    environment:\n", 1)[1].split("\n    depends_on:", 1)[0]
    return {
        chave: valor.strip().strip("\"'")
        for chave, valor in re.findall(r"^      ([A-Z][A-Z0-9_]*):\s*(.*)$", bloco, re.M)
    }


def test_o_compose_usa_o_correio_de_homologacao_com_o_coletor_do_compose():
    ambiente = _ambiente_do_app()

    assert ambiente["DJANGO_EMAIL_BACKEND"] == settings.CORREIO_DE_HOMOLOGACAO
    assert ambiente["CORREIO_COLETOR_HOST"] == "correio"
    assert ambiente["CORREIO_COLETOR_PORTA"] == "1025"


def test_o_compose_nao_sobrescreve_o_servidor_real_do_env():
    ambiente = _ambiente_do_app()

    assert sorted(chave for chave in ambiente if chave.startswith("EMAIL_")) == []
    # A lista é da homologação, no `.env` dela; o compose não a decide.
    assert "CORREIO_REAL_PERMITIDOS" not in ambiente


def test_a_leitura_enxerga_o_bloco_do_app():
    """O recorte ainda acha o bloco: sem isto, um compose reescrito passaria vazio."""
    ambiente = _ambiente_do_app()

    assert {"DB_HOST", "EM_CONTAINER"} <= set(ambiente)


def test_o_env_de_exemplo_traz_a_lista_vazia():
    texto = ENV_EXEMPLO.read_text(encoding="utf-8")

    assert re.search(r"^CORREIO_REAL_PERMITIDOS=$", texto, re.M)
