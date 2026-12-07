from processo_seletivo.divulgacao.domain import inscricoes as dominio


def test_recebidas_mantem_todos_os_envios_e_preliminar_assinala_substituida():
    inscricoes = [
        {
            "id": "antiga",
            "perfil_id": "perfil",
            "modalidade_id": None,
            "nome": "Pessoa",
            "protocolo": "1",
        },
        {
            "id": "nova",
            "perfil_id": "perfil",
            "modalidade_id": None,
            "nome": "Pessoa",
            "protocolo": "2",
        },
    ]
    recebidas = dominio.projetar(
        natureza=dominio.RECEBIDAS,
        inscricoes=inscricoes,
        resultados=None,
        perfis=[("perfil", "Perfil")],
        substituidas=["antiga"],
    )
    preliminar = dominio.projetar(
        natureza=dominio.PRELIMINAR,
        inscricoes=inscricoes,
        resultados={
            "antiga": {"id": "r1", "habilitada": True},
            "nova": {"id": "r2", "habilitada": True},
        },
        perfis=[("perfil", "Perfil")],
        substituidas=["antiga"],
    )

    assert [item.situacao for item in recebidas.itens] == [
        dominio.RECEBIDA,
        dominio.RECEBIDA,
    ]
    assert [item.situacao for item in preliminar.itens] == [
        dominio.SUBSTITUIDA_POR_ENVIO_POSTERIOR,
        dominio.DEFERIDA,
    ]


def test_recebidas_preserva_e_preliminar_assinala_identificacao_incompativel():
    inscricoes = [
        {
            "id": "incompativel",
            "perfil_id": "perfil",
            "modalidade_id": None,
            "nome": "Pessoa",
            "protocolo": "1",
        }
    ]

    recebidas = dominio.projetar(
        natureza=dominio.RECEBIDAS,
        inscricoes=inscricoes,
        resultados=None,
        perfis=[("perfil", "Perfil")],
        sem_efeito=["incompativel"],
    )
    preliminar = dominio.projetar(
        natureza=dominio.PRELIMINAR,
        inscricoes=inscricoes,
        resultados={"incompativel": {"id": "r1", "habilitada": True}},
        perfis=[("perfil", "Perfil")],
        sem_efeito=["incompativel"],
    )

    assert recebidas.itens[0].situacao == dominio.RECEBIDA
    assert preliminar.itens[0].situacao == dominio.SEM_EFEITO_IDENTIFICACAO_INCOMPATIVEL
    assert preliminar.perfis[0]["listas"][0]["nao_constam"] == 1
