from processo_seletivo.coincidencias.models import (
    CasoDeCpfCoincidente,
    DecisaoDeCpfCoincidente,
    EfeitoDaInscricao,
)


def nomes(modelo):
    return {restricao.name for restricao in modelo._meta.constraints}


def test_o_caso_e_unico_por_edital_e_cpf():
    assert "uq_caso_cpf_por_edital" in nomes(CasoDeCpfCoincidente)
    assert "ck_caso_cpf_com_onze_digitos" in nomes(CasoDeCpfCoincidente)


def test_a_regra_de_cpf_coincidente_fica_sem_prender_o_cronograma():
    # 193 (FR-9500): nada lê a regra, mas as linhas ficam (nada é excluído); o Evento que ela
    # apontou pode sair do Cronograma.
    from django.db import models as django_models

    from processo_seletivo.coincidencias.models import RegraDeCpfCoincidente

    for nome in ("evento_de_evidencia", "evento_de_revisao"):
        campo = RegraDeCpfCoincidente._meta.get_field(nome)
        assert campo.null is True
        assert campo.remote_field.on_delete is django_models.SET_NULL


def test_a_decisao_e_o_efeito_sao_ato_separado_do_caso():
    assert "status" not in {campo.name for campo in CasoDeCpfCoincidente._meta.get_fields()}
    assert "ck_decisao_cpf_natureza" in nomes(DecisaoDeCpfCoincidente)
    assert "ck_efeito_cpf_substituicao" in nomes(EfeitoDaInscricao)
