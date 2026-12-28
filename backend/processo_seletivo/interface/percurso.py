"""O percurso de uma inscrição, do envio à convocação: onde ela está, e por quê (230).

**Nada aqui decide nem recalcula.** Cada passo lê o ato ou o registro que já existe, pelas mesmas
funções das páginas dele: o resultado da Etapa, a ordem emitida e a explicação dela (228), a faixa
definida, a ocupação apurada e a convocação. O que a página acrescenta é a ordem dos fatos e a frase
do alto, que responde "onde esta pessoa está agora".

**A pergunta é por uma pessoa, e a resposta é só dela.** Os outros aparecem no nome de quem está à
frente, que a linha da classificação já diz; CPF, nascimento e a comparação entre empatados, não.
"""

from django.db.models import Exists, OuterRef, Q
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.classificacao.application import explicacao
from processo_seletivo.classificacao.application.corte import geracao_vigente
from processo_seletivo.classificacao.application.selectors import ato_vigente, estado_do_marco
from processo_seletivo.classificacao.domain import faixa as faixa_do_corte
from processo_seletivo.classificacao.models import Corte, ItemDoCorte, PosicaoNaOrdem
from processo_seletivo.convocacao.application import selectors as convocacao_selectors
from processo_seletivo.convocacao.domain import nomes as nomes_da_convocacao
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.editais.domain import alcance as alcance_da_etapa
from processo_seletivo.editais.domain import marcos as marcos_do_edital
from processo_seletivo.editais.domain.recortes import recortes_do_perfil
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.interface import porque_da_ordem
from processo_seletivo.interface.templatetags.interface_extras import pontuacao
from processo_seletivo.ocupacao.application.selectors import apuracao_vigente
from processo_seletivo.ocupacao.domain.apuracao import (
    EmpateNaFronteiraDoAlvo,
    chave_da_inscricao,
)
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.resultados.models import ResultadoEtapa
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.sorteios.models import ParticipanteHabilitado

SEGUE, PAROU, ESPERA, INFORMA = "segue", "parou", "espera", "informa"
AMPLA = "Ampla concorrência"

_DA_FAIXA = {
    explicacao.FORA: (PAROU, "Fora da faixa que leva à Etapa {}."),
    explicacao.SEM_ITEM: (
        PAROU,
        "A faixa que leva à Etapa {} foi definida sem esta inscrição, que não estava na ordem "
        "naquele momento.",
    ),
    explicacao.ESPERA: (ESPERA, "À espera da faixa que leva à Etapa {}, ainda não definida."),
}


def montar(edital, inscricao):
    """`{"resumo", "passos", "perfil", "modalidade"}` da inscrição enviada."""
    conteudo = effective_version(edital_id=edital.id).content
    perfil = next(
        (
            item
            for item in conteudo.get("profiles") or []
            if str(item.get("id")) == str(inscricao.profile_id)
        ),
        None,
    )
    if perfil is None:
        # A Retificação não remove Perfil com inscrição; a página responde mesmo assim.
        return {"resumo": "O Perfil desta inscrição não está mais no Edital.", "passos": []}
    lido = _Leitura(edital, inscricao, conteudo, perfil)
    passos = lido.passos()
    return {
        "resumo": lido.resumo(),
        "passos": passos,
        "perfil": perfil.get("name") or "",
        "modalidade": lido.modalidade,
    }


class _Leitura:
    def __init__(self, edital, inscricao, conteudo, perfil):
        self.edital, self.inscricao, self.conteudo, self.perfil = (
            edital,
            inscricao,
            conteudo,
            perfil,
        )
        self.perfil_id = perfil["id"]
        self.chave = chave_da_inscricao(inscricao.id)
        self.etapas = {
            str(item["id"]): item
            for item in sorted(conteudo.get("stages") or [], key=lambda e: e.get("order") or 0)
        }
        self.modalidade = next(
            (
                item.get("name") or ""
                for item in perfil.get("competitionModalities") or []
                if str(item.get("id")) == str(inscricao.modality_id)
            ),
            "",
        )
        # A ampla é de todos; a reservada, só a que a pessoa declarou.
        self.listas = [
            (lista, AMPLA if lista is None else rotulo)
            for lista, rotulo in recortes_do_perfil(conteudo, perfil_id=self.perfil_id)
            if lista is None or lista == str(inscricao.modality_id)
        ]
        self.resultados = {
            str(item.etapa_id): item
            for item in ResultadoEtapa.vigentes.filter(inscricao=inscricao).select_related(
                "resultado_anterior"
            )
        }
        da_inscricao = {inscricao.id: {"modality_id": inscricao.modality_id}}
        self.faixas = explicacao.fora_da_faixa(
            edital,
            self.perfil_id,
            da_inscricao,
            self.etapas,
            {inscricao.id: {k: r.consequencia for k, r in self.resultados.items()}},
            None,
            conteudo=conteudo,
        ).get(inscricao.id, {})
        self.sem_efeito = bool(explicacao.sem_efeito_pelo_cpf(edital, da_inscricao, None))
        # O que a frase do alto escolhe, do mais adiantado para o mais atrasado, e as esperas, com a
        # ordem de cada uma: só conta a que vem depois do último fato.
        self.onde, self.esperas, self.ultimo_fato = {}, [], 0
        # A ordem da Etapa em que o percurso terminou, ou `None`.
        self.parou_em = None
        # Quando a eliminação foi consolidada, e a última convocação: a mais nova é a que vale.
        self.eliminada_em, self.ultima_convocacao = None, None
        self.saida_da_reserva = next(
            (
                item
                for item in self.resultados.values()
                if item.consequencia == ResultadoEtapa.Consequencia.RETIRADA_DA_RESERVA
            ),
            None,
        )

    # --- a montagem ---------------------------------------------------------------------------

    def passos(self):
        etapas = [(ordem, passo) for ordem, passo in self._das_etapas()]
        marcos = [
            (self._ordem_do_marco(marco) + 0.5, self._do_marco(marco))
            for marco in self.perfil.get("classificationMilestones") or []
        ]
        passos = [passo for _, passo in sorted(etapas + marcos, key=lambda par: par[0])]
        return [self._do_envio(), *passos, *self._das_convocacoes()]

    def resumo(self):
        if self.inscricao.status == Inscricao.Status.CANCELADA:
            return "Inscrição cancelada por quem se inscreveu."
        if self.sem_efeito:
            return f"{explicacao.SEM_EFEITO}."
        if frase := self._da_convocacao():
            return frase
        for chave in ("parou", "vaga", "fila"):
            if chave in self.onde:
                return self.onde[chave]
        adiante = [frase for ordem, frase in sorted(self.esperas) if ordem > self.ultimo_fato]
        if adiante:
            return adiante[0]
        return self.onde.get("ordem") or "Inscrição enviada, sem resultado em nenhuma Etapa ainda."

    def _da_convocacao(self):
        """A convocação, se ela ainda é o fato mais adiantado; `""` quando não é.

        **Um resultado posterior à resposta tira a vaga** (164, FR-7014, emendada): quem aceitou e
        depois foi eliminado, ou saiu da reserva por que foi chamado, não está mais "com aceite". E
        a chamada que terminou sem vaga não diz onde a pessoa está: ela pode esperar noutra fila.
        """
        ultima = self.ultima_convocacao
        if ultima is None:
            return ""
        if self.eliminada_em is not None and self.eliminada_em > ultima["em"]:
            return ""
        saiu = self.saida_da_reserva
        if saiu is not None and ultima["reservada"] and saiu.consolidado_em > ultima["em"]:
            onde = self.onde.get("vaga") or self.onde.get("fila") or "Segue na ampla."
            return f"Saiu da reserva depois da convocação por ela. {onde}"
        if ultima["sem_vaga"]:
            onde = self.onde.get("vaga") or self.onde.get("fila") or ""
            return f"{ultima['frase']} {onde}".strip()
        return ultima["frase"]

    def _do_envio(self):
        return {
            "nome": "Inscrição enviada",
            "situacao": SEGUE,
            "selo": _dia(self.inscricao.submitted_at),
            "textos": [],
            "listas": [],
        }

    # --- as Etapas ----------------------------------------------------------------------------

    def _das_etapas(self):
        for identidade, etapa in self.etapas.items():
            alcancadas = alcance_da_etapa.modalidades_alcancadas(self.conteudo, etapa)
            if alcancadas is not None and str(self.inscricao.modality_id) not in alcancadas:
                continue
            ordem, nome = etapa.get("order") or 0, etapa.get("name") or ""
            resultado = self.resultados.get(identidade)
            passo = {"nome": nome, "textos": [], "listas": []}
            if resultado is not None:
                self._com_o_resultado(passo, etapa, resultado)
                self.ultimo_fato = max(self.ultimo_fato, ordem)
                if passo["situacao"] == PAROU:
                    self.parou_em = ordem if self.parou_em is None else self.parou_em
            elif self.parou_em is not None:
                passo.update(situacao=INFORMA, selo="Não chegou")
            elif identidade in self.faixas:
                situacao, frase = _DA_FAIXA[self.faixas[identidade]]
                frase = frase.format(nome)
                if situacao == PAROU:
                    passo.update(selo="Fora da faixa")
                    self.parou_em = ordem
                    self.onde.setdefault("parou", frase)
                else:
                    passo.update(selo="À espera")
                    self.esperas.append((ordem, frase))
                passo.update(situacao=situacao, textos=[frase])
            else:
                passo.update(situacao=ESPERA, selo="Sem resultado")
                self.esperas.append((ordem, f"À espera do resultado da Etapa {nome}."))
            yield ordem, passo

    def _com_o_resultado(self, passo, etapa, resultado):
        consequencias = ResultadoEtapa.Consequencia
        nome = etapa.get("name") or ""
        if resultado.pontuacao is not None:
            minima = etapa.get("minimumScore")
            texto = f"Nota {pontuacao(resultado.pontuacao)}"
            if etapa.get("eliminatory") and minima is not None:
                texto += f", mínima {pontuacao(minima)}"
            passo["textos"].append(f"{texto}.")
        if resultado.origem == ResultadoEtapa.Origem.RECURSO:
            anterior = resultado.resultado_anterior
            de = (
                f" A nota era {pontuacao(anterior.pontuacao)}."
                if anterior is not None and anterior.pontuacao is not None
                else ""
            )
            passo["textos"].append(f"Resultado fixado em recurso.{de}")
        if resultado.consequencia == consequencias.ELIMINADA:
            passo.update(situacao=PAROU, selo="Eliminação")
            if resultado.motivo:
                passo["textos"].append(f"Motivo: {resultado.motivo}")
            self.onde["parou"] = f"Eliminação na Etapa {nome}."
            self.eliminada_em = resultado.consolidado_em
        elif resultado.consequencia == consequencias.RETIRADA_DA_RESERVA:
            passo.update(situacao=INFORMA, selo="Saiu da reserva")
            passo["textos"].append("Deixou de concorrer pela reserva, e segue na ampla.")
        else:
            passo.update(situacao=SEGUE, selo="Segue")

    # --- a classificação, a faixa e a vaga ----------------------------------------------------

    def _ordem_do_marco(self, marco):
        return max(
            (
                (self.etapas.get(str(item)) or {}).get("order") or 0
                for item in marco.get("stages") or []
            ),
            default=0,
        )

    def _do_marco(self, marco):
        nome = marco.get("name") or ""
        sorteia = marcos_do_edital.marco_ordena_por_sorteio(
            self.conteudo, perfil_id=self.perfil_id, marco_id=marco["id"]
        )
        listas = [self._da_lista(marco, lista, rotulo, sorteia) for lista, rotulo in self.listas]
        # A nota é do marco, e não da lista: a conta dela aparece uma vez.
        contas = [item["porque"] for item in listas if item["porque"] and item["porque"]["conta"]]
        for repetida in contas[1:]:
            repetida["conta"] = None
        situacoes = {item["situacao"] for item in listas}
        # Basta uma lista em que ela segue: quem está fora da ampla pode seguir pela reserva.
        situacao = next(s for s in (SEGUE, ESPERA, INFORMA, PAROU) if s in situacoes)
        if any(item["posicao"] for item in listas):
            self.ultimo_fato = max(self.ultimo_fato, self._ordem_do_marco(marco) + 0.5)
        elif situacao == ESPERA:
            self.esperas.append(
                (
                    self._ordem_do_marco(marco) + 0.5,
                    f"O sorteio de “{nome}” ainda não aconteceu."
                    if sorteia
                    else f"A classificação “{nome}” ainda não saiu.",
                )
            )
        if situacao == PAROU:
            self.onde.setdefault(
                "parou",
                f"Fora da faixa em {nome}."
                if any(item["faixa"] is False for item in listas)
                else f"Sem posição em {nome}.",
            )
        else:
            self._cruzar(nome, marco, listas)
        return {
            "nome": nome,
            "situacao": situacao,
            "selo": {
                SEGUE: "Na faixa",
                ESPERA: "À espera",
                INFORMA: "Com posição",
                PAROU: "Não segue",
            }[situacao],
            "textos": self._textos_do_cruzamento(listas),
            "listas": listas,
        }

    def _da_lista(self, marco, lista, rotulo, sorteia):
        lido = {
            "rotulo": rotulo,
            "situacao": INFORMA,
            "textos": [],
            "porque": None,
            "faixa": None,
            "saiu": False,
            "url": _url("interface:ordenacao", self.edital, marco, lista),
            "posicao": None,
        }
        ato = ato_vigente(edital=self.edital, marco_id=marco["id"], lista_id=lista)
        if ato is None:
            # Quem parou antes não espera a lista: não terá posição nela quando sair.
            fim = self._fim_nesta_lista(marco, lista)
            if fim:
                lido.update(situacao=PAROU)
                lido["textos"].append(fim)
                return lido
            lido.update(situacao=ESPERA)
            lido["textos"].append(
                "O sorteio desta lista ainda não aconteceu."
                if sorteia
                else "Lista ainda não classificada."
            )
            return lido
        lido["url"] = reverse(
            "interface:ato-de-ordenacao", args=[self.edital.id, marco["id"], ato.id]
        )
        posicao = PosicaoNaOrdem.objects.filter(ato=ato, inscricao=self.inscricao).first()
        if posicao is None:
            lido.update(situacao=PAROU)
            lido["textos"].append(self._por_que_nao_esta(ato, marco, lista, sorteia))
        elif posicao.posicao is None:
            # Sem consequência é quem espera resultado; definida a faixa, já não há o que esperar.
            espera = not posicao.consequencia and not self._faixa_em_vigor(marco, lista)
            lido.update(situacao=ESPERA if espera else PAROU)
            lido["textos"].append(f"Sem posição: {posicao.motivo}")
        else:
            lido["posicao"] = posicao.posicao
            self._com_a_posicao(lido, marco, lista, ato, posicao, sorteia)
        if not sorteia and self._desatualizada(marco, lista):
            lido["textos"].append(
                "Esta classificação está desatualizada: algo mudou depois dela, e ela precisa ser "
                "refeita."
            )
        return lido

    def _fim_nesta_lista(self, marco, lista):
        ordem = self._ordem_do_marco(marco)
        if self.parou_em is not None and self.parou_em <= ordem:
            return "Não terá posição nesta lista."
        saiu = any(
            resultado.consequencia == ResultadoEtapa.Consequencia.RETIRADA_DA_RESERVA
            and ((self.etapas.get(etapa) or {}).get("order") or 0) <= ordem
            for etapa, resultado in self.resultados.items()
        )
        return "Deixou de concorrer por esta lista." if saiu and lista is not None else ""

    def _faixa_em_vigor(self, marco, lista):
        """A geração que ninguém sucedeu, ainda que tenha lido uma classificação anterior: ela
        produz efeito até a sucessora."""
        return geracao_vigente(
            edital=self.edital, perfil_id=self.perfil_id, marco_id=marco["id"], lista_id=lista
        )

    def _com_a_posicao(self, lido, marco, lista, ato, posicao, sorteia):
        nota = (
            f", com {pontuacao(posicao.pontuacao_combinada)}"
            if posicao.pontuacao_combinada is not None
            else ""
        )
        if sorteia:
            numero = (
                ParticipanteHabilitado.objects.filter(
                    relacao__sorteios__ato=ato, inscricao=self.inscricao
                )
                .values_list("numero_publico", flat=True)
                .first()
            )
            do_numero = f", com o número {numero} da relação" if numero else ""
            lido["textos"].append(f"{posicao.posicao}º no sorteio{do_numero}.")
        else:
            lido["textos"].append(f"{posicao.posicao}º{nota}.")
            lido["porque"] = self._porque(ato)
        regra = faixa_do_corte.normalizar(marco.get("cutRule"))
        geracao = self._faixa_em_vigor(marco, lista)
        if regra and not geracao:
            lido.update(situacao=ESPERA)
            lido["textos"].append("Até onde vai a faixa ainda não foi definido.")
        elif geracao:
            dentro = ItemDoCorte.objects.filter(
                corte__in=geracao,
                inscricao=self.inscricao,
                consequencia=ItemDoCorte.Consequencia.PROGREDIU,
            ).exists()
            ate = max((item.ultima_posicao or 0 for item in geracao), default=0)
            lido.update(situacao=SEGUE if dentro else PAROU, faixa=dentro)
            lido["textos"].append(
                f"{'Dentro' if dentro else 'Fora'} da faixa, que vai até o {ate}º lugar."
                if ate
                else "A faixa desta lista não alcançou ninguém."
            )
            if geracao[0].ato_id != ato.id:
                lido["textos"].append(
                    "Esta faixa vale até ser refeita: ela leu a classificação anterior."
                )
            saida = self.saida_da_reserva
            if dentro and lista is not None and saida is not None:
                etapa = (self.etapas.get(str(saida.etapa_id)) or {}).get("name") or ""
                lido.update(situacao=PAROU, faixa=None, saiu=True)
                lido["textos"].append(f"Deixou de concorrer por esta lista na Etapa {etapa}.")

    def _porque(self, ato):
        """A mesma frase e a mesma conta da página do ato (228), sem a tabela dos empatados."""
        explicada = explicacao.do_ato(ato)
        if explicada is None:
            return None
        linha = next(
            item for item in explicada["linhas"] if str(item["inscricao_id"]) == self.chave
        )
        lidos = porque_da_ordem.porques(
            explicada,
            [linha],
            porque_da_ordem.textos_dos_criterios(
                ato.versao.content, perfil_id=ato.perfil_id, marco_id=ato.marco_id
            ),
            {
                str(identidade): nome
                for identidade, nome in PosicaoNaOrdem.objects.filter(ato=ato).values_list(
                    "inscricao_id", "inscricao__nome"
                )
            },
            ato.versao.content,
        )
        return {**lidos[self.chave], "comparacao": None}

    def _por_que_nao_esta(self, ato, marco, lista, sorteia):
        if sorteia:
            return "Não estava na relação de quem participou do sorteio."
        for motivo, pessoas in explicacao.quem_nao_chegou(
            edital=self.edital,
            conteudo=ato.versao.content,
            perfil_id=self.perfil_id,
            marco=marco,
            lista_id=lista,
            participantes={str(item) for item in ato.universo.get("participants") or []},
            em=ato.emitido_em,
        ):
            if any(str(pessoa["id"]) == self.chave for pessoa in pessoas):
                return f"{motivo}."
        return "Não estava entre as inscrições desta classificação."

    def _desatualizada(self, marco, lista):
        try:
            return estado_do_marco(edital=self.edital, marco_id=marco["id"], lista_id=lista)[
                "obsoleto"
            ]
        except DomainError:
            return False

    def _textos_do_cruzamento(self, listas):
        """Por qual lista ela segue, quando as duas não dizem o mesmo (FR-13204)."""
        if len(listas) < 2:
            return []
        ampla, reserva = listas[0], listas[1]
        if ampla["faixa"] and reserva["faixa"]:
            return ["Está na faixa das duas listas, e ocupa no máximo uma vaga."]
        if ampla["faixa"] is False and reserva["faixa"]:
            return [f"Fora da faixa da ampla, segue pela lista {reserva['rotulo']}."]
        if ampla["faixa"] and (reserva["faixa"] is False or reserva["saiu"]):
            return ["Segue pela ampla concorrência."]
        return []

    def _cruzar(self, nome, marco, listas):
        """A vaga, por lista, pela apuração vigente — ou o que ainda falta para haver uma."""
        ocupa_pela_ampla, sem_apuracao, filas = False, [], []
        for (lista, _), lido in zip(self.listas, listas, strict=True):
            if lido["posicao"] is None or lido["saiu"]:
                continue
            apuracao = apuracao_vigente(
                edital=self.edital,
                perfil_id=self.perfil_id,
                marco_id=marco["id"],
                lista_id=lista,
            )
            if apuracao is None:
                sem_apuracao.append(lido)
                continue
            if ocupa_pela_ampla:
                lido["textos"].append(
                    "Já ocupa vaga pela ampla, e por isso não conta nas vagas desta lista."
                )
                continue
            try:
                contexto = convocacao_selectors.contexto_do_recorte(
                    edital=self.edital,
                    perfil_id=self.perfil_id,
                    marco_id=marco["id"],
                    lista_id=lista,
                )
            except EmpateNaFronteiraDoAlvo:
                lido["textos"].append("Um empate na última vaga impede dizer quem a ocupa.")
                continue
            if self.chave in contexto["ocupando"]:
                lido["textos"].append("Ocupa vaga por esta lista.")
                self.onde["vaga"] = f"Ocupa vaga pela lista {lido['rotulo']}."
                ocupa_pela_ampla = lista is None
            elif self.chave in {chave_da_inscricao(item) for item in contexto["fila"]}:
                lido["textos"].append("Não ocupa vaga, e espera na fila desta lista.")
                filas.append(lido["rotulo"])
        if filas:
            self.onde["fila"] = f"Espera na fila, {_pelas_listas(filas)}."
        na_faixa = [lido["rotulo"] for lido in sem_apuracao if lido["faixa"]]
        if na_faixa:
            self.onde["ordem"] = (
                f"Na faixa em {nome}, {_pelas_listas(na_faixa)}. As vagas ainda não foram apuradas."
            )
        elif sem_apuracao:
            self.onde["ordem"] = (
                f"Em {nome}: "
                + "; ".join(
                    f"{lido['posicao']}º na lista {lido['rotulo']}" for lido in sem_apuracao
                )
                + "."
            )

    # --- a convocação -------------------------------------------------------------------------

    def _das_convocacoes(self):
        rotulos = dict(self.listas)
        todas = (
            Convocacao.objects.filter(edital=self.edital, inscricao=self.inscricao)
            .prefetch_related("desfechos", "comunicacoes", "sucessoras")
            .order_by("criado_em", "id")
        )
        for convocacao in convocacao_selectors.vigentes(todas):
            lista = str(convocacao.lista_id) if convocacao.lista_id else None
            rotulo = rotulos.get(lista, "que o Edital já não tem")
            desfecho = convocacao_selectors.desfecho_de(convocacao)
            textos = [f"Pela lista {rotulo}. {convocacao.get_especie_display()}."]
            if desfecho is None:
                prazo = (
                    f", com resposta até {_dia(convocacao.vencimento)}"
                    if convocacao.vencimento
                    else ""
                )
                situacao, selo = ESPERA, "Em aberto"
                frase, em = (
                    f"Convocação em aberto pela lista {rotulo}{prazo}.",
                    convocacao.criado_em,
                )
                inclui = True
                if prazo:
                    textos.append(f"Resposta até {_dia(convocacao.vencimento)}.")
            else:
                inclui = desfecho.especie in nomes_da_convocacao.DESFECHOS_QUE_INCLUEM
                # A reclassificação move para o fim da fila, e não encerra (019, `D-008` dela).
                adia = desfecho.especie == nomes_da_convocacao.RECLASSIFICACAO
                situacao = SEGUE if inclui else INFORMA if adia else PAROU
                selo = desfecho.get_especie_display()
                textos.append(f"{selo} em {_dia(desfecho.registrado_em)}.")
                frase, em = (
                    f"Convocação pela lista {rotulo}: {selo.lower()} em "
                    f"{_dia(desfecho.registrado_em)}.",
                    desfecho.registrado_em,
                )
            self.ultima_convocacao = {
                "frase": frase,
                "em": em,
                "sem_vaga": not inclui,
                "reservada": lista is not None,
            }
            yield {
                "nome": f"Convocação de {_dia(convocacao.criado_em)}",
                "situacao": situacao,
                "selo": selo,
                "textos": textos,
                "listas": [],
                "url": _url(
                    "interface:convocacao", self.edital, {"id": convocacao.marco_id}, lista
                ),
            }


def segue_por(edital, *, perfil_id, marco_id, lista_id, inscricoes, rotulos):
    """`{inscrição: rótulo}` de quem outra lista do mesmo marco já levou na faixa (FR-13207).

    A página do corte dizia "Fora da faixa" a quem seguia pela outra lista, e lia-se como o fim.
    Quem saiu da reserva depois não segue mais por ela (164, FR-7013), e quem foi eliminado não
    segue por nenhuma.
    """
    consequencias = ResultadoEtapa.Consequencia
    da_pessoa = ResultadoEtapa.vigentes.filter(inscricao_id=OuterRef("inscricao_id"))
    saiu = da_pessoa.filter(consequencia=consequencias.RETIRADA_DA_RESERVA)
    vigentes = Corte.objects.filter(edital=edital, perfil_id=perfil_id, marco_id=marco_id).filter(
        Q(raiz__isnull=True, sucessores__isnull=True)
        | Q(raiz__isnull=False, raiz__sucessores__isnull=True)
    )
    itens = (
        ItemDoCorte.objects.filter(
            corte__in=vigentes,
            inscricao_id__in=inscricoes,
            consequencia=ItemDoCorte.Consequencia.PROGREDIU,
        )
        .exclude(Exists(da_pessoa.filter(consequencia=consequencias.ELIMINADA)))
        .annotate(saiu=Exists(saiu))
        .values_list("inscricao_id", "corte__lista_id", "saiu")
    )
    da_propria = str(lista_id) if lista_id else None
    return {
        str(inscricao): rotulos.get(str(lista) if lista else None, "")
        for inscricao, lista, saiu_da_reserva in itens
        if (str(lista) if lista else None) != da_propria and not (lista and saiu_da_reserva)
    }


def _pelas_listas(rotulos):
    if len(rotulos) == 1:
        return f"pela lista {rotulos[0]}"
    return f"pelas listas {', '.join(rotulos[:-1])} e {rotulos[-1]}"


def _url(rota, edital, marco, lista):
    endereco = reverse(rota, args=[edital.id, marco["id"]])
    return f"{endereco}?lista={lista}" if lista else endereco


def _dia(instante):
    return f"{timezone.localtime(instante):%d/%m/%Y}" if instante else ""


__all__ = ["montar", "segue_por"]
