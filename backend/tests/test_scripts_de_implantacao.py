"""Os scripts e as unidades de `implantacao/`, conferidos a cada mudança (222, FR-12465 a FR-12470).

**O que o manual manda instalar é código, e código sem verificação apodrece.** Até a `222` os
scripts `ps-*` e as unidades do systemd existiam só como blocos de texto do manual de implantação:
um `fi` a menos só aparecia no dia da implantação, no servidor. Aqui eles são lidos da pasta
versionada (FR-12465), e um erro de sintaxe reprova a suíte (FR-12466).

**O que este arquivo NÃO prova: que algo funciona num servidor.** `bash -n` confere a sintaxe, e os
demais casos conferem as referências de um arquivo a outro. Nenhum script daqui foi ensaiado numa
VM; o `shellcheck` roda só no CI, porque não está em toda máquina de quem desenvolve.

**Os dois scripts que rodam aqui de verdade são os que gravam evidência** (FR-12468), e rodam sem
root porque aceitam o diretório por variável. O formato é contrato com a app `diagnostico`: o que
se confere é o que o leitor dela exige — a data com fuso, o responsável, o modo do arquivo.

**Sem banco.** Nenhum caso toca o Django.
"""

import os
import pathlib
import re
import shutil
import stat
import subprocess
from datetime import datetime

import pytest

RAIZ = pathlib.Path(__file__).resolve().parents[2]
SBIN = RAIZ / "implantacao" / "sbin"
SYSTEMD = RAIZ / "implantacao" / "systemd"

SCRIPTS = sorted(SBIN.iterdir())
SERVICOS = sorted(SYSTEMD.glob("*.service"))
TEMPORIZADORES = sorted(SYSTEMD.glob("*.timer"))

# O que o manual manda instalar. A lista é fechada de propósito: um script apagado por engano, ou
# um novo que ninguém descreveu no manual, aparece aqui, e não no servidor.
ESPERADOS = {
    "ps-alerta",
    "ps-ativar",
    "ps-backup",
    "ps-conferir-documentos",
    "ps-construir",
    "ps-gravar-evidencia",
    "ps-manage",
    "ps-migrar",
    "ps-registrar-restauracao",
    "ps-verificar",
}


def _nomes(caminhos):
    return [caminho.name for caminho in caminhos]


def _diretivas(unidade):
    """As linhas `Chave=valor` de uma unidade, sem os comentários."""
    return [
        tuple(linha.split("=", 1))
        for linha in unidade.read_text(encoding="utf-8").splitlines()
        if "=" in linha and not linha.lstrip().startswith(("#", ";"))
    ]


def _comandos(unidade):
    """O que cada `ExecStart` e `ExecStartPost` executa, sem o prefixo que o systemd interpreta."""
    return [
        valor.lstrip("-+@!:").split()[0]
        for chave, valor in _diretivas(unidade)
        if chave in ("ExecStart", "ExecStartPost")
    ]


# ---- Os scripts (FR-12465, FR-12466) -----------------------------------------------------------


def test_a_pasta_traz_os_scripts_que_o_manual_manda_instalar():
    assert set(_nomes(SCRIPTS)) == ESPERADOS


@pytest.mark.parametrize("script", SCRIPTS, ids=_nomes(SCRIPTS))
def test_o_script_tem_sintaxe_valida(script):
    resultado = subprocess.run(
        [shutil.which("bash") or "bash", "-n", str(script)],
        capture_output=True,
        text=True,
        timeout=30,
    )

    assert resultado.returncode == 0, resultado.stderr


@pytest.mark.parametrize("script", SCRIPTS, ids=_nomes(SCRIPTS))
def test_o_script_e_executavel_e_declara_o_interpretador(script):
    """O `install` do manual preserva o modo; e o `git archive` da release, também."""
    assert script.is_file() and not script.is_symlink()
    assert os.access(script, os.X_OK), f"{script.name} sem o bit de execução"
    assert script.read_text(encoding="utf-8").splitlines()[0] == "#!/usr/bin/env bash"


@pytest.mark.parametrize("script", SCRIPTS, ids=_nomes(SCRIPTS))
def test_o_script_so_chama_script_que_existe(script):
    """Um `ps-*` chama outro pelo caminho instalado, e um nome errado só falharia no servidor."""
    chamados = set(re.findall(r"/usr/local/sbin/(ps-[a-z-]+)", script.read_text(encoding="utf-8")))

    assert chamados <= ESPERADOS, f"{script.name} chama {sorted(chamados - ESPERADOS)}"


# ---- As unidades (FR-12466) --------------------------------------------------------------------


def test_ha_unidades_para_conferir():
    """Sem isto, uma pasta vazia deixaria todos os casos parametrizados abaixo sem rodar."""
    assert "processoseletivo.service" in _nomes(SERVICOS)
    assert len(TEMPORIZADORES) >= 6


@pytest.mark.parametrize("unidade", SERVICOS, ids=_nomes(SERVICOS))
def test_a_unidade_chama_script_que_existe(unidade):
    """O binário de fora — o gunicorn da release — não é desta pasta, e fica fora da conferência."""
    comandos = _comandos(unidade)
    assert comandos, f"{unidade.name} não executa nada"

    for comando in comandos:
        if comando.startswith("/usr/local/sbin/"):
            assert (SBIN / pathlib.PurePosixPath(comando).name).is_file(), (
                f"{unidade.name} chama {comando}, que não existe em implantacao/sbin/"
            )


@pytest.mark.parametrize("unidade", SERVICOS, ids=_nomes(SERVICOS))
def test_o_alerta_de_falha_aponta_para_unidade_que_existe(unidade):
    for chave, valor in _diretivas(unidade):
        if chave == "OnFailure":
            modelo = re.sub(r"@[^.]*\.", "@.", valor.strip())
            assert (SYSTEMD / modelo).is_file(), f"{unidade.name}: OnFailure={valor}"


@pytest.mark.parametrize("temporizador", TEMPORIZADORES, ids=_nomes(TEMPORIZADORES))
def test_o_temporizador_tem_a_unidade_de_servico(temporizador):
    """Sem `Unit=`, o temporizador dispara o serviço de mesmo nome — que precisa existir."""
    assert (SYSTEMD / f"{temporizador.stem}.service").is_file()
    assert "Unit" not in dict(_diretivas(temporizador))


def test_nenhuma_unidade_ignora_a_situacao_da_base_de_cep():
    """FR-12470: com `ExecStartPost=-`, o systemd ignorava o código de saída, e a base ausente ou
    vencida nunca acionava o alerta."""
    chamadas = [
        (unidade.name, valor)
        for unidade in SERVICOS
        for chave, valor in _diretivas(unidade)
        if chave.startswith("Exec") and "situacao_dos_ceps" in valor
    ]

    assert chamadas, "nenhuma unidade confere a situação da base de CEP"
    for nome, valor in chamadas:
        assert not valor.startswith("-"), f"{nome} ignora o código de saída de situacao_dos_ceps"
    assert "OnFailure" in dict(_diretivas(SYSTEMD / "ps-ceps.service"))


def test_a_limpeza_e_um_comando_so():
    """FR-12439: três `ExecStart` encadeados faziam a falha do primeiro impedir os outros dois."""
    comandos = [
        valor for chave, valor in _diretivas(SYSTEMD / "ps-limpeza.service") if chave == "ExecStart"
    ]

    assert comandos == [
        "/usr/local/sbin/ps-manage limpar_registros_expirados --banco processo_seletivo"
    ]


def test_so_a_verificacao_completa_tem_temporizador_proprio():
    """FR-12469: quem executa a verificação contínua é o `ps-verificar`. Dois temporizadores para
    a mesma execução disputariam a vez, e um sairia sempre com o código 3. A completa, desde a
    `225` (FR-12706), roda uma vez por dia, fora dos minutos do `ps-verificar`."""
    chamam = {
        unidade.name: valor
        for unidade in SERVICOS
        for chave, valor in _diretivas(unidade)
        if chave == "ExecStart" and "diagnosticar_ambiente" in valor
    }

    assert set(chamam) == {"ps-diagnostico.service"}
    assert "--completo --origem rotina" in chamam["ps-diagnostico.service"]
    horario = dict(_diretivas(SYSTEMD / "ps-diagnostico.timer"))["OnCalendar"]
    dia, minuto = horario.split()[0], int(horario.split(":")[1])
    assert dia == "*-*-*" and minuto % 5 != 0
    assert "diagnosticar_ambiente" in (SBIN / "ps-verificar").read_text(encoding="utf-8")


# ---- As evidências (FR-12468) ------------------------------------------------------------------


def _rodar(script, *argumentos, evidencias, **ambiente):
    """Roda o script como o servidor rodaria, com o diretório das evidências trocado.

    O ambiente é montado, e não herdado: o arquivo de ambiente aponta para um caminho que não
    existe, para que um `/etc/processoseletivo` da máquina de quem desenvolve não entre no caso.
    """
    return subprocess.run(
        [str(SBIN / script), *argumentos],
        env={
            "PATH": os.environ.get("PATH", ""),
            "PS_EVIDENCIAS_DIR": str(evidencias),
            "PS_EVIDENCIAS_ENV": str(evidencias / "nao-existe.env"),
            **ambiente,
        },
        capture_output=True,
        text=True,
        timeout=30,
    )


def _campos(arquivo):
    """O arquivo como o leitor da aplicação o lê: `chave=valor`, sem comentário nem linha vazia."""
    return dict(
        linha.split("=", 1)
        for linha in arquivo.read_text(encoding="utf-8").splitlines()
        if linha and not linha.startswith("#")
    )


def _modo(arquivo):
    return stat.S_IMODE(arquivo.stat().st_mode)


def test_a_evidencia_gravada_tem_data_com_fuso_e_modo_de_leitura(tmp_path):
    resultado = _rodar(
        "ps-gravar-evidencia",
        "backup",
        "resumo=banco e documentos enviados ao destino externo",
        evidencias=tmp_path,
    )

    assert resultado.returncode == 0, resultado.stderr
    # Só o arquivo final: o temporário da troca de nome não fica para trás.
    assert [item.name for item in tmp_path.iterdir()] == ["backup"]
    campos = _campos(tmp_path / "backup")
    assert set(campos) == {"obtida_em", "responsavel", "resumo"}
    assert datetime.fromisoformat(campos["obtida_em"]).tzinfo is not None
    assert campos["responsavel"] == "Infraestrutura"
    assert campos["resumo"] == "banco e documentos enviados ao destino externo"
    assert _modo(tmp_path / "backup") == 0o640
    assert (tmp_path / "backup").stat().st_size <= 4096


def test_a_evidencia_leva_as_chaves_passadas_e_o_responsavel_declarado(tmp_path):
    ambiente = tmp_path / "evidencias.env"
    ambiente.write_text(
        'RESPONSAVEL_INFRAESTRUTURA="CGTI — infraestrutura"\n'
        'RESPONSAVEL_MONITORAMENTO="CGTI — monitoramento"\n',
        encoding="utf-8",
    )
    evidencias = tmp_path / "evidencias"
    evidencias.mkdir()

    certificado = _rodar(
        "ps-gravar-evidencia",
        "certificado",
        "valida_ate=2027-02-18T23:59:59-03:00",
        evidencias=evidencias,
        PS_EVIDENCIAS_ENV=str(ambiente),
    )
    externa = _rodar(
        "ps-gravar-evidencia",
        "verificacao-externa",
        "obtida_em=2026-12-24T07:58:41-03:00",
        "resumo=consulta de /health pela origem do monitoramento",
        evidencias=evidencias,
        PS_EVIDENCIAS_ENV=str(ambiente),
    )

    assert certificado.returncode == 0, certificado.stderr
    assert externa.returncode == 0, externa.stderr
    campos = _campos(evidencias / "certificado")
    assert campos["valida_ate"] == "2027-02-18T23:59:59-03:00"
    assert campos["responsavel"] == "CGTI — infraestrutura"
    assert datetime.fromisoformat(campos["obtida_em"]).tzinfo is not None
    campos = _campos(evidencias / "verificacao-externa")
    assert campos["obtida_em"] == "2026-12-24T07:58:41-03:00"
    assert campos["responsavel"] == "CGTI — monitoramento"


def test_a_evidencia_nova_substitui_a_anterior_inteira(tmp_path):
    _rodar("ps-gravar-evidencia", "backup", "resumo=o primeiro", evidencias=tmp_path)
    resultado = _rodar("ps-gravar-evidencia", "backup", evidencias=tmp_path)

    assert resultado.returncode == 0, resultado.stderr
    assert "resumo" not in _campos(tmp_path / "backup")
    assert [item.name for item in tmp_path.iterdir()] == ["backup"]


@pytest.mark.parametrize(
    "argumentos",
    [
        ("senhas", "resumo=fora da lista"),
        (),
        ("backup", "resumo=uma linha\noutra linha"),
        ("backup", "obtida_em=2026-12-24T08:00:00"),
        ("backup", "resumo=" + "ã" * 201),
        ("backup", "senha=valor"),
        ("backup", "resumo"),
        ("backup", "valida_ate=2027-02-18T23:59:59-03:00"),
        ("certificado",),
        ("restauracao", "resumo=sem quem registrou"),
    ],
    ids=[
        "nome desconhecido",
        "sem nome",
        "quebra de linha no valor",
        "data sem fuso",
        "resumo acima de 200 caracteres",
        "chave fora do contrato",
        "sem o sinal de igual",
        "validade fora do certificado",
        "certificado sem validade",
        "restauração sem quem registrou",
    ],
)
def test_a_gravacao_recusada_nao_deixa_arquivo(tmp_path, argumentos):
    resultado = _rodar("ps-gravar-evidencia", *argumentos, evidencias=tmp_path)

    assert resultado.returncode != 0
    assert resultado.stderr.strip()
    assert list(tmp_path.iterdir()) == []


def test_o_resumo_de_200_caracteres_acentuados_cabe(tmp_path):
    """O limite é de caracteres, e não de bytes: a contagem não pode depender do locale."""
    resultado = _rodar(
        "ps-gravar-evidencia", "backup", "resumo=" + "ã" * 200, evidencias=tmp_path, LC_ALL="C"
    )

    assert resultado.returncode == 0, resultado.stderr


def test_a_gravacao_nao_cria_o_diretorio_das_evidencias(tmp_path):
    """Dono, grupo e modo do diretório são da implantação: criado pelo script, a aplicação o
    recusaria como local que ela pode gravar."""
    ausente = tmp_path / "evidencias"

    resultado = _rodar("ps-gravar-evidencia", "backup", evidencias=ausente)

    assert resultado.returncode != 0
    assert not ausente.exists()


def test_o_ensaio_de_restauracao_registrado_leva_quem_registrou(tmp_path):
    resumo = "restauração em VM descartável, 47 min, conferência de documentos sem divergência"

    resultado = _rodar(
        "ps-registrar-restauracao", resumo, evidencias=tmp_path, SUDO_USER="fulano.admin"
    )

    assert resultado.returncode == 0, resultado.stderr
    assert [item.name for item in tmp_path.iterdir()] == ["restauracao"]
    campos = _campos(tmp_path / "restauracao")
    assert set(campos) == {"obtida_em", "responsavel", "registrada_por", "resumo"}
    assert datetime.fromisoformat(campos["obtida_em"]).tzinfo is not None
    assert campos["registrada_por"] == "fulano.admin"
    assert campos["resumo"] == resumo
    assert _modo(tmp_path / "restauracao") == 0o640


@pytest.mark.parametrize(
    "argumentos",
    [(), ("",), ("um resumo", "e outro"), ("x" * 201,), ("uma linha\noutra",)],
    ids=["sem resumo", "resumo vazio", "dois argumentos", "acima de 200", "quebra de linha"],
)
def test_o_registro_do_ensaio_recusado_nao_deixa_arquivo(tmp_path, argumentos):
    resultado = _rodar(
        "ps-registrar-restauracao", *argumentos, evidencias=tmp_path, SUDO_USER="fulano.admin"
    )

    assert resultado.returncode != 0
    assert list(tmp_path.iterdir()) == []


# ---- O alerta de erro interno (225, FR-12701) --------------------------------------------------


def _erros_internos(tmp_path, linhas):
    """O `awk` do `ps-verificar`, tirado do script: o resto dele só roda num servidor."""
    texto = (SBIN / "ps-verificar").read_text(encoding="utf-8")
    programa = re.search(r"awk -v desde=.*? '\n(.*?)'\)", texto, re.S).group(1)
    registro = tmp_path / "access.log"
    registro.write_text("".join(f"{linha}\n" for linha in linhas), encoding="utf-8")
    return subprocess.run(
        [
            "awk",
            "-v",
            "desde=2026-12-26T10:00:00-03:00",
            "-v",
            "ate=2026-12-26T10:05:00-03:00",
            programa,
            str(registro),
        ],
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    ).stdout.strip()


def _acesso(hora, status, endereco="/selecoes/", rid="a1"):
    return (
        f'10.0.0.1 [2026-12-26T{hora}-03:00] "GET {endereco} HTTP/2.0" {status} 120 0.010 rid={rid}'
    )


def test_o_erro_interno_e_contado_uma_vez_so_e_o_alerta_nao_leva_o_endereco(tmp_path):
    saida = _erros_internos(
        tmp_path,
        [
            _acesso("10:00:00", 500, rid="ja-contado"),
            _acesso("10:01:00", 500, rid="b2"),
            # O `$uri` do nginx sai decodificado, e pode ter espaço: a posição da coluna não serve.
            _acesso("10:02:00", 502, endereco="/selecoes/um nome qualquer", rid="c3"),
            _acesso("10:05:01", 500, rid="da-proxima"),
        ],
    )

    assert saida == "2 502 rid=c3"


def test_a_manutencao_e_o_que_nao_e_erro_nao_alertam(tmp_path):
    linhas = [
        _acesso("10:01:00", 503, endereco="/diagnostico"),
        _acesso("10:01:00", 200),
        _acesso("10:01:00", 404, endereco="/500 "),
    ]

    assert _erros_internos(tmp_path, linhas) == ""


# ---- O pacote de implantação (225, FR-12702, FR-12707) -----------------------------------------


def test_a_release_leva_o_manual_do_sistema_e_o_servidor_travado_no_lock():
    texto = (SBIN / "ps-construir").read_text(encoding="utf-8")

    caminhos = re.search(r"git .*archive .*\"\$SHA\" (.*?) \|", texto).group(1).split()
    assert set(caminhos) == {"backend", "implantacao", "docs/visao-sistema"}
    assert all((RAIZ / caminho).is_dir() for caminho in caminhos)
    # O gunicorn vem do lock, com hash, e não de um `pip install` ao lado.
    assert "uv sync --locked --extra producao" in texto
    assert "pip install" not in texto
    assert 'name = "gunicorn"' in (RAIZ / "backend" / "uv.lock").read_text(encoding="utf-8")
