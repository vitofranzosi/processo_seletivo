"""A vaga reservada sem quem a ocupe, lida pelas três telas e pelo ato (155, R-004, R-008).

**Por que mora na interface.** A condição é da ocupação (`ocupacao/domain/destinacao.py`), mas três
dos fatos que a impedem não são: o resultado do marco e o prazo de recurso são da divulgação, os
recursos pendentes são dos recursos, e quem foi chamado para a vaga é da condução. A ocupação não
importa a condução (`tests/test_dependencia_da_ocupacao.py`, `test_dependencia_da_convocacao.py`),
e o acréscimo da `097` já resolveu a mesma fronteira com um *callable* injetado. Este módulo é quem
o compõe — para a tela, que o lê uma vez, e para o ato, que o lê de novo sob a trava.

**Os fatos de cada marco são lidos uma vez** (155, R-008; FR-4686 da `135`): o detalhe do Edital tem
custo fixo por Edital, e a `Composicao` guarda o que já leu. O que é por recorte — as chamadas da
lista — é lido por recorte, e o número de recortes é o do quadro, e não o de inscritos.

**Uma frase só para as três telas** (155, D-004, UX-600): a ocupação, o Centro e a convocação dizem
a situação com as mesmas palavras, e a frase nomeia a lista, a quantidade e o que o Edital declara.
Nenhuma delas diz que alguém foi convocado, aceitou ou se matriculou (FR-6344): a chamada é "pessoa
chamada para esta vaga".
"""

from django.utils import timezone

from processo_seletivo.ocupacao.domain import destinacao as conta
from processo_seletivo.ocupacao.domain import nomes


class Composicao:
    """Os fatos externos de um Edital, guardados por marco e por recorte enquanto a tela é montada.

    É o *callable* que o ato e a leitura recebem como `fatos_externos`. Uma instância por pedido: o
    ato cria a dele sob a trava, e a guarda não sobrevive ao pedido que a criou.
    """

    def __init__(self, *, at=None):
        self.at = at
        self._do_marco = {}
        self._da_lista = {}
        self._do_sorteio = {}

    def __call__(
        self,
        *,
        edital,
        perfil_id,
        marco_id,
        lista_id,
        eliminados=None,
        at=None,
    ):
        momento = at or self.at
        marco = self._marco(edital, perfil_id, marco_id, momento)
        lista = self._lista(edital, perfil_id, marco_id, lista_id, momento)
        contra = eliminados or {}
        esvaziada = False
        if not contra and lista_id is not None and lista["natureza"] is None:
            # A lista de sorteio esvaziada antes da relação: o prazo é o da Etapa que a esvaziou.
            sorteio = self._sorteio_do_marco(edital, perfil_id, marco_id, momento)
            contra = ((sorteio or {}).get("eliminadas") or {}).get(str(lista_id)) or {}
            esvaziada = bool(contra)
        eliminacao = self._eliminacao(edital, perfil_id, contra, momento) if contra else {}
        # `{etapa: tem publicação que a diga?}` das eliminações que ninguém publicou ainda.
        caladas = eliminacao.pop("caladas", {})
        if any(caladas.values()) or (esvaziada and caladas and not marco["divulgado"]):
            # **O prazo que ainda não começou impede tanto quanto o que corre**: destinada antes, a
            # vaga já teria outra pessoa quando o recurso de quem foi eliminado chegasse. A Etapa
            # sem publicação possível não impede, porque a espera não teria fim; na lista esvaziada
            # antes do sorteio, quem a diz é o resultado do marco.
            eliminacao["eliminacao_nao_publicada"] = True
        return {
            "natureza_do_resultado": lista["natureza"],
            "prazo_recursal_ate": lista["prazo"],
            "recursos_pendentes": marco["recursos"],
            **eliminacao,
            "chamadas_em_curso": lista["chamadas"],
            "chamados": lista["chamados"],
        }

    # --- o que é do marco: os recursos sobre ele ---------------------------------------------

    def _marco(self, edital, perfil_id, marco_id, at):
        chave = (str(perfil_id), str(marco_id))
        if chave not in self._do_marco:
            from processo_seletivo.divulgacao.models import PublicacaoResultado
            from processo_seletivo.inscricoes.models import Inscricao
            from processo_seletivo.recursos.application import selectors as recursos

            conteudo = _marco_publicado(edital, perfil_id, marco_id, at)
            publicacoes = list(
                PublicacaoResultado.objects.filter(edital=edital, marco_id=marco_id).values_list(
                    "id", flat=True
                )
            )
            pendentes = (
                recursos.recursos_pendentes_do_marco(
                    edital=edital,
                    marco_id=marco_id,
                    marco=conteudo,
                    publicacoes_do_marco=publicacoes,
                )
                if publicacoes
                else []
            )
            # **A nota em reavaliação pesa como o recurso sem decisão**: ela pode subir e devolver à
            # lista quem a faixa não alcançou. Só a de quem concorre neste Perfil, porque a Etapa
            # pode ser comum a vários.
            reavaliacoes = {
                inscricao
                for inscricao, _ in recursos.reavaliacoes_pendentes_do_marco(
                    edital=edital, marco=conteudo
                )
            }
            if reavaliacoes:
                reavaliacoes = Inscricao.objects.filter(
                    pk__in=reavaliacoes, profile_id=perfil_id
                ).values_list("pk", flat=True)
            self._do_marco[chave] = {
                "conteudo": conteudo,
                "recursos": len(pendentes) + len(reavaliacoes),
                "divulgado": bool(publicacoes),
            }
        return self._do_marco[chave]

    # --- o que é da lista: o resultado, o prazo e as chamadas ---------------------------------

    def _lista(self, edital, perfil_id, marco_id, lista_id, at):
        chave = (str(perfil_id), str(marco_id), str(lista_id) if lista_id else None)
        if chave not in self._da_lista:
            from processo_seletivo.divulgacao.application.selectors import vigente_do_marco
            from processo_seletivo.divulgacao.domain.publicabilidade import janela_aberta_ate

            marco = self._marco(edital, perfil_id, marco_id, at)
            vigente = vigente_do_marco(edital=edital, marco_id=marco_id, lista_id=lista_id)
            prazo = (
                janela_aberta_ate(
                    edital=edital,
                    marco_id=marco_id,
                    marco=marco["conteudo"],
                    at=at,
                    lista_id=lista_id,
                )
                if vigente is not None
                else None
            )
            chamadas, chamados = _chamadas_em_curso(
                edital, perfil_id, marco_id, lista_id, at=self.at
            )
            self._da_lista[chave] = {
                "natureza": vigente.natureza if vigente is not None else None,
                "prazo": prazo,
                "chamadas": chamadas,
                "chamados": chamados,
            }
        return self._da_lista[chave]

    # --- a lista de sorteio sem relação (155, R-007) ------------------------------------------

    def ausencia_de_concorrente(self, *, edital, perfil_id, marco_id, lista_id, at=None):
        """A ausência de concorrente na lista reservada de sorteio, lida na relação definitiva
        pertinente — `None` quando a pergunta não se coloca (155, D-011, FR-6332, FR-6333).

        `{"comprovada", "frase", "relacao"}`. **Comprovada são três fatos juntos** (R-007): a
        lista não tem quem concorra (as inscrições encerradas, e ninguém a declarou ou todos os que
        a declararam foram eliminados antes do sorteio — `sorteios.previa.recortes_sem_inscrito`), a
        relação vigente da **ampla** do marco existe, e
        nenhum participante dela declarou a lista. Sem a relação da ampla, a lista é "relação não
        congelada", e não lista vazia: ausência de registro não é ausência de concorrente.

        `None` também para a lista que tem relação ou ordem, e para a que alguém declarou: essas
        têm o caminho de sempre, e a tela já diz o que falta nelas.
        """
        if lista_id is None:
            return None
        sorteio = self._sorteio_do_marco(edital, perfil_id, marco_id, at or self.at)
        if sorteio is None or str(lista_id) not in sorteio["semInscrito"]:
            return None
        if sorteio["relacaoDaAmpla"] is None:
            return {
                "comprovada": False,
                "relacao": None,
                "frase": (
                    "Relação não congelada: a relação de habilitados da ampla concorrência deste "
                    "marco ainda não foi congelada, e só ela comprova que ninguém concorre por "
                    "esta lista. Nenhum ato é oferecido antes dela."
                ),
            }
        if str(lista_id) in sorteio["declaradasNaAmpla"]:
            return {
                "comprovada": False,
                "relacao": sorteio["relacaoDaAmpla"],
                "frase": (
                    "A relação da ampla concorrência deste marco tem participante que declarou "
                    "esta lista: a ausência de concorrente não está comprovada, e nenhum ato é "
                    "oferecido."
                ),
            }
        return {"comprovada": True, "relacao": sorteio["relacaoDaAmpla"], "frase": ""}

    def _sorteio_do_marco(self, edital, perfil_id, marco_id, at):
        """Os fatos do sorteio do marco, lidos uma vez: `None` quando o marco não sorteia."""
        chave = (str(perfil_id), str(marco_id))
        if chave not in self._do_sorteio:
            from processo_seletivo.editais.domain import marcos
            from processo_seletivo.sorteios.application.previa import (
                eliminadas_antes_do_sorteio,
                recortes_sem_inscrito,
            )
            from processo_seletivo.sorteios.application.selectors import relacao_vigente
            from processo_seletivo.sorteios.models import ParticipanteHabilitado

            conteudo = _conteudo(edital, at)
            if not marcos.marco_ordena_por_sorteio(
                conteudo, perfil_id=perfil_id, marco_id=marco_id
            ):
                self._do_sorteio[chave] = None
                return None
            sem_inscrito = {
                str(lista)
                for lista in recortes_sem_inscrito(
                    edital=edital,
                    conteudo=conteudo,
                    perfil_id=perfil_id,
                    marco_id=marco_id,
                    agora=at,
                )
                if lista
            }
            ampla = (
                relacao_vigente(edital=edital, perfil_id=perfil_id, marco_id=marco_id)
                if sem_inscrito
                else None
            )
            eliminadas = (
                eliminadas_antes_do_sorteio(
                    edital=edital, conteudo=conteudo, perfil_id=perfil_id, marco_id=marco_id
                )
                if sem_inscrito
                else {}
            )
            fora = [i for etapas in eliminadas.values() for ids in etapas.values() for i in ids]
            self._do_sorteio[chave] = {
                "semInscrito": sem_inscrito,
                "eliminadas": eliminadas,
                "relacaoDaAmpla": str(ampla.id) if ampla is not None else None,
                # **A terceira prova, pela relação congelada, e não pelas inscrições de hoje**: é a
                # relação que fixou o universo do sorteio, e é ela a relação definitiva pertinente.
                # Quem foi retirado da reserva está nela, e não declara mais a lista.
                "declaradasNaAmpla": {
                    str(modalidade)
                    for modalidade in ParticipanteHabilitado.objects.filter(relacao=ampla)
                    .exclude(inscricao_id__in=fora)
                    .values_list("inscricao__modality_id", flat=True)
                    .distinct()
                    if modalidade
                }
                if ampla is not None
                else set(),
            }
        return self._do_sorteio[chave]

    # --- o que é da eliminação, na Etapa que tirou a pessoa ------------------------------------

    def _eliminacao(self, edital, perfil_id, eliminados_por_etapa, at):
        """O prazo e os recursos contra a eliminação de quem está na ordem da reserva (FR-6306).

        **A janela é a que a interposição aplica ao Resultado da Etapa** (`recursos/interpor.py`):
        a do resultado vigente de cada marco que lê a Etapa, a da publicação preliminar da
        análise das inscrições, quando é desta Etapa, e a da preliminar da própria Etapa (185). Vale
        a que fecha por último, pela razão de lá — prazo que restringe direito interpreta-se a favor
        de quem recorre.

        `caladas` são as Etapas cuja eliminação ainda não foi dita a alguém (`_disse_a_todos`), com
        a resposta a se há publicação que a diga.
        """
        from django.utils import timezone

        from processo_seletivo.divulgacao.domain.publicabilidade import janela_aberta_ate
        from processo_seletivo.divulgacao.models import PublicacaoDaEtapa
        from processo_seletivo.recursos.application import selectors as recursos
        from processo_seletivo.recursos.application.interpor import prazos_da_analise
        from processo_seletivo.recursos.models import Recurso
        from processo_seletivo.resultados.domain.efeito import etapas_lidas_pelo_marco
        from processo_seletivo.resultados.models import ResultadoEtapa

        momento = at or timezone.now()
        conteudo = _conteudo(edital, at)
        marcos = [
            marco
            for perfil in conteudo.get("profiles") or []
            if str(perfil.get("id")) == str(perfil_id)
            for marco in perfil.get("classificationMilestones") or []
        ]
        etapas = {str(e.get("id")): e for e in conteudo.get("stages") or []}
        prazos, contra, caladas = [], 0, {}
        for etapa_id, eliminados in eliminados_por_etapa.items():
            for marco in marcos:
                if str(etapa_id) in etapas_lidas_pelo_marco(marco, etapas):
                    prazos.append(
                        janela_aberta_ate(
                            edital=edital, marco_id=marco.get("id"), marco=marco, at=momento
                        )
                    )
            proprios = list(
                PublicacaoDaEtapa.objects.filter(
                    edital=edital,
                    etapa_id=etapa_id,
                    natureza="PRELIMINAR",
                    linhas__inscricao_id__in=list(eliminados),
                ).values_list("recurso_ate", flat=True)
            )
            # O prazo de cada uma é o da leva dela: a de outro Perfil, publicada depois, adiava a
            # vaga com uma data que não é de ninguém desta lista.
            proprios += prazos_da_analise(
                edital,
                etapa_id,
                list(
                    ResultadoEtapa.vigentes.filter(
                        edital=edital, etapa_id=etapa_id, inscricao_id__in=list(eliminados)
                    ).values_list("id", flat=True)
                ),
            )
            prazos += proprios
            if not self._disse_a_todos(edital, etapa_id, eliminados, marcos, etapas):
                caladas[etapa_id] = _publicavel(edital, conteudo, etapas.get(str(etapa_id)) or {})
            pendentes = recursos.recursos_pendentes_da_etapa(edital=edital, etapa_id=etapa_id)
            # Só os recursos de quem está eliminado na ordem desta lista: o de outra pessoa da Etapa
            # não devolve ninguém a esta reserva.
            if pendentes:
                contra += Recurso.objects.filter(
                    pk__in=pendentes, inscricao_id__in=list(eliminados)
                ).count()
            # **O recurso decidido por reavaliar ainda não terminou**: a pessoa consta eliminada até
            # a banca avaliar de novo, e pode voltar.
            contra += sum(
                1
                for inscricao, _ in recursos.reavaliacoes_pendentes(edital, etapa_id=etapa_id)
                if conta.chave(inscricao) in {conta.chave(i) for i in eliminados}
            )
        abertos = [fecha for fecha in prazos if fecha is not None and momento <= fecha]
        return {
            "prazo_da_eliminacao_ate": max(abertos) if abertos else None,
            "recursos_da_eliminacao": contra,
            "caladas": caladas,
        }

    @staticmethod
    def _disse_a_todos(edital, etapa_id, eliminados, marcos, etapas):
        """Se cada eliminado já consta, como tal, num ato publicado — ou se o resultado de um marco
        que lê a Etapa está no ar, que é por onde o candidato também o vê.

        **A inscrição no ato, e não só o ato da Etapa** (148, D-007, revista): a análise que segue
        as chamadas publica uma leva por vez, e a segunda não estava na primeira. A preliminar que
        nega o recurso conta: ela disse o resultado, e não há prazo a esperar.

        **E com o resultado que vale agora**: a reavaliação que elimina de novo produz outro, com
        prazo próprio, e o ato antigo publicou o que ela substituiu.
        """
        from processo_seletivo.divulgacao.models import (
            DesfechoPublicadoDaEtapa,
            InscricaoNaPublicacao,
            PublicacaoResultado,
        )
        from processo_seletivo.resultados.domain.efeito import etapas_lidas_pelo_marco

        da_etapa = {
            "publicacao__edital": edital,
            "publicacao__etapa_id": etapa_id,
            "resultado__sucessor__isnull": True,
        }
        ditos = {
            conta.chave(i)
            for i in InscricaoNaPublicacao.objects.filter(
                **da_etapa,
                inscricao_id__in=list(eliminados),
                situacao=InscricaoNaPublicacao.Situacao.INDEFERIDA,
            ).values_list("inscricao_id", flat=True)
        } | {
            conta.chave(i)
            for i in DesfechoPublicadoDaEtapa.objects.filter(
                **da_etapa,
                inscricao_id__in=list(eliminados),
                resultado__consequencia__in=("ELIMINADA", "RETIRADA_DA_RESERVA"),
            ).values_list("inscricao_id", flat=True)
        }
        if {conta.chave(i) for i in eliminados} <= ditos:
            return True
        que_leem = [
            marco.get("id")
            for marco in marcos
            if str(etapa_id) in etapas_lidas_pelo_marco(marco, etapas)
        ]
        return (
            bool(que_leem)
            and PublicacaoResultado.objects.filter(edital=edital, marco_id__in=que_leem).exists()
        )


def _publicavel(edital, conteudo, etapa):
    """Se algum ato pode dizer o resultado desta Etapa: o dela mesma (185), ou o da análise das
    inscrições (148), quando a cadeia do Edital não é de outra."""
    from processo_seletivo.divulgacao.application import inscricoes
    from processo_seletivo.divulgacao.domain.inscricoes import etapas_de_analise

    if etapa.get("ownResultPublication") is True:
        return True
    alvo = str(etapa.get("id"))
    if alvo not in {str(e.get("id")) for e in etapas_de_analise(conteudo)}:
        return False
    return inscricoes.etapa_da_cadeia(inscricoes.cadeia(edital)) in (None, alvo)


def _conteudo(edital, at):
    from processo_seletivo.publicacoes.application.selectors import effective_version

    return effective_version(edital_id=edital.id, at=at).content or {}


def _marco_publicado(edital, perfil_id, marco_id, at):
    for perfil in _conteudo(edital, at).get("profiles") or []:
        if str(perfil.get("id")) != str(perfil_id):
            continue
        for marco in perfil.get("classificationMilestones") or []:
            if str(marco.get("id")) == str(marco_id):
                return marco
    return {}


def _chamadas_em_curso(edital, perfil_id, marco_id, lista_id, *, at=None):
    """As pessoas da lista chamadas para a vaga e sem desfecho — `([{rotulo, ate}], [inscrição])`.

    **Uma consulta para o recorte**, com os desfechos e as sucessoras em `prefetch`, e uma para os
    nomes. A sucedida foi corrigida, e só a vigente responde pela vaga.
    """
    from processo_seletivo.convocacao.application import selectors as conducao
    from processo_seletivo.interface import quadro_da_convocacao as quadro

    abertas = [
        c
        for c in conducao.vigentes(
            conducao.convocacoes_do_recorte(
                edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
            )
        )
        if conducao.desfecho_de(c) is None
    ]
    if not abertas:
        return [], []
    agora = at or timezone.now()
    identidades = conducao.identidades_de({c.inscricao_id for c in abertas})
    chamadas = [
        {
            "rotulo": " — ".join(
                parte
                for parte in (
                    (identidades.get(c.inscricao_id) or {}).get("protocolo"),
                    (identidades.get(c.inscricao_id) or {}).get("nome"),
                )
                if parte
            ),
            "ate": c.vencimento,
            "prazo": quadro.PRAZO_DA_CHAMADA.get(
                conducao.estado_de(c, agora=agora), conta.CORRENDO
            ),
        }
        for c in abertas
    ]
    return chamadas, [c.inscricao_id for c in abertas]


# --- A situação de cada recorte ------------------------------------------------------------------


def situacao_do_recorte(
    *, edital, perfil_id, marco_id, lista_id, rotulo="", at=None, composicao=None, fatos=None
):
    """A leitura da vaga do recorte e a frase de UX-600, ou `None` onde a tela não diz nada novo.

    `fatos`, um dicionário, recebe quem ocupa e quem não, já lidos aqui (277): a tela da ocupação
    os diz também onde esta frase não tem o que acrescentar.

    **Quatro casos ganham frase** (155, FR-6301): a reversão por esgotamento (a destinação), o
    Edital silente (FR-6321), a linha geral sem quem a ocupe (D-014) e a reversão por saldo que a
    apuração ainda não aplicou — esta, sem ato nenhum: a frase diz a regra e o próximo passo.
    """
    from processo_seletivo.interface import quadro_da_convocacao as quadro
    from processo_seletivo.ocupacao.application.destinacao import leitura_da_vaga

    leitura = leitura_da_vaga(
        edital=edital,
        perfil_id=perfil_id,
        marco_id=marco_id,
        lista_id=lista_id,
        fatos_externos=composicao if composicao is not None else Composicao(at=at),
        at=at,
    )
    if fatos is not None:
        fatos.update(leitura.get("fatos") or {}, declaradas=leitura["declaradas"])
    declaracao = leitura["declaracao"]
    ausencia = leitura.get("ausencia")
    if ausencia and not ausencia["comprovada"]:
        # **O que falta, dito como o que é** (155, FR-6333): a relação não congelada não é lista
        # vazia, e nenhum ato é oferecido.
        return {
            **leitura["situacao"],
            "frase": ausencia["frase"],
            "impedimentos": [],
            "declarada": leitura["frase"],
            "quadro": "",
            "ato": "",
            "disponivel": False,
            "destinacao": False,
            "naoPreenchida": False,
            "silente": False,
            "reversao": False,
            "movimentos": [],
            "naoPreenchidas": [],
        }
    situacao = leitura["situacao"]
    frase = frase_da_situacao(leitura, rotulo)
    if not frase:
        return None
    estado = situacao["estado"]
    destina = declaracao == nomes.REVERSAO_POR_ESGOTAMENTO and lista_id is not None
    reversao = estado == conta.REVERSAO_PELA_APURACAO
    return {
        **situacao,
        "frase": frase,
        "impedimentos": [
            {"codigo": i.codigo, "frase": _com_data(i), "ate": i.ate}
            for i in situacao["impedimentos"]
        ],
        "declarada": leitura["frase"],
        # Onde a frase só diz quantas, o quadro diz quem (216, FR-12154).
        "quadro": quadro.url_das_sem_desfecho(edital, marco_id, lista_id)
        if any(i.codigo == conta.CHAMADA_EM_CURSO for i in situacao["impedimentos"])
        else "",
        # **O ato que a vaga pede, pelo nome da tela** (UX-602): um ato por caminho, e nenhum onde
        # a reversão ainda é da apuração.
        "ato": "" if reversao else (DESTINAR if destina else DECLARAR),
        "disponivel": estado in (conta.DESTINACAO_DISPONIVEL, conta.NAO_PREENCHIDA_DISPONIVEL),
        "destinacao": estado == conta.DESTINACAO_DISPONIVEL,
        "naoPreenchida": estado == conta.NAO_PREENCHIDA_DISPONIVEL,
        # O Edital silente, na reserva (FR-6321): a frase e os dois caminhos.
        "silente": declaracao is None and lista_id is not None,
        "reversao": reversao,
        "movimentos": _com_as_dependentes(
            _movimentos_da_reserva(leitura["movimentos"], lista_id),
            chave="desfazivel",
            dependentes=lambda registro: chamadas_dependentes(
                edital=edital,
                perfil_id=perfil_id,
                marco_id=marco_id,
                lista_id=None,
                movimento_id=registro.id,
                at=at,
            ),
        ),
        "naoPreenchidas": _com_as_dependentes(
            leitura["naoPreenchidas"],
            chave="restante",
            dependentes=lambda registro: chamadas_dependentes(
                edital=edital,
                perfil_id=perfil_id,
                marco_id=marco_id,
                lista_id=lista_id,
                nao_preenchida_id=registro.id,
                at=at,
            ),
        ),
    }


def _com_as_dependentes(itens, *, chave, dependentes):
    """Cada ato ainda desfazível com as chamadas que dependem dele (155, FR-6335).

    **A tela mostra o impedimento, e não a ação que terminaria numa recusa.** A primeira versão
    deixava o botão "Desfazer" visível com chamada dependente, para que a recusa ficasse registrada;
    o usuário recusou esse desenho em 12/11/2026: ação disponível só para provocar recusa é ação
    que a tela oferece e o comando nega (FR-6302). O comando continua recusando e registrando o
    pedido enviado direto — a garantia é dele, e não da tela.

    Só se pergunta pelo ato que ainda se desfaz: o custo é de uma leitura por ato desfazível, e não
    por ato do recorte.
    """
    return [
        {**item, "dependentes": dependentes(item["registro"]) if item.get(chave) else []}
        for item in itens
    ]


def _movimentos_da_reserva(movimentos, lista_id):
    """As destinações da reserva e os desfazimentos delas, cada uma dizendo se ainda se desfaz.

    **Só a destinação por ato próprio se desfaz aqui** (R-005): o movimento que a apuração gravava
    antes da `155` conta como feita (FR-6316), e o desfazimento é a linha que cita a destinação.
    """
    if lista_id is None:
        return []
    desfeitos = {m.desfaz_id for m in movimentos if m.desfaz_id}
    lista = str(lista_id)
    return [
        {
            "registro": m,
            "desfazivel": m.especie == nomes.MOVIMENTO_REVERSAO
            and m.edital_id is not None
            and m.id not in desfeitos,
        }
        for m in movimentos
        if (m.especie == nomes.MOVIMENTO_REVERSAO and str(m.origem_lista_id or "") == lista)
        or (m.especie == nomes.MOVIMENTO_DESFAZIMENTO and str(m.destino_lista_id or "") == lista)
    ]


#: Os atos da vaga sem quem a ocupe, com as palavras que o Centro e a ocupação dizem.
DESTINAR = "Destinar à ampla concorrência"
DECLARAR = "Declarar a vaga não preenchida"
#: A frase da FR-6321, literal: o Edital que não diz o que acontece com a vaga da reserva.
EDITAL_SILENTE = "Este Edital não declara o que acontece com a vaga reservada não preenchida."
#: Por saldo, a apuração cede a quantidade não preenchida sempre que é emitida: a vaga a ocupar que
#: sobra é a de uma apuração que ainda não foi sucedida, e o próximo passo é emiti-la.
REVERSAO_POR_SALDO = (
    "A reversão declarada é aplicada pela apuração desta lista, que cede à ampla concorrência a "
    "quantidade não preenchida: o próximo passo é emitir a apuração seguinte desta lista."
)
#: A lista de sorteio em que ninguém concorreu, sob a reversão por saldo.
SALDO_SEM_APURACAO = (
    "O GPS ainda não leva esta vaga à ampla concorrência: a reversão da quantidade não preenchida "
    "é aplicada pela apuração, e a lista em que ninguém concorre não tem apuração."
)


def chamadas_dependentes(**pergunta):
    """O *callable* que os desfazimentos recebem: a conta é da condução (`dependentes.py`)."""
    from processo_seletivo.convocacao.application import dependentes

    return dependentes.chamadas_dependentes(**pergunta)


def anotar_recortes(*, edital, perfil_id, marco_id, recortes, at=None):
    """A situação da vaga em cada recorte da ocupação, com uma composição para o marco inteiro.

    `recorte["vaga"]` fica `None` onde a tela não diz nada novo. Só o recorte apurado pergunta: sem
    apuração não há vaga a ocupar afirmada, e a leitura custaria consultas para dizer nada. A linha
    geral pergunta também (155, D-014): a ampla sem ninguém que ainda possa ocupá-la admite a
    declaração de não preenchida.
    """
    composicao = Composicao(at=at)
    for recorte in recortes:
        recorte["fatos"] = {}
        recorte["vaga"] = (
            situacao_do_recorte(
                edital=edital,
                perfil_id=perfil_id,
                marco_id=marco_id,
                lista_id=recorte.get("listaId"),
                rotulo=recorte.get("rotulo") or "",
                at=at,
                composicao=composicao,
                fatos=recorte["fatos"],
            )
            if recorte.get("apuracao") is not None
            # **A lista de sorteio sem relação pergunta também** (155, R-007): sem apuração, a
            # vaga dela é lida pela relação da ampla — ou dita "relação não congelada".
            or composicao.ausencia_de_concorrente(
                edital=edital,
                perfil_id=perfil_id,
                marco_id=marco_id,
                lista_id=recorte.get("listaId"),
                at=at,
            )
            is not None
            else None
        )
    return recortes


def rotulo_do_recorte(conteudo, perfil_id, lista_id):
    """O nome da lista como a ocupação o diz — o da derivação de `editais/domain/recortes.py`."""
    from processo_seletivo.editais.domain.recortes import recortes_do_perfil

    alvo = str(lista_id) if lista_id else None
    return next(
        (
            rotulo
            for identificador, rotulo in recortes_do_perfil(conteudo, perfil_id=perfil_id)
            if (str(identificador) if identificador else None) == alvo
        ),
        "",
    )


def frase_da_situacao(leitura, rotulo):
    """A frase de UX-600: a lista, a quantidade e o que o Edital declara, em palavras.

    Sem código de espécie nem identificador. Vazia onde nada há a dizer — a reserva que ainda tem
    quem a ocupe segue o caminho da fila, e a tela já o diz.
    """
    situacao = leitura["situacao"]
    # **"da lista «PPP»", e não "da PPP"** (155, UX-600): o rótulo é o nome publicado da
    # Modalidade, e "1 vaga da Pessoas pretas, pardas e indígenas" não concorda.
    lista = f"lista «{rotulo}»" if rotulo else "lista"
    reservada = leitura.get("listaId") is not None
    declaracao = leitura["declaracao"]
    estado = situacao["estado"]
    destina = declaracao == nomes.REVERSAO_POR_ESGOTAMENTO and reservada
    silente = declaracao is None and reservada
    if destina or estado == conta.REVERSAO_PELA_APURACAO:
        declara = f" O Edital declara: «{leitura['frase']}»" if leitura["frase"] else ""
    elif silente:
        declara = f" {EDITAL_SILENTE}"
    else:
        declara = ""
    saldo = leitura["saldo"] or 0
    motivos = "; ".join(_com_data(i) for i in situacao["impedimentos"])
    sem_relacao = bool((leitura.get("ausencia") or {}).get("comprovada"))
    if estado in (conta.DESTINACAO_DISPONIVEL, conta.NAO_PREENCHIDA_DISPONIVEL):
        quantidade = situacao["quantidade"]
        porque = (
            # A lista de sorteio sem relação não tem ordem (155, R-007): a prova é a relação.
            "ninguém concorre por esta lista, como a relação da ampla concorrência congelada "
            "comprova."
            if sem_relacao
            else f"ninguém mais na ordem desta lista pode ocupá-la{'s' if quantidade != 1 else ''}."
        )
        return (
            f"{_vagas(quantidade)} da {lista} sem quem a{'s' if quantidade != 1 else ''} ocupe: "
            + porque
            + declara
        )
    if estado == conta.REVERSAO_PELA_APURACAO:
        # **A vaga não sai, e a frase diz por quê** (155, FR-6303): o impedimento, quando há, e a
        # regra da reversão que o Edital declara, com o próximo passo — sem botão.
        situacao_da_vaga = (
            f"{_vagas(saldo)} da {lista} a ocupar, e ainda não se sabe se "
            + ("ela fica" if saldo == 1 else "elas ficam")
            + f" sem quem a{'s' if saldo != 1 else ''} ocupe: {motivos}."
            if motivos
            else f"{_vagas(saldo)} da {lista} a ocupar, e ninguém mais na ordem desta lista pode "
            + ("ocupá-la." if saldo == 1 else "ocupá-las.")
        )
        if sem_relacao:
            # A apuração que aplicaria a reversão por saldo nunca existirá nesta lista: mandar
            # emiti-la seria mandar a uma recusa. O ato próprio espera a decisão sobre o saldo.
            return (
                f"{_vagas(saldo)} da {lista} a ocupar, e ninguém concorre por ela.{declara}. "
                f"{SALDO_SEM_APURACAO}"
            )
        return f"{situacao_da_vaga}{declara}. {REVERSAO_POR_SALDO}"
    if estado == conta.IMPEDIDA:
        ato = (
            "a destinação à ampla concorrência"
            if destina
            else "a declaração de vaga não preenchida"
        )
        return f"{_vagas(saldo)} da {lista} a ocupar, e {ato} ainda não cabe: {motivos}." + declara
    if estado == conta.SEM_VAGA_A_DESTINAR and not saldo:
        partes = []
        if leitura["destinadas"]:
            # **O movimento antigo conta como destinação feita** (US1.5, FR-6316): a tela o cita,
            # e nenhum ato a destina de novo.
            partes.append(
                f"{_vagas(leitura['destinadas'])} da {lista} já "
                + ("foi destinada" if leitura["destinadas"] == 1 else "foram destinadas")
                + " à ampla concorrência."
            )
        if leitura.get("declaradas"):
            # **Declarada, a vaga aparece como "não preenchida"** (FR-6326), e não como zero.
            partes.append(
                f"{_vagas(leitura['declaradas'])} da {lista} "
                + ("declarada" if leitura["declaradas"] == 1 else "declaradas")
                + " não preenchida"
                + ("" if leitura["declaradas"] == 1 else "s")
                + "."
            )
        return " ".join(partes)
    return ""


def _vagas(quantidade):
    return f"{quantidade} vaga" if quantidade == 1 else f"{quantidade} vagas"


def _com_data(impedimento):
    from processo_seletivo.shared.tempo import ZONA

    if impedimento.ate is None:
        return impedimento.frase
    return (
        f"{impedimento.frase}, até {impedimento.ate.astimezone(ZONA).strftime('%d/%m/%Y às %Hh%M')}"
    )


__all__ = [
    "DECLARAR",
    "DESTINAR",
    "EDITAL_SILENTE",
    "REVERSAO_POR_SALDO",
    "Composicao",
    "anotar_recortes",
    "chamadas_dependentes",
    "frase_da_situacao",
    "rotulo_do_recorte",
    "situacao_do_recorte",
]
