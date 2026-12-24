"""A leitura e a recusa da evidência da infraestrutura (222, FR-12440 a FR-12442, SC-6007).

Cada caso é uma linha da tabela de recusas de `contracts/evidencias-da-infraestrutura.md`, §4. O
diretório dos testes é do próprio usuário, e por isso é **gravável** por padrão: a fixture o deixa
só leitura, que é como a implantação o entrega — e o caso gravável é o que o desfaz.
"""

import os
import stat
from datetime import datetime, timedelta, timezone

import pytest

from processo_seletivo.diagnostico.domain import evidencia
from processo_seletivo.diagnostico.domain import tolerancias as t

AGORA = datetime(2026, 12, 24, 8, 0, tzinfo=timezone(timedelta(hours=-3)))
BOA = (
    "obtida_em=2026-12-24T02:41:07-03:00\n"
    "responsavel=CGTI — infraestrutura\n"
    "resumo=banco e documentos\n"
)

pytestmark = pytest.mark.skipif(
    os.geteuid() == 0,
    reason="como root todo arquivo é gravável, e a recusa por escrita vale sempre",
)


class _Local:
    """O diretório das evidências, como a implantação o entrega: só leitura para quem roda."""

    def __init__(self, pasta):
        self.pasta = pasta

    def __fspath__(self):
        return str(self.pasta)

    def __str__(self):
        return str(self.pasta)

    def __truediv__(self, nome):
        return self.pasta / nome

    def gravar(self, nome, conteudo, *, modo=0o440):
        os.chmod(self.pasta, 0o750)
        arquivo = self.pasta / nome
        arquivo.unlink(missing_ok=True)
        arquivo.write_text(conteudo, encoding="utf-8")
        os.chmod(arquivo, modo)
        os.chmod(self.pasta, 0o550)
        return arquivo


@pytest.fixture
def local(tmp_path):
    pasta = tmp_path / "evidencias"
    pasta.mkdir(mode=0o550)
    yield _Local(pasta)
    # Devolve a escrita, para o pytest conseguir apagar a pasta temporária.
    os.chmod(pasta, 0o750)
    for arquivo in pasta.iterdir():
        if not arquivo.is_symlink():
            os.chmod(arquivo, 0o640)


def _recusa(pasta, nome=t.EVIDENCIA_BACKUP):
    with pytest.raises(evidencia.Recusa) as erro:
        evidencia.ler(str(pasta) if pasta else pasta, nome, agora=AGORA)
    return erro.value.motivo


def test_a_evidencia_boa_e_lida(local):
    local.gravar("backup", BOA)
    lida = evidencia.ler(str(local), t.EVIDENCIA_BACKUP, agora=AGORA)
    assert lida.obtida_em == datetime(2026, 12, 24, 2, 41, 7, tzinfo=timezone(timedelta(hours=-3)))
    assert lida.responsavel == "CGTI — infraestrutura"
    assert lida.resumo == "banco e documentos"
    assert lida.valida_ate is None


def test_comentario_e_linha_em_branco_sao_ignorados(local):
    local.gravar("backup", "# backup\n\n" + BOA)
    assert evidencia.ler(str(local), t.EVIDENCIA_BACKUP, agora=AGORA).responsavel


def test_o_login_de_quem_registrou_o_ensaio_nao_sai_do_arquivo(local):
    """FR-12404: `registrada_por` serve à infraestrutura, e não vai ao resultado."""
    local.gravar("restauracao", BOA + "registrada_por=fulano.admin\n")
    lida = evidencia.ler(str(local), t.EVIDENCIA_RESTAURACAO, agora=AGORA)
    assert "fulano" not in repr(lida)


def test_o_certificado_exige_a_data_de_expiracao(local):
    local.gravar("certificado", BOA)
    assert _recusa(local, t.EVIDENCIA_CERTIFICADO) == evidencia.FORA_DO_FORMATO
    local.gravar("certificado", BOA + "valida_ate=2027-02-18T23:59:59-03:00\n")
    lida = evidencia.ler(str(local), t.EVIDENCIA_CERTIFICADO, agora=AGORA)
    assert lida.valida_ate.year == 2027


@pytest.mark.parametrize("vazio", ["", None])
def test_sem_o_local_declarado(vazio):
    assert _recusa(vazio) == evidencia.NAO_DECLARADO


def test_o_diretorio_inexistente(tmp_path):
    assert _recusa(tmp_path / "nao-existe") == evidencia.INACESSIVEL


def test_o_arquivo_ausente(local):
    assert _recusa(local) == evidencia.AUSENTE


@pytest.mark.parametrize(
    "conteudo",
    [
        "responsavel=CGTI\n",  # sem obtida_em
        "obtida_em=2026-12-24T02:41:07-03:00\n",  # sem responsável
        "obtida_em=2026-12-24T02:41:07\nresponsavel=CGTI\n",  # sem fuso
        "obtida_em=ontem\nresponsavel=CGTI\n",
        "isto não é chave e valor\n",
        "=valor sem chave\n",
    ],
)
def test_a_evidencia_malformada(local, conteudo):
    local.gravar("backup", conteudo)
    assert _recusa(local) == evidencia.FORA_DO_FORMATO


def test_a_evidencia_grande_demais(local):
    local.gravar("backup", BOA + "resumo=" + "x" * 5000 + "\n")
    assert _recusa(local) == evidencia.FORA_DO_FORMATO


def test_a_evidencia_com_data_futura(local):
    futura = (AGORA + timedelta(minutes=3)).isoformat()
    local.gravar("backup", f"obtida_em={futura}\nresponsavel=CGTI\n")
    assert _recusa(local) == evidencia.DATA_FUTURA


def test_a_folga_do_relogio_nao_e_futuro(local):
    quase = (AGORA + timedelta(minutes=1)).isoformat()
    local.gravar("backup", f"obtida_em={quase}\nresponsavel=CGTI\n")
    assert evidencia.ler(str(local), t.EVIDENCIA_BACKUP, agora=AGORA)


def test_o_atalho_e_recusado(local, tmp_path):
    fora = tmp_path / "fora"
    fora.write_text(BOA, encoding="utf-8")
    os.chmod(fora, 0o440)
    os.chmod(local, 0o750)
    (local / "backup").symlink_to(fora)
    os.chmod(local, 0o550)
    assert _recusa(local) == evidencia.FORA_DO_FORMATO


def test_o_arquivo_que_a_aplicacao_pode_gravar_e_recusado(local):
    local.gravar("backup", BOA, modo=0o640)
    assert _recusa(local) == evidencia.GRAVAVEL


def test_o_diretorio_que_a_aplicacao_pode_gravar_e_recusado(local):
    local.gravar("backup", BOA)
    os.chmod(local, 0o750)
    assert _recusa(local) == evidencia.GRAVAVEL


def test_a_recusa_por_escrita_vem_antes_de_ler_o_conteudo(local):
    """Um arquivo gravável **e** malformado é recusado por ser gravável: ele nem é lido."""
    local.gravar("backup", "lixo que não é chave e valor", modo=0o640)
    assert _recusa(local) == evidencia.GRAVAVEL
    assert stat.S_IMODE(os.stat(local / "backup").st_mode) == 0o640


def test_nome_desconhecido_e_erro_de_quem_chama(local):
    with pytest.raises(ValueError, match="desconhecida"):
        evidencia.ler(str(local), "outra-coisa", agora=AGORA)
