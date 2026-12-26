"""As telas da agenda da Etapa na gestão: configurar, montar, conferir e publicar (167, T-020).

**A porta é a da Distribuição**, `views._etapa_para_distribuir`, chamada daqui e não copiada
(T-021): o Edital fora do escopo é 404, sem a base da gestão da comissão é a recusa da gramática das
portas, e a Etapa ausente da versão vigente é 404. Os comandos repetem a base no domínio, porque a
tela não é a única porta (FR-7255).

**Servidor e htmx, nenhum JavaScript novo** (T-006, UX-767). O simulador da configuração é um
fragmento que o htmx pede a cada campo digitado, sem gravar; os atalhos, o "+ janela", o "+ dia" e o
"+ banca" devolvem o formulário acrescido, também sem gravar. Sem script, os mesmos botões enviam o
formulário inteiro e a página volta com o acréscimo — a tela continua funcionando.

**O htmx não troca resposta 4xx**: o fragmento recusado volta 200 com `HX-Retarget`. A página
inteira recusada volta com o status da recusa, como as telas de composição.

**A grade é o que se vê; o painel é onde se age** (04-redesign, decisão 5). Cada célula é um link
para a própria montagem com a pessoa ou o horário escolhido — que o htmx intercepta e troca só o
painel —, e o painel tem os formulários. Nenhum texto de ação se repete pela grade (UX-761), e tudo
se faz sem arrastar (UX-762).
"""

import re
from datetime import date, datetime, time
from uuid import UUID, uuid4

from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from processo_seletivo.agendamento.application import atos_individuais as atos_app
from processo_seletivo.agendamento.application import avisos_da_agenda, leitura
from processo_seletivo.agendamento.application import conferir as conferir_app
from processo_seletivo.agendamento.application import configurar as configurar_app
from processo_seletivo.agendamento.application import montar as montar_app
from processo_seletivo.agendamento.application import publicar as publicar_app
from processo_seletivo.agendamento.application import reenviar as reenviar_app
from processo_seletivo.agendamento.domain import capacidade as capacidade_
from processo_seletivo.agendamento.domain import nomes
from processo_seletivo.agendamento.domain import recusas as recusas_
from processo_seletivo.agendamento.domain.configuracao import problemas
from processo_seletivo.agendamento.domain.horarios import (
    Banca,
    Configuracao,
    derivar,
    dia_curto,
    dia_por_extenso,
    hora,
    periodo_por_extenso,
    zona,
)
from processo_seletivo.agendamento.domain.preenchimento import ORDEM
from processo_seletivo.agendamento.domain.recusas import (
    AVISOS_DESLIGADOS,
    ConfiguracaoRecusada,
    completa,
    fora_do_periodo_vigente,
    nao_participa_mais,
)
from processo_seletivo.avaliacoes.application import aviso_da_programacao as aviso_app
from processo_seletivo.avaliacoes.application import programacao as programacao_app
from processo_seletivo.avaliacoes.domain.previsao import avaliacoes_previstas
from processo_seletivo.avisos.application.comando import envio_habilitado
from processo_seletivo.interface import continuidade, identidade
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.http import marcar_como_privada
from processo_seletivo.unidades.domain.rotulos import rotulo_da_autoridade

MANHA_E_TARDE = (("08:00", "12:00"), ("13:00", "17:00"))
MENSAGEM = "mensagem_da_agenda"


def _porta(request, edital_id, etapa_id):
    from processo_seletivo.interface import views

    return views._etapa_para_distribuir(request, edital_id, etapa_id)


def _inexistente():
    """O 404 desta tela, num lugar só (inventário da `033`): a pessoa, o horário ou a Etapa que a
    rota nomeia e que não existe — ou que o domínio recusou como inexistente, sem dizer se existe
    noutro escopo. A autorização não passa por aqui: é a porta da Distribuição que a decide."""
    raise Http404


def _htmx(request):
    return request.headers.get("HX-Request") == "true"


# --- o formulário da configuração ----------------------------------------------------------------


def _numero(texto):
    try:
        return int((texto or "").strip())
    except ValueError:
        return None


def _hora(texto):
    try:
        return time.fromisoformat((texto or "").strip())
    except ValueError:
        return None


def _data(texto):
    try:
        return date.fromisoformat((texto or "").strip())
    except ValueError:
        return None


class Formulario:
    """O formulário como foi digitado, com os textos crus para voltar à tela, e a `Configuracao`.

    Os textos ficam crus porque a recusa devolve a tela com o que a pessoa escreveu, e não com o
    que o sistema conseguiu entender (UX-766). A `Configuracao` é o valor que o domínio julga.
    """

    def __init__(self, *, forma, duracao, intervalo, orientacoes, dias, bancas):
        self.forma = forma
        self.duracao = duracao
        self.intervalo = intervalo
        self.orientacoes = orientacoes
        self.dias = dias  # [{"dia": "2026-11-23", "janelas": [("08:00", "12:00"), …]}]
        self.bancas = bancas  # [{"id": "…", "nome": "…", "acesso": "…"}]

    @classmethod
    def do_post(cls, dados):
        indices_de_dia = sorted(
            {int(m.group(1)) for chave in dados if (m := re.fullmatch(r"dia-(\d+)", chave))}
        )
        dias = []
        for i in indices_de_dia:
            ks = sorted(
                {
                    int(m.group(1))
                    for chave in dados
                    if (m := re.fullmatch(rf"dia-{i}-janela-(\d+)-inicio", chave))
                }
            )
            dias.append(
                {
                    "dia": dados.get(f"dia-{i}", ""),
                    "janelas": [
                        (
                            dados.get(f"dia-{i}-janela-{k}-inicio", ""),
                            dados.get(f"dia-{i}-janela-{k}-fim", ""),
                        )
                        for k in ks
                    ],
                }
            )
        indices_de_banca = sorted(
            {int(m.group(1)) for chave in dados if (m := re.fullmatch(r"banca-(\d+)-nome", chave))}
        )
        bancas = [
            {
                "id": dados.get(f"banca-{j}-id", ""),
                "nome": dados.get(f"banca-{j}-nome", ""),
                "acesso": dados.get(f"banca-{j}-acesso", ""),
            }
            for j in indices_de_banca
        ]
        forma = dados.get("forma") if dados.get("forma") in ("REMOTA", "PRESENCIAL") else "REMOTA"
        return cls(
            forma=forma,
            duracao=dados.get("duracao", ""),
            intervalo=dados.get("intervalo", ""),
            orientacoes=dados.get("orientacoes", ""),
            dias=dias,
            bancas=bancas,
        )

    @classmethod
    def da_agenda(cls, agenda):
        configuracao = leitura.configuracao_da_agenda(agenda)
        return cls.da_configuracao(configuracao)

    @classmethod
    def da_configuracao(cls, configuracao):
        return cls(
            forma=configuracao.forma,
            duracao=str(configuracao.duracao or ""),
            intervalo=str(configuracao.intervalo if configuracao.intervalo is not None else ""),
            orientacoes=configuracao.orientacoes,
            dias=[
                {
                    "dia": dia.isoformat() if dia else "",
                    "janelas": [(f"{i:%H:%M}", f"{f:%H:%M}") for i, f in pares],
                }
                for dia, pares in configuracao.dias
            ],
            bancas=[
                {
                    "id": "" if str(b.id).startswith("nova-") else str(b.id),
                    "nome": b.nome,
                    "acesso": b.acesso,
                }
                for b in configuracao.bancas
            ],
        )

    @classmethod
    def sugerido(cls, periodo):
        """O ponto de partida do protótipo aprovado: um dia, manhã e tarde, uma banca."""
        return cls(
            forma="REMOTA",
            duracao="10",
            intervalo="5",
            orientacoes="",
            dias=[
                {
                    "dia": periodo[0].isoformat() if periodo else "",
                    "janelas": list(MANHA_E_TARDE),
                }
            ],
            bancas=[{"id": "", "nome": "Banca 1", "acesso": ""}],
        )

    def configuracao(self):
        return Configuracao(
            forma=self.forma,
            duracao=_numero(self.duracao),
            intervalo=_numero(self.intervalo) if (self.intervalo or "").strip() else 0,
            dias=tuple(
                (
                    _data(item["dia"]),
                    tuple(
                        (_hora(inicio), _hora(fim))
                        for inicio, fim in item["janelas"]
                        if (inicio or "").strip() or (fim or "").strip()
                    ),
                )
                for item in self.dias
                if (item["dia"] or "").strip()
            ),
            bancas=tuple(
                Banca(banca["id"] or f"nova-{j + 1}", banca["nome"], banca["acesso"], j + 1)
                for j, banca in enumerate(self.bancas)
            ),
            orientacoes=self.orientacoes,
        )

    def aplicar(self, acao, *, periodo, participantes):
        """O gesto que muda o formulário sem gravar: atalho, acréscimo, remoção."""
        if acao.startswith("atalho-"):
            atual = self.configuracao()
            codigo = acao.removeprefix("atalho-")
            if codigo == capacidade_.ACRESCENTAR_DIA:
                dia = capacidade_.proximo_dia(atual, periodo)
                if dia is not None:
                    modelo = self.dias[-1]["janelas"] if self.dias else list(MANHA_E_TARDE)
                    self.dias.append({"dia": dia.isoformat(), "janelas": list(modelo)})
            elif codigo == capacidade_.ACRESCENTAR_BANCA:
                nova = capacidade_.com_banca(atual).bancas[-1]
                self.bancas.append({"id": "", "nome": nova.nome, "acesso": ""})
            elif codigo == capacidade_.TIRAR_O_INTERVALO:
                self.intervalo = "0"
        elif acao == "acrescentar-dia":
            dia = capacidade_.proximo_dia(self.configuracao(), periodo)
            modelo = self.dias[-1]["janelas"] if self.dias else list(MANHA_E_TARDE)
            self.dias.append({"dia": dia.isoformat() if dia else "", "janelas": list(modelo)})
        elif acao == "acrescentar-banca":
            nova = capacidade_.com_banca(self.configuracao()).bancas[-1]
            self.bancas.append({"id": "", "nome": nova.nome, "acesso": ""})
        elif m := re.fullmatch(r"acrescentar-janela-(\d+)", acao):
            i = int(m.group(1))
            if i < len(self.dias):
                self.dias[i]["janelas"].append(("", ""))
        elif m := re.fullmatch(r"remover-janela-(\d+)-(\d+)", acao):
            i, k = int(m.group(1)), int(m.group(2))
            if i < len(self.dias) and k < len(self.dias[i]["janelas"]):
                del self.dias[i]["janelas"][k]
        elif m := re.fullmatch(r"remover-dia-(\d+)", acao):
            i = int(m.group(1))
            if i < len(self.dias):
                del self.dias[i]
        elif m := re.fullmatch(r"remover-banca-(\d+)", acao):
            j = int(m.group(1))
            if j < len(self.bancas):
                del self.bancas[j]

    def linhas_de_dia(self, configuracao):
        """Cada dia com o rótulo e quantos horários ele dá — o número ao lado da linha."""
        por_dia = {}
        for horario in derivar(configuracao):
            por_dia[horario.dia] = por_dia.get(horario.dia, 0) + 1
        linhas = []
        for i, item in enumerate(self.dias):
            dia = _data(item["dia"])
            linhas.append(
                {
                    "indice": i,
                    "dia": item["dia"],
                    "rotulo": dia_curto(dia) if dia else f"Dia {i + 1}",
                    "janelas": [
                        {"indice": k, "inicio": inicio, "fim": fim}
                        for k, (inicio, fim) in enumerate(item["janelas"])
                    ],
                    "horarios": por_dia.get(dia, 0) if dia else 0,
                }
            )
        return linhas


def _simulador(edital, etapa_id, formulario, periodo, participacao):
    configuracao = formulario.configuracao()
    lista = problemas(configuracao, periodo=periodo)
    participantes = len(participacao.participantes)
    calculo = capacidade_.calcular(
        configuracao, participantes, lista_aberta=participacao.lista_aberta
    )
    return {
        "problemas": lista,
        "capacidade": calculo,
        "atalhos": [] if lista else capacidade_.atalhos(configuracao, participantes, periodo),
        "largura": f"largura-{calculo.taxa}",
    }


def _contexto_da_configuracao(edital, etapa, etapa_id, formulario, periodo, participacao, agenda):
    configuracao = formulario.configuracao()
    return {
        "edital": edital,
        "processo": edital.processo,
        "etapa": etapa,
        "etapa_id": etapa_id,
        "formulario": formulario,
        "dias": formulario.linhas_de_dia(configuracao),
        "periodo": periodo,
        "periodo_por_extenso": periodo_por_extenso(periodo) if periodo else "",
        "agenda": agenda,
        "remota": formulario.forma == "REMOTA",
        **_simulador(edital, etapa_id, formulario, periodo, participacao),
    }


@require_http_methods(["GET", "POST"])
def configurar(request, edital_id, etapa_id):
    """O formulário e o simulador (US1, UX-760, UX-766). POST grava ou recusa a lista inteira."""
    ator, edital, etapa = _porta(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    periodo = leitura.periodo_da_etapa(edital, etapa)
    agenda = leitura.agenda_da_etapa(edital, etapa_id)
    participacao = leitura.participacao(edital, etapa_id)
    status = 200
    erro = None
    if request.method == "POST":
        formulario = Formulario.do_post(request.POST)
        acao = request.POST.get("acao", "")
        if acao and acao != "salvar":
            formulario.aplicar(acao, periodo=periodo, participantes=len(participacao.participantes))
        else:
            try:
                salva = configurar_app.salvar(
                    actor=ator,
                    edital=edital,
                    etapa_id=etapa_id,
                    configuracao=formulario.configuracao(),
                    correlation_id=getattr(request, "correlation_id", ""),
                )
            except ConfiguracaoRecusada as recusa:
                erro = recusa
                status = recusa.status
            except DomainError as recusa:
                if recusa.status == 404:
                    raise _inexistente() from recusa
                erro = recusa
                status = recusa.status
            else:
                # Configurar encerra um passo e abre a montagem: o "Em seguida" vem só depois dele,
                # e não a cada horário preenchido, que é trabalho em série (198, D-003).
                request.session[MENSAGEM] = {
                    "tipo": "sucesso",
                    "texto": salva.frase,
                    "continuidade": True,
                }
                return redirect("interface:agenda-montar", edital.id, etapa_id)
    elif agenda is not None:
        formulario = Formulario.da_agenda(agenda)
    else:
        formulario = Formulario.sugerido(periodo)
    contexto = _contexto_da_configuracao(
        edital, etapa, etapa_id, formulario, periodo, participacao, agenda
    )
    contexto["erro"] = erro
    if _htmx(request):
        # O acréscimo sem gravar troca só o formulário: a página não pisca e o foco fica perto.
        return marcar_como_privada(
            render(request, "interface/_agenda_formulario.html", contexto, status=200)
        )
    return marcar_como_privada(
        render(request, "interface/agenda_configurar.html", contexto, status=status)
    )


@require_http_methods(["POST"])
def capacidade(request, edital_id, etapa_id):
    """O fragmento do simulador, a cada campo digitado. **Nunca grava** (FR-7205, UX-760)."""
    ator, edital, etapa = _porta(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    periodo = leitura.periodo_da_etapa(edital, etapa)
    formulario = Formulario.do_post(request.POST)
    contexto = {
        "edital": edital,
        "etapa_id": etapa_id,
        **_simulador(edital, etapa_id, formulario, periodo, leitura.participacao(edital, etapa_id)),
        "dias": formulario.linhas_de_dia(formulario.configuracao()),
        "fora_da_area": True,
    }
    resposta = render(request, "interface/_agenda_capacidade.html", contexto)
    if contexto["problemas"]:
        # A configuração recusada é a resposta, e não um erro de rede: 200, e o alvo dito (T-006).
        resposta["HX-Retarget"] = "#calculo"
    return marcar_como_privada(resposta)


# --- a montagem ----------------------------------------------------------------------------------


def _chave_do_horario(texto):
    """`<banca>@<início ISO>` → `(banca, instante)`, ou `None`."""
    banca, _, inicio = (texto or "").partition("@")
    try:
        return (str(UUID(banca)), datetime.fromisoformat(inicio))
    except ValueError:
        return None


def _texto_do_horario(horario):
    return f"{horario.banca_id}@{horario.inicio.isoformat()}"


def _grade(montagem, dia, *, escolhido=None):
    """As linhas da grade do dia: uma por início, uma célula por banca (UX-761)."""
    bancas = list(montagem.agenda.bancas_em_ordem)
    nomes = {str(banca.id): banca.nome for banca in bancas}
    linhas = {}
    for horario in montagem.horarios_no_dia(dia):
        ocupante = montagem.ocupados.get(horario.chave)
        linhas.setdefault(horario.inicio, []).append(
            {
                "horario": horario,
                "chave": _texto_do_horario(horario),
                "banca": nomes.get(horario.banca_id, ""),
                "agendamento": ocupante,
                "nao_participa": ocupante is not None
                and str(ocupante.inscricao_id) not in montagem.participacao.participantes,
                "escolhido": escolhido is not None and escolhido == horario.chave,
            }
        )
    return [
        {"hora": hora(inicio), "celulas": celulas} for inicio, celulas in sorted(linhas.items())
    ]


def _abas(montagem, dia_atual):
    return [
        {
            "dia": dia.isoformat(),
            "rotulo": dia_curto(dia),
            "ocupados": montagem.ocupados_no_dia(dia),
            "total": len(montagem.horarios_no_dia(dia)),
            "atual": dia == dia_atual,
        }
        for dia in montagem.dias
    ]


def _seletor(montagem, dia_pedido):
    """O seletor de horário: dia em botões, horários livres por banca (04-redesign, decisão 6)."""
    livres = montagem.livres
    por_dia = {}
    for horario in livres:
        por_dia.setdefault(horario.dia, []).append(horario)
    dias = sorted(por_dia)
    if not dias:
        return None
    dia = dia_pedido if dia_pedido in por_dia else dias[0]
    bancas = list(montagem.agenda.bancas_em_ordem)
    grupos = []
    for banca in bancas:
        opcoes = [h for h in por_dia[dia] if h.banca_id == str(banca.id)]
        if opcoes:
            grupos.append(
                {
                    "nome": banca.nome if len(bancas) > 1 else "Horários livres",
                    "opcoes": [
                        {
                            "valor": _texto_do_horario(h),
                            "hora": hora(h.inicio),
                            "inicio": h.inicio,
                            "fim": h.fim,
                        }
                        for h in opcoes
                    ],
                }
            )
    return {
        "dias": [
            {
                "dia": d.isoformat(),
                "rotulo": dia_curto(d),
                "livres": len(por_dia[d]),
                "atual": d == dia,
            }
            for d in dias
        ],
        "grupos": grupos,
        "dia": dia,
    }


def _painel(request, edital, etapa_id, montagem, *, previa=None, erro_da_previa=None):
    """O estado do painel de ação: a pessoa, o horário livre, a prévia, ou a lista (UX-762)."""
    dia_do_seletor = _data(request.GET.get("seletor") or "")
    if previa is not None:
        return _contexto_da_previa(montagem, previa, erro_da_previa)
    pessoa_id = request.GET.get("pessoa")
    if pessoa_id:
        try:
            UUID(pessoa_id)
        except ValueError:
            raise _inexistente() from None
        agendamento = montagem.por_inscricao.get(pessoa_id)
        if agendamento is not None:
            pessoa = leitura.pessoa_do_agendamento(agendamento)
        else:
            pessoa = next((p for p in montagem.sem_horario if p.inscricao_id == pessoa_id), None)
        if pessoa is None:
            raise _inexistente()
        motivo = (
            montagem.participacao.motivo(pessoa_id)
            if pessoa_id not in montagem.participacao.participantes
            else ""
        )
        return {
            "tipo": "pessoa",
            "pessoa": pessoa,
            "agendamento": agendamento,
            "agora": _rotulo_longo(agendamento.inicio, agendamento.banca.nome, montagem)
            if agendamento
            else "",
            "motivo": motivo,
            "seletor": None
            if motivo
            else _seletor(
                montagem,
                dia_do_seletor
                or (agendamento.inicio.astimezone(zona()).date() if agendamento else None),
            ),
        }
    horario_texto = request.GET.get("horario")
    if horario_texto:
        chave = _chave_do_horario(horario_texto)
        horario = next((h for h in montagem.horarios if chave and h.chave == chave), None)
        if horario is None or horario.chave in montagem.ocupados:
            # O horário sumiu ou foi ocupado nesse meio-tempo: o painel volta à lista, e a grade o
            # mostra como está.
            return _contexto_da_lista(request, montagem)
        busca = (request.GET.get("busca") or "").strip()
        nomes = {str(banca.id): banca.nome for banca in montagem.agenda.bancas_em_ordem}
        return {
            "tipo": "horario",
            "horario": horario,
            "valor": _texto_do_horario(horario),
            "titulo": f"{hora(horario.inicio)} · {dia_curto(horario.dia)}",
            "banca": nomes.get(horario.banca_id, ""),
            "fim": hora(horario.fim),
            "busca": busca,
            "pessoas": _filtrar(montagem.sem_horario, busca),
            "ha_sem_horario": bool(montagem.sem_horario),
        }
    return _contexto_da_lista(request, montagem)


def _filtrar(pessoas, busca):
    from processo_seletivo.shared.texto import dobrar

    if not busca:
        return list(pessoas)
    alvo = dobrar(busca)
    return [p for p in pessoas if alvo in dobrar(p.nome) or alvo in dobrar(p.protocolo)]


def _contexto_da_lista(request, montagem):
    busca = (request.GET.get("busca") or "").strip()
    return {
        "tipo": "lista",
        "busca": busca,
        "pessoas": _filtrar(montagem.sem_horario, busca),
        "sem_horario": len(montagem.sem_horario),
        "nao_participam": [
            {
                "pessoa": leitura.pessoa_do_agendamento(item),
                "frase": nao_participa_mais(leitura.pessoa_do_agendamento(item).nome, motivo),
                "horario": _rotulo_longo(item.inicio, item.banca.nome, montagem),
            }
            for item, motivo in montagem.nao_participam
        ],
        "completa": completa(montagem.participantes)
        if montagem.participantes and not montagem.sem_horario
        else "",
    }


def _rotulo_longo(inicio, banca, montagem):
    local = inicio.astimezone(zona())
    texto = f"{dia_por_extenso(local.date())}, {hora(local)}"
    return f"{texto} · {banca}" if len(montagem.agenda.bancas_em_ordem) > 1 else texto


def _contexto_da_previa(montagem, previa, erro):
    proposta = previa.proposta
    bancas = list(montagem.agenda.bancas_em_ordem)
    dias = sorted({dia for dia, _ in proposta.por_dia_e_banca})
    nomes = {str(banca.id): banca.nome for banca in bancas}
    return {
        "tipo": "previa",
        "erro": erro,
        "proposta": proposta,
        "assinatura": previa.assinatura,
        "bancas": [banca.nome for banca in bancas],
        "tabela": [
            {
                "dia": dia_curto(dia),
                "numeros": [proposta.por_dia_e_banca.get((dia, str(b.id)), 0) for b in bancas],
            }
            for dia in dias
        ],
        "livres": len(proposta.livres),
        "ordem": ORDEM,
        "relacao": [
            {
                "horario": f"{dia_curto(h.dia)}, {hora(h.inicio)}"
                + (f" · {nomes.get(h.banca_id, '')}" if len(bancas) > 1 else ""),
                "nome": pessoa.nome,
                "protocolo": pessoa.protocolo,
            }
            for pessoa, h in proposta.pares
        ],
    }


def _resumo(montagem):
    participantes = montagem.participantes
    com_horario = montagem.com_horario
    horarios = len(montagem.horarios)
    taxa = 100 if not participantes else min(100, round(100 * com_horario / participantes))
    return {
        "participantes": participantes,
        "com_horario": com_horario,
        "sem_horario": len(montagem.sem_horario),
        "horarios": horarios,
        "falta": max(participantes - horarios, 0),
        "sobra": max(horarios - participantes, 0),
        "taxa": taxa,
        "largura": f"largura-{taxa}",
        "completo": participantes > 0 and not montagem.sem_horario,
        "livres": len(montagem.livres),
    }


def _contexto_da_montagem(request, edital, etapa, etapa_id, montagem, *, painel=None):
    dia = leitura.dia_valido(request.GET.get("dia"), montagem.dias)
    painel = painel or _painel(request, edital, etapa_id, montagem)
    escolhido = None
    if painel["tipo"] == "pessoa" and painel["agendamento"] is not None:
        escolhido = (str(painel["agendamento"].banca_id), painel["agendamento"].inicio)
    elif painel["tipo"] == "horario":
        escolhido = painel["horario"].chave
    resumo = _resumo(montagem)
    return {
        "edital": edital,
        "processo": edital.processo,
        "etapa": etapa,
        "etapa_id": etapa_id,
        "montagem": montagem,
        "resumo": resumo,
        "dia": dia,
        "dia_por_extenso": dia_por_extenso(dia) if dia else "",
        "abas": _abas(montagem, dia),
        "bancas": [banca.nome for banca in montagem.agenda.bancas_em_ordem],
        "varias_bancas": len(montagem.agenda.bancas_em_ordem) > 1,
        "grade": _grade(montagem, dia, escolhido=escolhido) if dia else [],
        "painel": painel,
        # UX-764: a ação principal é a que falta fazer, e nenhuma aparece duas vezes.
        "pode_preencher": bool(montagem.sem_horario) and bool(montagem.livres),
        "devolvidos": leitura.devolvidos_pela_ultima_configuracao(montagem.agenda, montagem),
        "mensagem": (mensagem := request.session.pop(MENSAGEM, None)),
        # O que vem depois de configurar, e a volta ao Edital (198, FR-10002).
        "em_seguida": (
            continuidade.em_seguida(edital, identidade.ator_da_sessao(request))
            if (mensagem or {}).get("continuidade")
            else None
        ),
    }


def _montagem_ou_configurar(edital, etapa_id):
    agenda = leitura.agenda_da_etapa(edital, etapa_id)
    if agenda is None:
        return None
    return leitura.montagem(edital, etapa_id, agenda)


@require_http_methods(["GET"])
def montar(request, edital_id, etapa_id):
    """O espaço de trabalho: resumo, abas, grade e painel (US2, UX-761 a UX-764)."""
    ator, edital, etapa = _porta(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    montagem = _montagem_ou_configurar(edital, etapa_id)
    if montagem is None:
        return redirect("interface:agenda-configurar", edital.id, etapa_id)
    if leitura.publicacao(montagem.agenda) is not None:
        # Publicada, a montagem acabou (FR-7240): o que se vê e se muda está na agenda publicada.
        return redirect("interface:agenda-publicada", edital.id, etapa_id)
    contexto = _contexto_da_montagem(request, edital, etapa, etapa_id, montagem)
    return marcar_como_privada(render(request, "interface/agenda_montar.html", contexto))


@require_http_methods(["GET"])
def painel(request, edital_id, etapa_id):
    """Só o painel, para o htmx: a pessoa, o horário livre ou a lista (UX-762)."""
    ator, edital, etapa = _porta(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    montagem = _montagem_ou_configurar(edital, etapa_id)
    if montagem is None:
        return redirect("interface:agenda-configurar", edital.id, etapa_id)
    if leitura.publicacao(montagem.agenda) is not None:
        return _redirecionar(
            request, reverse("interface:agenda-publicada", args=[edital.id, etapa_id])
        )
    contexto = _contexto_da_montagem(request, edital, etapa, etapa_id, montagem)
    return marcar_como_privada(render(request, "interface/_agenda_painel.html", contexto))


def _recusa_da_montagem(request, edital, etapa, etapa_id, recusa, *, previa=None):
    """A recusa na tela inteira, com o status dela e a grade relida (contracts/recusas.md §3)."""
    if recusa.status == 404:
        raise _inexistente() from recusa
    if recusa.code == nomes.AGENDA_PUBLICADA:
        request.session[MENSAGEM] = {"tipo": "aviso", "texto": recusa.detail}
        return _redirecionar(
            request, reverse("interface:agenda-publicada", args=[edital.id, etapa_id])
        )
    montagem = _montagem_ou_configurar(edital, etapa_id)
    if montagem is None:
        request.session[MENSAGEM] = {"tipo": "erro", "texto": recusa.detail}
        return redirect("interface:agenda-configurar", edital.id, etapa_id)
    painel_ = (
        _contexto_da_previa(montagem, previa, recusa.detail)
        if previa is not None
        else _contexto_da_lista(request, montagem)
    )
    contexto = _contexto_da_montagem(request, edital, etapa, etapa_id, montagem, painel=painel_)
    if previa is None:
        contexto["mensagem"] = {"tipo": "erro", "texto": recusa.detail}
    if _htmx(request):
        resposta = render(request, "interface/_agenda_painel.html", contexto)
        resposta["HX-Retarget"] = "#painel"
        return marcar_como_privada(resposta)
    return marcar_como_privada(
        render(request, "interface/agenda_montar.html", contexto, status=recusa.status)
    )


def _de_volta(edital, etapa_id, *, dia=None):
    destino = reverse("interface:agenda-montar", args=[edital.id, etapa_id])
    return f"{destino}?dia={dia.isoformat()}" if dia else destino


@require_http_methods(["POST"])
def preencher(request, edital_id, etapa_id):
    """Sem `assinatura`, a prévia no painel; com ela, a aplicação (FR-7214, FR-7215)."""
    ator, edital, etapa = _porta(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    assinatura = request.POST.get("assinatura", "")
    try:
        if not assinatura:
            montagem = _montagem_ou_configurar(edital, etapa_id)
            if montagem is None:
                return redirect("interface:agenda-configurar", edital.id, etapa_id)
            previa = montar_app.previa_do_preenchimento(
                actor=ator, edital=edital, etapa_id=etapa_id, montagem_=montagem
            )
            painel_ = _contexto_da_previa(montagem, previa, None)
            contexto = _contexto_da_montagem(
                request, edital, etapa, etapa_id, montagem, painel=painel_
            )
            template = (
                "interface/_agenda_painel.html"
                if _htmx(request)
                else "interface/agenda_montar.html"
            )
            return marcar_como_privada(render(request, template, contexto))
        frase = montar_app.aplicar_preenchimento(
            actor=ator,
            edital=edital,
            etapa_id=etapa_id,
            assinatura=assinatura,
            correlation_id=getattr(request, "correlation_id", ""),
        )
    except montar_app.MudouDesdeAPrevia as mudou:
        return _recusa_da_montagem(
            request, edital, etapa, etapa_id, mudou.recusa, previa=mudou.previa
        )
    except DomainError as recusa:
        return _recusa_da_montagem(request, edital, etapa, etapa_id, recusa)
    request.session[MENSAGEM] = {"tipo": "sucesso", "texto": frase}
    return _redirecionar(request, _de_volta(edital, etapa_id))


def _redirecionar(request, destino):
    """Depois de gravar, a página inteira volta — a grade, o resumo e o painel mudaram juntos."""
    if _htmx(request):
        resposta = HttpResponse(status=204)
        resposta["HX-Redirect"] = destino
        return resposta
    return redirect(destino)


@require_http_methods(["POST"])
def agendar(request, edital_id, etapa_id):
    """Agenda ou muda uma pessoa (`inscricao`, `horario`); `mudanca` vem do painel da pessoa."""
    ator, edital, etapa = _porta(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    chave = _chave_do_horario(request.POST.get("horario"))
    inscricao = request.POST.get("inscricao") or ""
    try:
        if chave is None:
            raise DomainError(
                "horario_nao_escolhido", "Escolha um horário livre antes de confirmar.", 422
            )
        if not inscricao:
            raise DomainError(
                "pessoa_nao_escolhida",
                "Escolha quem vai para este horário antes de confirmar.",
                422,
            )
        try:
            UUID(inscricao)
        except ValueError:
            raise _inexistente() from None
        frase = montar_app.agendar(
            actor=ator,
            edital=edital,
            etapa_id=etapa_id,
            inscricao_id=inscricao,
            banca_id=chave[0],
            inicio=chave[1],
            mudanca=request.POST.get("mudanca") == "1",
            correlation_id=getattr(request, "correlation_id", ""),
        )
    except DomainError as recusa:
        return _recusa_da_montagem(request, edital, etapa, etapa_id, recusa)
    request.session[MENSAGEM] = {"tipo": "sucesso", "texto": frase}
    return _redirecionar(
        request, _de_volta(edital, etapa_id, dia=chave[1].astimezone(zona()).date())
    )


@require_http_methods(["POST"])
def liberar(request, edital_id, etapa_id):
    """Libera o horário de uma pessoa antes da publicação (FR-7212)."""
    ator, edital, etapa = _porta(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    inscricao = request.POST.get("inscricao") or ""
    try:
        UUID(inscricao)
    except ValueError:
        raise _inexistente() from None
    try:
        frase = montar_app.liberar(
            actor=ator,
            edital=edital,
            etapa_id=etapa_id,
            inscricao_id=inscricao,
            correlation_id=getattr(request, "correlation_id", ""),
        )
    except DomainError as recusa:
        return _recusa_da_montagem(request, edital, etapa, etapa_id, recusa)
    request.session[MENSAGEM] = {"tipo": "sucesso", "texto": frase}
    dia = _data(request.POST.get("dia") or "")
    return _redirecionar(request, _de_volta(edital, etapa_id, dia=dia))


# --- a seção da página da Etapa ------------------------------------------------------------------


def resumo_para_a_etapa(edital, etapa_id, participantes):
    """A seção "Agenda" da Distribuição (UX-765): vazia que ensina, ou o estado e o caminho.

    Uma consulta para a agenda e duas para a configuração, e o número de agendados numa quarta; a
    participação vem da Distribuição, que já a contou (`resumo.inscricoes`).
    """
    agenda = leitura.agenda_da_etapa(edital, etapa_id)
    if agenda is None:
        return {"existe": False}
    horarios = len(derivar(leitura.configuracao_da_agenda(agenda)))
    com_horario = agenda.agendamentos.count()
    return {
        "existe": True,
        "publicacao": leitura.publicacao(agenda),
        "horarios": horarios,
        "com_horario": com_horario,
        "participantes": participantes,
        "falta": max(participantes - horarios, 0),
        "dias": len({janela.dia for janela in agenda.janelas_em_ordem}),
        "bancas": len(agenda.bancas_em_ordem),
    }


# --- a conferência e a publicação (entrega B) ----------------------------------------------------


def _escolha_da_autoridade(conferencia, escolhida=""):
    """As autoridades vigentes da unidade do Edital, como a tela de publicar as oferece (060)."""
    return [
        {
            "valor": str(autoridade.pk),
            "rotulo": rotulo_da_autoridade(autoridade),
            "escolhida": str(autoridade.pk) == escolhida,
        }
        for autoridade in conferencia.autoridades
    ]


def _caminho_do_impedimento(impedimento, edital, etapa_id):
    destinos = {
        "montar": reverse("interface:agenda-montar", args=[edital.id, etapa_id]),
        "configurar": reverse("interface:agenda-configurar", args=[edital.id, etapa_id]),
        "unidades": reverse("interface:unidades"),
    }
    return destinos.get(impedimento.caminho, "")


def _dias_da_previa(conteudo, *, limite=None):
    """Os dias do conteúdo público, como a página pública os mostra; na prévia, os primeiros."""
    dias = []
    for dia in conteudo["dias"]:
        horarios = [
            {
                "hora": hora(datetime.fromisoformat(item["inicio"])),
                "banca": item.get("banca", ""),
                "nome": item["pessoa"].get("nome", ""),
                "protocolo": item["pessoa"]["protocolo"],
            }
            for item in dia["horarios"]
        ]
        dias.append(
            {
                "rotulo": dia_por_extenso(date.fromisoformat(dia["dia"])),
                "horarios": horarios[:limite] if limite else horarios,
                "mais": max(len(horarios) - limite, 0) if limite else 0,
            }
        )
    return dias[:2] if limite else dias


def _contexto_da_conferencia(request, edital, etapa, etapa_id, conferencia, **extra):
    so_protocolo = conferencia.conteudo["cabecalho"]["identificacao"] == nomes.PROTOCOLO
    dados = request.POST if request.method == "POST" else {}
    return {
        "edital": edital,
        "processo": edital.processo,
        "etapa": etapa,
        "etapa_id": etapa_id,
        "conferencia": conferencia,
        "impedimentos": [
            {
                "impedimento": impedimento,
                "caminho": _caminho_do_impedimento(impedimento, edital, etapa_id),
                "pessoas": impedimento.pessoas[:12],
                "mais": max(len(impedimento.pessoas) - 12, 0),
            }
            for impedimento in conferencia.impedimentos
        ],
        "previa": _dias_da_previa(conferencia.conteudo, limite=6),
        "so_protocolo": so_protocolo,
        "varias_bancas": len(conferencia.agenda.bancas_em_ordem) > 1,
        "autoridades": _escolha_da_autoridade(conferencia, dados.get("autoridade", "")),
        "veiculo": dados.get("veiculo", ""),
        "declaracao": dados.get("declaracao", ""),
        "onde": dados.get("onde", ""),
        "quando": dados.get("quando", ""),
        "chave_idempotencia": dados.get("chave_idempotencia") or f"ui-{uuid4().hex}",
        "mensagem": request.session.pop(MENSAGEM, None),
        # **O conflito com quem já avalia, como aviso** (179, FR-8208, research T-012): a agenda
        # conferida pode pôr um avaliador em dois lugares, e isso se diz aqui; mas a publicação
        # é ato para os candidatos, e não depende da distribuição — por isso não é impedimento,
        # e não entra na assinatura do que se confere.
        "conflitos_com_a_distribuicao": _conflitos_com_a_distribuicao(edital, etapa_id, etapa),
        **extra,
    }


def _conflitos_com_a_distribuicao(edital, etapa_id, etapa):
    coerencia = programacao_app.coerencia(edital, etapa_id, previstas=avaliacoes_previstas(etapa))
    return [frase for frase, _dia in coerencia.frases_vigentes]


@require_http_methods(["GET"])
def conferir(request, edital_id, etapa_id):
    """A conferência antes de publicar (US3, FR-7220 a FR-7222). **Não grava nada.**"""
    ator, edital, etapa = _porta(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    agenda = leitura.agenda_da_etapa(edital, etapa_id)
    if agenda is None:
        return redirect("interface:agenda-configurar", edital.id, etapa_id)
    if leitura.publicacao(agenda) is not None:
        return redirect("interface:agenda-publicada", edital.id, etapa_id)
    try:
        conferencia = conferir_app.conferencia(actor=ator, edital=edital, etapa_id=etapa_id)
    except DomainError as recusa:
        if recusa.status == 404:
            raise _inexistente() from recusa
        raise
    contexto = _contexto_da_conferencia(request, edital, etapa, etapa_id, conferencia)
    return marcar_como_privada(render(request, "interface/agenda_conferir.html", contexto))


@require_http_methods(["POST"])
def publicar(request, edital_id, etapa_id):
    """A confirmação: cria o ato ou devolve o existente (FR-7223, FR-7224)."""
    ator, edital, etapa = _porta(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    try:
        publicar_app.publicar(
            actor=ator,
            edital=edital,
            etapa_id=etapa_id,
            assinatura=request.POST.get("assinatura", ""),
            autoridade_id=request.POST.get("autoridade", ""),
            veiculo=request.POST.get("veiculo", ""),
            declaracao=request.POST.get("declaracao", ""),
            onde=request.POST.get("onde", ""),
            quando=request.POST.get("quando", ""),
            idempotency_key=request.POST.get("chave_idempotencia", ""),
            correlation_id=getattr(request, "correlation_id", ""),
        )
    except DomainError as recusa:
        if recusa.status == 404:
            raise _inexistente() from recusa
        if recusa.code == nomes.SEM_CONFIGURACAO:
            request.session[MENSAGEM] = {"tipo": "erro", "texto": recusa.detail}
            return redirect("interface:agenda-configurar", edital.id, etapa_id)
        conferencia = conferir_app.conferencia(actor=ator, edital=edital, etapa_id=etapa_id)
        mudou = recusa.code == nomes.AGENDA_MUDOU_DESDE_A_CONFERENCIA
        contexto = _contexto_da_conferencia(
            request,
            edital,
            etapa,
            etapa_id,
            conferencia,
            erro=recusa,
            # A conferência refeita é outra: a chave da tentativa recusada não vale para ela.
            refeita=mudou,
        )
        if mudou:
            contexto["chave_idempotencia"] = f"ui-{uuid4().hex}"
        return marcar_como_privada(
            render(request, "interface/agenda_conferir.html", contexto, status=recusa.status)
        )
    request.session[MENSAGEM] = {
        "tipo": "sucesso",
        "texto": "Agenda publicada. A página pública e a área de cada pessoa já mostram o horário.",
    }
    return redirect("interface:agenda-publicada", edital.id, etapa_id)


def _rotulo_do_vigente(item, varias):
    local = item.inicio.astimezone(zona())
    texto = f"{dia_curto(local.date())}, {hora(local)}"
    return f"{texto} · {item.banca_nome}" if varias else texto


@require_http_methods(["GET"])
def publicada(request, edital_id, etapa_id):
    """A agenda publicada: o ato, a lista vigente, quem entrou e quem saiu (FR-7240, T051).

    **Quem passou a participar depois** e **quem tem horário e não participa mais** são lidos da
    participação de hoje contra o vigente, como a montagem fazia contra o agendamento. As ações
    sobre eles — incluir, cancelar, remarcar — são atos individuais (entrega C), cada um com a sua
    tela; os avisos, um resumo num número só e o detalhe do que não saiu (FR-7233).
    """
    ator, edital, etapa = _porta(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    agenda = leitura.agenda_da_etapa(edital, etapa_id)
    if agenda is None:
        return redirect("interface:agenda-configurar", edital.id, etapa_id)
    ato = leitura.publicacao(agenda)
    if ato is None:
        return redirect("interface:agenda-conferir", edital.id, etapa_id)
    vigentes = leitura.vigentes_da_agenda(agenda)
    participacao = leitura.participacao(edital, etapa_id)
    com_horario = {str(item.inscricao_id) for item in vigentes}
    entrantes = sorted(
        leitura.pessoas(participacao.participantes - com_horario).values(),
        key=lambda pessoa: (pessoa.nome.casefold(), pessoa.protocolo),
    )
    varias = len(agenda.bancas_em_ordem) > 1
    saintes = [
        {
            "pessoa": item.inscricao,
            "horario": _rotulo_do_vigente(item, varias),
            "motivo": participacao.motivo(item.inscricao_id),
        }
        for item in vigentes
        if str(item.inscricao_id) not in participacao.participantes
    ]
    periodo = leitura.periodo_da_etapa(edital, etapa)
    fora = (
        sum(
            1
            for item in vigentes
            if not periodo[0] <= item.inicio.astimezone(zona()).date() <= periodo[1]
        )
        if periodo
        else 0
    )
    ligados = envio_habilitado()
    # **Quem avalia, e se a distribuição cabe na agenda** (179, FR-8208, FR-8215, `D-007`): só aqui,
    # na gestão. A página pública e o documento do ato têm leitores próprios e não recebem nada
    # disso.
    horarios = leitura.horarios_do_edital(edital)
    coerencia = programacao_app.coerencia(
        edital,
        etapa_id,
        previstas=avaliacoes_previstas(etapa),
        horarios=horarios,
        participantes=participacao.participantes,
    )
    contexto = {
        "edital": edital,
        "processo": edital.processo,
        "etapa": etapa,
        "etapa_id": etapa_id,
        "agenda": agenda,
        "ato": ato,
        "coerencia": coerencia,
        # Quem avalia já sabe da programação? (179, FR-8228)
        "programacao": _resumo_da_programacao(
            aviso_app.situacao(edital, etapa_id, horarios=horarios, conflitos=coerencia.conflitos)
        ),
        "documentos": leitura.documentos_da_agenda(agenda),
        "veiculo_gps": ato.veiculo == nomes.VEICULO_GPS,
        "tem_documento": hasattr(ato, "documento"),
        # `D-011`: desligados os avisos, a frase fica no lugar do resumo deles.
        "avisos_ligados": ligados,
        "frase_dos_avisos": AVISOS_DESLIGADOS,
        "avisos": avisos_da_agenda.situacao_dos_avisos(agenda, agora=timezone.now())
        if ligados
        else None,
        "frase_da_fila": recusas_.AVISOS_NA_FILA,
        "chave_idempotencia": f"ui-{uuid4().hex}",
        "linhas": [
            {
                "quando": _rotulo_do_vigente(item, varias),
                "pessoa": item.inscricao,
                "remarcado_em": item.remarcado_em,
                "avaliam": _nomes(coerencia.avaliadores.get(item.inscricao_id, [])),
                "quando_iso": item.inicio.astimezone(zona()).date().isoformat(),
            }
            for item in vigentes
        ],
        "entrantes": entrantes,
        "saintes": saintes,
        "fora_do_periodo": fora_do_periodo_vigente(fora) if fora else "",
        "mensagem": (mensagem := request.session.pop(MENSAGEM, None)),
        # O que vem depois de publicar, reenviar, remarcar ou cancelar (198, FR-10002).
        "em_seguida": continuidade.depois_do_ato(
            (mensagem or {}).get("tipo") == "sucesso", edital, ator
        ),
    }
    return marcar_como_privada(render(request, "interface/agenda_publicada.html", contexto))


# --- depois da publicação: os atos individuais e o reenvio (entrega C) --------------------------


def _agenda_publicada(edital, etapa_id):
    """A agenda e a publicação, ou o redirecionamento para onde a pessoa deve estar."""
    agenda = leitura.agenda_da_etapa(edital, etapa_id)
    if agenda is None:
        return None, None, redirect("interface:agenda-configurar", edital.id, etapa_id)
    ato = leitura.publicacao(agenda)
    if ato is None:
        return agenda, None, redirect("interface:agenda-montar", edital.id, etapa_id)
    return agenda, ato, None


def _inscricao_da_rota(edital, inscricao_id):
    from processo_seletivo.inscricoes.models import Inscricao

    inscricao = Inscricao.objects.filter(pk=inscricao_id, edital=edital).first()
    if inscricao is None:
        raise _inexistente()
    return inscricao


def _contexto_da_remarcacao(request, edital, etapa, etapa_id, agenda, inscricao, **extra):
    """A tela de remarcar — que é também a de incluir, para quem não tem horário publicado."""
    montagem = leitura.montagem(edital, etapa_id, agenda)
    publicado = atos_app.vigente_da_inscricao(agenda, inscricao.id)
    dados = request.POST if request.method == "POST" else {}
    varias = len(agenda.bancas_em_ordem) > 1
    escolhido = dados.get("horario", "")
    chave = _chave_do_horario(escolhido)
    para = next((h for h in montagem.horarios if chave and h.chave == chave), None)
    nomes_das_bancas = {str(banca.id): banca.nome for banca in agenda.bancas_em_ordem}
    ligados = envio_habilitado()
    inclusao = publicado is None
    seletor = _seletor(montagem, _data(dados.get("ver_dia") or ""))
    # **Quem avalia esta pessoa, e quem ficaria em conflito** (179, FR-8209, `D-003`): os horários
    # livres em que um avaliador dela já tem entrevista são marcados, e não somem; o escolhido diz,
    # antes da confirmação, quem passa a ter duas entrevistas. A assinatura disso vai no formulário,
    # e o comando a confere sob a trava (research T-006).
    avaliadores = programacao_app.avaliadores_da_pessoa(edital, etapa_id, inscricao.id)
    for grupo in (seletor or {}).get("grupos", []):
        for opcao in grupo["opcoes"]:
            opcao["ocupados"] = _nomes(
                [a.rotulo for a in avaliadores.conflitos_em(opcao["inicio"], opcao["fim"])]
            )
    anunciados = avaliadores.conflitos_em(para.inicio, para.fim) if para else []
    return {
        "edital": edital,
        "processo": edital.processo,
        "etapa": etapa,
        "etapa_id": etapa_id,
        "agenda": agenda,
        "inscricao": inscricao,
        "inclusao": inclusao,
        "de": _rotulo_do_vigente(publicado, varias) if publicado else "",
        "para": _rotulo_longo(para.inicio, nomes_das_bancas.get(para.banca_id, ""), montagem)
        if para
        else "",
        "seletor": seletor,
        "avaliam": _nomes(avaliadores.nomes),
        "conflitos_anunciados": [_frase_do_anunciado(a) for a in anunciados],
        "assinatura_dos_conflitos": programacao_app.assinatura_dos_conflitos(anunciados),
        "escolhido": escolhido,
        "motivo": dados.get("motivo", ""),
        "avisos_ligados": ligados,
        "botao": (recusas_.BOTAO_DA_INCLUSAO if inclusao else recusas_.BOTAO_DA_REMARCACAO)[
            ligados
        ],
        "sem_horario_livre": recusas_.SEM_HORARIO_LIVRE,
        "chave_idempotencia": dados.get("chave_idempotencia") or f"ui-{uuid4().hex}",
        **extra,
    }


def _nomes(nomes):
    """`Ana`, `Ana e Bruno`, `Ana, Bruno e Carla` — a lista de quem avalia, numa frase."""
    nomes = list(nomes)
    if len(nomes) <= 1:
        return "".join(nomes)
    return f"{', '.join(nomes[:-1])} e {nomes[-1]}"


def _frase_do_anunciado(anunciado):
    """O que a confirmação diz de quem fica em conflito (179, `contracts/telas.md` §2)."""
    quando = anunciado.outro.inicio.astimezone(zona())
    return (
        f"{anunciado.rotulo} passa a ter duas entrevistas às {quando:%H:%M} de {quando:%d/%m}. "
        "Resolva na Distribuição; enquanto isso, a pendência fica na agenda publicada, e essa "
        "pessoa não recebe o aviso da programação."
    )


def _resumo_da_programacao(pessoas):
    """A linha da seção e o botão, da situação de cada pessoa (179, UX-974, UX-975)."""
    quantas = {}
    for pessoa in pessoas:
        quantas[pessoa.situacao] = quantas.get(pessoa.situacao, 0) + 1
    a_avisar = quantas.get(aviso_app.A_AVISAR, 0)
    mudaram = quantas.get(aviso_app.MUDOU, 0) + quantas.get(aviso_app.SEM_ENTREVISTA, 0)
    partes = [
        (a_avisar, "pronta para receber o aviso", "prontas para receber o aviso"),
        (mudaram, "com mudança depois do aviso", "com mudança depois do aviso"),
        (quantas.get(aviso_app.AVISO_NA_FILA, 0), "com aviso na fila", "com aviso na fila"),
        (quantas.get(aviso_app.AVISADA, 0), "avisada", "avisadas"),
        (quantas.get(aviso_app.NAO_SAIU, 0), "com aviso que não saiu", "com aviso que não saiu"),
        (sum(p.fora for p in pessoas), "fora do aviso", "fora do aviso"),
    ]
    rotulo = "Avisar quem avalia" if a_avisar else "Avisar as mudanças"
    return {
        "pessoas": pessoas,
        "linha": " · ".join(recusas_.plural(n, um, varios) for n, um, varios in partes if n),
        "botao": f"{rotulo} ({a_avisar + mudaram})" if a_avisar + mudaram else "",
        "a_resolver": any(
            p.fora or p.a_redistribuir or p.situacao == aviso_app.NAO_SAIU for p in pessoas
        ),
    }


@require_http_methods(["GET", "POST"])
def avisar_avaliadores(request, edital_id, etapa_id):
    """Confirmar o aviso da programação a quem avalia: quem recebe, quem fica fora e o texto (179).

    O GET não grava nada (FR-8222). O POST leva a assinatura do que a tela mostrou, e o comando a
    confere sob a trava: se a distribuição ou a agenda mudou no meio, a tela volta com o de agora.
    """
    ator, edital, etapa = _porta(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    _agenda, _ato, desvio = _agenda_publicada(edital, etapa_id)
    if desvio is not None:
        return desvio
    link = request.build_absolute_uri(reverse("interface:minha-etapa", args=[edital.id, etapa_id]))
    erro = None
    if request.method == "POST":
        try:
            quantos = aviso_app.avisar(
                actor=ator,
                edital=edital,
                etapa_id=etapa_id,
                assinatura=request.POST.get("assinatura", ""),
                link=link,
                idempotency_key=request.POST.get("chave_idempotencia", ""),
                correlation_id=getattr(request, "correlation_id", ""),
            )
        except DomainError as recusa:
            if recusa.status == 404:
                raise _inexistente() from recusa
            erro = recusa
        else:
            request.session[MENSAGEM] = {
                "tipo": "sucesso",
                "texto": f"{recusas_.plural(quantos, 'aviso posto', 'avisos postos')} na fila, "
                "para quem avalia. O envio sai pelo despacho dos avisos.",
            }
            return redirect("interface:agenda-publicada", edital.id, etapa_id)
    pessoas = aviso_app.situacao(edital, etapa_id)
    recebem = [p for p in pessoas if p.recebe]
    if not recebem or not envio_habilitado():
        # Não há o que confirmar: a agenda publicada diz por quê, no lugar do botão.
        if erro is not None:
            request.session[MENSAGEM] = {"tipo": "erro", "texto": erro.detail}
        return redirect("interface:agenda-publicada", edital.id, etapa_id)
    # Uma mensagem de cada texto: a da programação, e a de quem ficou sem entrevista (227).
    exemplos = {p.situacao == aviso_app.SEM_ENTREVISTA: p for p in reversed(recebem)}
    mensagens = [
        (
            exemplos[sem_entrevista],
            *aviso_app.texto(
                exemplos[sem_entrevista],
                edital=edital,
                etapa=etapa.get("name") or "Etapa",
                link=link,
            ),
        )
        for sem_entrevista in sorted(exemplos)
    ]
    contexto = {
        "edital": edital,
        "processo": edital.processo,
        "etapa": etapa,
        "etapa_id": etapa_id,
        "erro": erro,
        "recebem": recebem,
        "fora": [p for p in pessoas if p.fora],
        "mensagens": mensagens,
        "assinatura": aviso_app.assinatura_do_alcance(recebem),
        "chave_idempotencia": f"ui-{uuid4().hex}",
    }
    return marcar_como_privada(
        render(
            request,
            "interface/agenda_avisar_avaliadores.html",
            contexto,
            status=erro.status if erro is not None else 200,
        )
    )


@require_http_methods(["GET", "POST"])
def remarcar(request, edital_id, etapa_id, inscricao_id):
    """Remarcar uma pessoa, ou agendar quem passou a participar depois (FR-7241, FR-7242).

    **Trocar o dia do seletor não grava**: o botão do dia volta a mesma tela, com o motivo já
    escrito, como os acréscimos da configuração — e o motivo não vai para a URL.
    """
    ator, edital, etapa = _porta(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    agenda, _ato, desvio = _agenda_publicada(edital, etapa_id)
    if desvio is not None:
        return desvio
    inscricao = _inscricao_da_rota(edital, inscricao_id)
    if request.method == "GET" or request.POST.get("ver_dia"):
        contexto = _contexto_da_remarcacao(request, edital, etapa, etapa_id, agenda, inscricao)
        return marcar_como_privada(render(request, "interface/agenda_remarcar.html", contexto))
    chave = _chave_do_horario(request.POST.get("horario"))
    publicado = atos_app.vigente_da_inscricao(agenda, inscricao.id)
    gesto = atos_app.incluir if publicado is None else atos_app.remarcar
    try:
        ato = gesto(
            actor=ator,
            edital=edital,
            etapa_id=etapa_id,
            inscricao_id=inscricao.id,
            banca_id=chave[0] if chave else None,
            inicio=chave[1] if chave else None,
            motivo=request.POST.get("motivo", ""),
            idempotency_key=request.POST.get("chave_idempotencia", ""),
            correlation_id=getattr(request, "correlation_id", ""),
            conflitos_no_horario=programacao_app.conflitos_no_horario,
            # Sem o campo, a tela não anunciou conflito nenhum — e é isso que o comando confere.
            assinatura_dos_conflitos=request.POST.get(
                "assinatura_dos_conflitos", programacao_app.assinatura_dos_conflitos([])
            ),
        )
    except DomainError as recusa:
        if recusa.status == 404:
            raise _inexistente() from recusa
        extra = {"erro": recusa}
        if recusa.code == nomes.CONFLITOS_MUDARAM:
            # A mesma escolha volta com o que ela causa, e com chave nova: a confirmação seguinte é
            # outro ato, sobre o que agora foi dito.
            extra["chave_idempotencia"] = f"ui-{uuid4().hex}"
        if recusa.code == nomes.HORARIO_OCUPADO:
            # A lista mudou: o horário escolhido não vale mais, e a chave da tentativa também não.
            extra["chave_idempotencia"] = f"ui-{uuid4().hex}"
        contexto = _contexto_da_remarcacao(
            request, edital, etapa, etapa_id, agenda, inscricao, **extra
        )
        if recusa.code == nomes.HORARIO_OCUPADO:
            contexto["escolhido"] = ""
            contexto["para"] = ""
        return marcar_como_privada(
            render(request, "interface/agenda_remarcar.html", contexto, status=recusa.status)
        )
    nome = inscricao.nome or inscricao.protocolo
    ligados = envio_habilitado()
    request.session[MENSAGEM] = {
        "tipo": "sucesso",
        "texto": recusas_.incluida(nome, chave[1], avisos=ligados)
        if publicado is None
        else recusas_.remarcada(
            nome, chave[1], ato.praticado_em.astimezone(zona()), avisos=ligados
        ),
    }
    return redirect("interface:agenda-publicada", edital.id, etapa_id)


@require_http_methods(["GET", "POST"])
def cancelar(request, edital_id, etapa_id, inscricao_id):
    """Cancelar o agendamento de quem deixou de participar, com motivo (FR-7243)."""
    ator, edital, etapa = _porta(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    agenda, _ato, desvio = _agenda_publicada(edital, etapa_id)
    if desvio is not None:
        return desvio
    inscricao = _inscricao_da_rota(edital, inscricao_id)
    publicado = atos_app.vigente_da_inscricao(agenda, inscricao.id)
    varias = len(agenda.bancas_em_ordem) > 1
    participacao = leitura.participacao(edital, etapa_id)
    dados = request.POST if request.method == "POST" else {}
    contexto = {
        "edital": edital,
        "processo": edital.processo,
        "etapa": etapa,
        "etapa_id": etapa_id,
        "inscricao": inscricao,
        "horario": _rotulo_do_vigente(publicado, varias) if publicado else "",
        "motivo_da_saida": participacao.motivo(inscricao.id)
        if str(inscricao.id) not in participacao.participantes
        else "",
        "motivo": dados.get("motivo", ""),
        "botao": recusas_.BOTAO_DO_CANCELAMENTO,
        "chave_idempotencia": dados.get("chave_idempotencia") or f"ui-{uuid4().hex}",
    }
    if request.method == "GET":
        return marcar_como_privada(render(request, "interface/agenda_cancelar.html", contexto))
    try:
        atos_app.cancelar(
            actor=ator,
            edital=edital,
            etapa_id=etapa_id,
            inscricao_id=inscricao.id,
            motivo=request.POST.get("motivo", ""),
            idempotency_key=request.POST.get("chave_idempotencia", ""),
            correlation_id=getattr(request, "correlation_id", ""),
        )
    except DomainError as recusa:
        if recusa.status == 404:
            raise _inexistente() from recusa
        contexto["erro"] = recusa
        return marcar_como_privada(
            render(request, "interface/agenda_cancelar.html", contexto, status=recusa.status)
        )
    request.session[MENSAGEM] = {
        "tipo": "sucesso",
        "texto": recusas_.cancelada(inscricao.nome or inscricao.protocolo),
    }
    return redirect("interface:agenda-publicada", edital.id, etapa_id)


@require_http_methods(["POST"])
def reenviar(request, edital_id, etapa_id):
    """Reenviar o aviso de uma pessoa que não saiu (FR-7233): um aviso filho, o mesmo texto.

    O de quem avalia (179, FR-8227) vem do mesmo botão, com o campo que diz de quem é.
    """
    ator, edital, _etapa = _porta(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    aviso_id = request.POST.get("aviso") or ""
    try:
        UUID(aviso_id)
    except ValueError:
        raise _inexistente() from None
    gesto = aviso_app.reenviar if "de_quem_avalia" in request.POST else reenviar_app.reenviar
    try:
        feito = gesto(
            actor=ator,
            edital=edital,
            etapa_id=etapa_id,
            aviso_id=aviso_id,
            idempotency_key=request.POST.get("chave_idempotencia", ""),
            correlation_id=getattr(request, "correlation_id", ""),
        )
    except DomainError as recusa:
        if recusa.status == 404:
            raise _inexistente() from recusa
        request.session[MENSAGEM] = {"tipo": "erro", "texto": recusa.detail}
        return redirect("interface:agenda-publicada", edital.id, etapa_id)
    if gesto is aviso_app.reenviar:
        nome = feito
    else:
        pessoa = feito.destinatarios.select_related("inscricao").first().inscricao
        nome = pessoa.nome or pessoa.protocolo
    request.session[MENSAGEM] = {"tipo": "sucesso", "texto": recusas_.reenviado(nome)}
    return redirect("interface:agenda-publicada", edital.id, etapa_id)
