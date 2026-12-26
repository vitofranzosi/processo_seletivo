"""O cenário da auditoria da formalização: dois cursos, dez convocados, pelos comandos da aplicação.

Fora do produto: usa a `Montagem` dos cenários de treinamento e só acrescenta o segundo curso, os
documentos da matrícula e o Requerimento. Nada aqui escreve domínio direto no banco.
"""
import copy
from datetime import timedelta
from django.utils import timezone
from processo_seletivo.treinamento import construcao as c, identificadores as ids
from processo_seletivo.treinamento.identificadores import do_molde as d

UNIDADE = "cefor"
#: posição do 1º curso -> posição do 2º
TROCA = {"b1": "71", "a1": "72", "a9": "73", "e1": "74", "e2": "75", "f2": "76", "fa": "77", "fb": "78"}
CURSO = {"INF": "b1", "LOG": "71"}
MARCO = {"INF": "a1", "LOG": "72"}
AMPLA = {"INF": "e1", "LOG": "74"}
PPP = {"INF": "e2", "LOG": "75"}
DOCS = {"identificacao": "61", "historico": "62", "residencia": "63", "autodeclaracao": "64", "cpf": "65", "certidao": "66"}


def _trocar(v):
    if isinstance(v, dict): return {k: _trocar(x) for k, x in v.items()}
    if isinstance(v, list): return [_trocar(x) for x in v]
    if isinstance(v, str) and v.startswith(d("")) and v[-2:] in TROCA: return d(TROCA[v[-2:]])
    return v


def cursos(vagas_inf=5, vagas_log=3):
    inf = c.perfil_de_notas(vagas=vagas_inf)[0]
    log = _trocar(c.perfil_de_notas(vagas=vagas_log)[0])
    inf.update(code="TII", name="Técnico em Informática para Internet — Noturno", locality="Campus Serra",
               description="Curso técnico subsequente, 40 vagas por turma, ingresso em 2027/1.",
               requirements=["Ensino médio completo"])
    log.update(code="TLOG", name="Técnico em Logística — Vespertino", locality="Campus Cariacica",
               description="Curso técnico subsequente, ingresso em 2027/1.", requirements=["Ensino médio completo"])
    for p in (inf, log):
        # a linha geral leva todas as vagas: a cota não é o assunto desta auditoria
        total = p["immediateVacancies"]
        for l in p["vacancyTable"]: l["immediateVacancies"] = total if l["modalityId"] is None else 0
        p["reserveType"] = "LIMITED"
    return [inf, log]


def documentos():
    def doc(pos, chave, nome, ordem, instr="", **x):
        return {"id": d(DOCS[pos]), "key": chave, "name": nome, "instructions": instr, "required": True, "order": ordem, **x}
    na = {"moment": "AT_CALL"}
    return [
        doc("identificacao", "identificacao", "Documento de identificação com foto", 1, "Frente e verso em arquivo único."),
        doc("cpf", "cpf", "CPF", 2, "Dispensado se o número constar do documento de identificação.", **na),
        doc("historico", "historico", "Histórico escolar e certificado do ensino médio", 3, "Frente e verso.", **na),
        doc("residencia", "residencia", "Comprovante de residência", 4, "Emitido nos últimos três meses.", **na),
        {**doc("certidao", "certidao", "Certidão de nascimento ou casamento", 5, **na), "required": False},
        doc("autodeclaracao", "autodeclaracao", "Autodeclaração étnico-racial", 6, "Conforme o Anexo.", modalityId=d("75"), profileId=d("71"), **na),
    ]


class Montagem(c.Montagem):
    curso = "INF"

    def id(self, x):
        x = x[-2:] if len(x) == 36 else x
        if self.curso == "LOG": x = TROCA.get(x, x)
        return ids.identificador(self.unidade, self.codigo, self.rodada, x)

    def chave(self, passo):
        return super().chave(f"{self.curso}-{passo}")
