"""Um curso com três listas em que a mesma pessoa pode ser chamada por duas (208).

Uma vaga na ampla, uma na reserva de PPI e uma na de PcD; sete inscritas, as três primeiras PPI e as
duas seguintes PcD; a faixa alcança todas, e todas estão habilitadas. **Três PPI, e não duas**: a
ordem pode dar a ampla a uma delas, e ainda assim precisa sobrar quem chamar depois de `pessoa`.
**Duas PcD, e não uma**, pelo mesmo motivo: com uma só, a lista PcD ficava vazia sempre que o
sorteio dava a ampla a ela, cerca de uma vez em sete.

A ordem vem do sorteio e muda entre execuções: o cenário **nomeia papéis** a partir dela, em vez de
supor quem caiu onde.

- `titular`: quem ocupa a vaga da ampla;
- `pessoa`: a titular da PPI, que também está na ampla e não ocupa vaga lá.

Funções ficam aqui, e a fixture fica no módulo que a usa — a regra de `tests/fixtures/corte.py`.
"""

from contextlib import contextmanager
from dataclasses import dataclass
from unittest.mock import patch

from processo_seletivo.convocacao.application import selectors as convocacao
from processo_seletivo.convocacao.application.convocar import convocar as praticar
from processo_seletivo.convocacao.application.desfechar import desfechar as registrar_desfecho
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.ocupacao.application import selectors as ocupacao
from processo_seletivo.ocupacao.domain.apuracao import chave_da_inscricao
from tests.fixtures.bolsista import RECORTES, apurar, emitir_cortes
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.ocupacao_sorteada import certame_sorteado_com_quadro
from tests.fixtures.sorteio import LISTA_PPI, MARCO

FUNDAMENTO = "Carta entregue pela pessoa na secretaria do curso."


@contextmanager
def antes_da_223():
    """A segunda chamada como era possível até a `223`: o par em aberto que o acervo ainda tem.

    Só a recusa da **chamada** se suspende. A do segundo aceite continua valendo, porque é para esse
    par que ela existe.
    """
    from processo_seletivo.convocacao.application import noutra_lista

    with patch.object(noutra_lista, "recusar_a_chamada", lambda *_: None):
        yield


@dataclass
class DuasListas:
    certame: dict
    gestor: object
    titular: str
    pessoa: str

    @property
    def edital(self):
        return self.certame["edital"]

    def contexto(self, lista):
        return convocacao.contexto_do_recorte(
            edital=self.edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=lista
        )

    def ocupando(self, lista):
        return {chave_da_inscricao(i) for i in self.contexto(lista)["ocupando"]}

    def fila(self, lista):
        return [chave_da_inscricao(i) for i in self.contexto(lista)["fila"]]

    def retrato(self):
        """Quem ocupa vaga em cada lista."""
        return {lista: self.ocupando(lista) for lista in RECORTES}

    def vigente(self, lista):
        return ocupacao.apuracao_vigente(
            edital=self.edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=lista
        )

    def causas(self, lista):
        return [c["causa"] for c in ocupacao.causas_de_obsolescencia(self.vigente(lista))]

    def chamar(self, lista, inscricao, *, chave, **extra):
        return praticar(
            actor=self.gestor,
            processo_id=self.edital.processo_id,
            edital_id=self.edital.id,
            perfil_id=PROFILE_ID,
            marco_id=MARCO,
            lista_id=lista,
            inscricao_id=inscricao,
            fundamento="Convocação para a vaga do curso.",
            idempotency_key=chave,
            correlation_id="teste-208",
            **extra,
        )

    def publicar(self, *atos):
        """A comunicação de cada chamada: sem ela, a pessoa ainda não vê a convocação (125)."""
        from processo_seletivo.convocacao.application.comunicar import comunicar

        for ato in atos:
            comunicar(
                actor=self.gestor,
                processo_id=self.edital.processo_id,
                convocacao_id=ato["id"],
                idempotency_key=f"publicar-{ato['id']}",
                correlation_id="teste-208",
                referencia_da_publicacao="site do Cefor, 10/01/2027",
            )

    def desfechar(self, convocacao_id, especie, *, chave, **extra):
        return registrar_desfecho(
            actor=self.gestor,
            processo_id=self.edital.processo_id,
            convocacao_id=convocacao_id,
            especie=especie,
            fundamento=extra.pop("fundamento", FUNDAMENTO),
            idempotency_key=chave,
            correlation_id="teste-208",
            **extra,
        )

    def vagar_a_ampla(self):
        """A titular da ampla desiste do curso: a vaga falta, e ninguém sobe sozinho.

        Desistência, e não indeferimento: se ela for uma das cotistas, sair só da ampla a traria de
        volta à PPI, à frente de `pessoa`, e o cenário mudaria conforme o sorteio. **Com a chave
        ligada**, portanto: quem testa a desligada a desliga depois desta chamada.
        """
        chamada = self.chamar(None, self.titular, chave="208-titular")
        self.desfechar(chamada["id"], nomes.DESISTENCIA_EXPRESSA, chave="208-titular-fora")

    def chamar_nas_duas(self):
        """A mesma pessoa com chamada em aberto na ampla e na PPI, nesta ordem, como antes da 223.

        O par não nasce mais pelo comando, e a desistência e a renúncia da `208` continuam tendo de
        encerrá-lo onde ele já existe.
        """
        self.vagar_a_ampla()
        na_ampla = self.chamar(None, self.pessoa, chave="208-na-ampla", justifica_precedencia=True)
        with antes_da_223():
            na_ppi = self.chamar(LISTA_PPI, self.pessoa, chave="208-na-ppi")
        return na_ampla, na_ppi


def montar_duas_listas(
    gestor, api_client, manager_headers, process_payload, *, prefixo="208", cotistas_pcd=2
):
    from tests.integration.ocupacao.test_concomitancia import habilitar

    certame = certame_sorteado_com_quadro(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo=prefixo,
        com_corte=True,
        quantos=5 + cotistas_pcd,
        cotistas_ppi=3,
        cotistas_pcd=cotistas_pcd,
        geral=1,
        ppi=1,
        pcd=1,
        alvo=5 + cotistas_pcd,
    )
    emitir_cortes(certame, gestor, prefixo)
    habilitar(certame, certame["inscricoes"])
    for indice, lista in enumerate(RECORTES):
        apurar(certame, gestor, lista, chave=f"{prefixo}-inicial-{indice}")
    cenario = DuasListas(certame, gestor, titular="", pessoa="")
    [cenario.titular] = cenario.ocupando(None)
    [cenario.pessoa] = cenario.ocupando(LISTA_PPI)
    return cenario
