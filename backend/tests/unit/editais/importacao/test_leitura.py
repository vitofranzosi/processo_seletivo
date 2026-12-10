"""A camada de leitura do arquivo de configuração (183, T-004; FR-8503, FR-8507 a FR-8512, FR-8560).

Cada caso prova uma recusa **antes** de qualquer tradução, com a mensagem que a pessoa lê. A ordem
dos passos é parte da defesa: o tamanho antes da decodificação, a profundidade antes do parser.
"""

import json

import pytest

from processo_seletivo.editais.importacao import CONTRATO, leitura
from processo_seletivo.editais.importacao.leitura import Recusa, ler, profundidade_maxima
from tests.unit.editais.importacao.base import arquivo_minimo, em_bytes, modalidade

LIMITE = 1024 * 1024


def _ler(conteudo, **opcoes):
    return ler(
        conteudo, limite_bytes=opcoes.get("limite", LIMITE), profundidade=opcoes.get("prof", 32)
    )


def _recusa(conteudo, **opcoes) -> Recusa:
    with pytest.raises(Recusa) as erro:
        _ler(conteudo, **opcoes)
    assert erro.value.camada == "leitura"
    return erro.value


def _mensagens(recusa):
    return " | ".join(f"{p.onde}: {p.mensagem}" for p in recusa.problemas)


def test_o_arquivo_minimo_passa():
    documento = _ler(em_bytes(arquivo_minimo()))
    assert documento["contrato"] == CONTRATO


def test_tamanho_acima_do_limite_e_recusado_antes_de_decodificar():
    # Bytes inválidos em UTF-8: se o tamanho não viesse primeiro, a recusa seria outra.
    recusa = _recusa(b"\xff" * 2048, limite=1024)
    assert "passa de" in _mensagens(recusa)


def test_arquivo_vazio():
    assert "vazio" in _mensagens(_recusa(b"   "))


def test_bom_e_recusado():
    assert "BOM" in _mensagens(_recusa(b"\xef\xbb\xbf" + em_bytes(arquivo_minimo())))


def test_nao_utf8_e_recusado():
    assert "UTF-8" in _mensagens(_recusa('{"a": "ação"}'.encode("latin-1")))


def test_nao_json_diz_linha_e_coluna():
    recusa = _recusa(b'{"contrato": "x",\n  oops}')
    assert "não é um JSON válido" in recusa.problemas[0].mensagem
    assert "linha 2" in recusa.problemas[0].onde


def test_chave_repetida_e_recusada():
    texto = (
        em_bytes(arquivo_minimo())
        .decode()
        .replace('"pendencias": []', '"pendencias": [], "pendencias": []')
    )
    assert "aparece duas vezes" in _mensagens(_recusa(texto.encode()))


@pytest.mark.parametrize("constante", ["NaN", "Infinity", "-Infinity"])
def test_constantes_que_json_nao_tem_sao_recusadas(constante):
    texto = em_bytes(arquivo_minimo()).decode().replace('"paginas": 10', f'"paginas": {constante}')
    _recusa(texto.encode())


def test_profundidade_e_medida_antes_do_parser_sem_estourar_a_pilha():
    profundo = b'{"a":' * 100_000 + b"1" + b"}" * 100_000
    recusa = _recusa(profundo, limite=10 * LIMITE)
    assert "aninhadas demais" in _mensagens(recusa)


def test_a_medida_ignora_colchetes_dentro_de_texto():
    assert profundidade_maxima('{"a": "[[[[{{{{\\"]]"}') == 1


def test_versao_maior_diferente_diz_a_esperada():
    documento = arquivo_minimo()
    documento["contrato"] = "gps.edital.configuracao/2"
    mensagem = _mensagens(_recusa(em_bytes(documento)))
    assert "gps.edital.configuracao/2" in mensagem and CONTRATO in mensagem


def test_json_que_nao_e_do_gps():
    assert "não é um arquivo de configuração" in _mensagens(_recusa(b'{"nome": "outra coisa"}'))
    assert "não é um arquivo de configuração" in _mensagens(_recusa(b"[1, 2, 3]"))


def test_propriedade_desconhecida_e_recusada_com_o_nome_e_o_lugar():
    documento = arquivo_minimo()
    documento["perfis"][0]["publicar_automaticamente"] = True
    recusa = _recusa(em_bytes(documento))
    assert "«publicar_automaticamente»" in recusa.problemas[0].mensagem
    assert recusa.problemas[0].onde == "perfis › 1"


def test_extensoes_sao_aceitas():
    documento = arquivo_minimo()
    documento["extensoes"] = {"meu_sistema": {"qualquer": [1, 2]}}
    assert _ler(em_bytes(documento))["extensoes"]


def test_origem_e_obrigatoria_por_objeto():
    documento = arquivo_minimo()
    del documento["perfis"][0]["origem"]
    assert "«origem»" in _mensagens(_recusa(em_bytes(documento)))


def test_cardinalidade_tem_limite():
    documento = arquivo_minimo()
    documento["perfis"] = [dict(documento["perfis"][0], ref=f"p-{i}") for i in range(301)]
    assert "limite de 300" in _mensagens(_recusa(em_bytes(documento)))


def test_ref_repetida_e_recusada():
    documento = arquivo_minimo()
    documento["cronograma"][0]["ref"] = "polo-a"
    assert "usada por mais de um objeto" in _mensagens(_recusa(em_bytes(documento)))


def test_ref_inexistente_no_quadro():
    documento = arquivo_minimo()
    perfil = documento["perfis"][0]
    perfil["modalidades"] = [modalidade("a-pcd", "PcD")]
    perfil["quadro_de_vagas"] = {
        "ampla": 19,
        "reservadas": [{"modalidade": "a-ppi", "vagas": 1}],
        "origem": perfil["origem"],
    }
    recusa = _recusa(em_bytes(documento))
    assert "«a-ppi» não existe" in recusa.problemas[0].mensagem
    assert recusa.problemas[0].onde == "perfis › 1 › quadro_de_vagas › reservadas › 1 › modalidade"


def test_quadro_aponta_modalidade_de_outro_perfil():
    documento = arquivo_minimo()
    outro = dict(documento["perfis"][0], ref="polo-b", nome="Polo B")
    outro["modalidades"] = [modalidade("b-pcd", "PcD")]
    documento["perfis"].append(outro)
    documento["perfis"][0]["quadro_de_vagas"] = {
        "ampla": 19,
        "reservadas": [{"modalidade": "b-pcd", "vagas": 1}],
        "origem": outro["origem"],
    }
    assert "deste Perfil" in _mensagens(_recusa(em_bytes(documento)))


def test_referencia_de_tipo_errado():
    documento = arquivo_minimo()
    documento["etapas"] = [
        {
            "ref": "et-1",
            "nome": "Títulos",
            "ordem": 1,
            "forma": "pontuada",
            "eliminatoria": True,
            "classificatoria": True,
            "evento": "polo-a",
            "origem": documento["perfis"][0]["origem"],
        }
    ]
    assert "deveria apontar um Evento" in _mensagens(_recusa(em_bytes(documento)))


def test_uma_ampla_por_perfil_e_fora_das_reservadas():
    documento = arquivo_minimo()
    perfil = documento["perfis"][0]
    perfil["modalidades"] = [
        modalidade("a-ac", "AC", ampla=True),
        modalidade("a-ac2", "AC2", ampla=True),
    ]
    assert "mais de uma Modalidade" in _mensagens(_recusa(em_bytes(documento)))

    perfil["modalidades"] = [modalidade("a-ac", "AC", ampla=True)]
    perfil["quadro_de_vagas"] = {
        "ampla": 19,
        "reservadas": [{"modalidade": "a-ac", "vagas": 1}],
        "origem": perfil["origem"],
    }
    assert "não é lista reservada" in _mensagens(_recusa(em_bytes(documento)))


def test_pendencia_aponta_ref_inexistente():
    documento = arquivo_minimo()
    documento["pendencias"] = [
        {
            "tipo": "ambiguidade",
            "assunto": "perfis",
            "texto": "x",
            "refs": ["nada"],
            "origem": documento["perfis"][0]["origem"],
        }
    ]
    assert "«nada» não existe" in _mensagens(_recusa(em_bytes(documento)))


def test_o_esquema_carregado_e_o_do_arquivo_de_recursos():
    from processo_seletivo.editais.importacao import ESQUEMA

    assert leitura.esquema() == json.loads(ESQUEMA.read_text(encoding="utf-8"))


def test_decimal_acima_do_que_o_gps_guarda_diz_o_limite():
    """«1000» não é erro de escrita: é o teto da coluna (revisão do PR 593)."""
    doc = arquivo_minimo()
    doc["etapas"] = [
        {
            "ref": "et-1",
            "nome": "Prova",
            "ordem": 1,
            "forma": "pontuada",
            "eliminatoria": True,
            "classificatoria": True,
            "nota_maxima": "1000",
            "origem": doc["perfis"][0]["origem"],
        }
    ]
    assert "999.9999, o maior valor que o GPS guarda" in _mensagens(_recusa(em_bytes(doc)))
