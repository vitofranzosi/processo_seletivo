"""Se e quando os dados de uma pessoa já saíram do GPS para quem faz a matrícula (208, D-014).

**Duas portas de saída, e as duas já deixam registro**: o pacote da formalização (`117`) e o arquivo
de matrícula (`031`). O GPS não sabe se a matrícula foi feita; sabe que o que saiu não volta. O
limite que se tira disso é hipótese a validar (PN-5 da `208`), e por isso a leitura mora numa função
só: mudar a resposta muda este arquivo.

**Outra pergunta, outro módulo.** `passagem.py` conta pessoas por situação, para o Edital (`153`);
aqui se pergunta de uma pessoa, e quando.

**A `matriculas` não é importada** — ela é ponta, e `tests/test_matriculas_e_ponta.py` recusa quem a
importe. As gerações chegam pela relação reversa do Edital, que é dado, e não dependência.
"""

from processo_seletivo.formalizacao.application.conjunto import exportacoes_do_edital
from processo_seletivo.requerimentos.models import RequerimentoDeMatricula


def ultima_saida(*, edital, inscricao_id, depois_de=None):
    """O instante da saída mais recente desta inscrição, ou `None`.

    `depois_de` restringe às saídas posteriores a um instante. É o que separa as duas perguntas da
    D-014: a comissão precisa saber de **qualquer** saída, e a oferta do portal só se fecha pela que
    veio **depois do aceite** — o arquivo do resultado definitivo pode incluir quem ainda nem foi
    convocado, e contá-lo fecharia a oferta no instante do aceite.
    """
    saidas = [
        exportacao.exportado_em
        for exportacao in exportacoes_do_edital(edital)
        if any(str(pessoa["inscricao"]) == str(inscricao_id) for pessoa in exportacao.incluidas)
    ]
    # A geração guarda o **requerimento**, e não a inscrição (FR-447 da `031`): são todos os da
    # pessoa, inclusive os sucedidos, porque o que saiu com o anterior saiu do mesmo jeito.
    requerimentos = {
        str(identificador)
        for identificador in RequerimentoDeMatricula.objects.filter(
            inscricao_id=inscricao_id
        ).values_list("id", flat=True)
    }
    if requerimentos:
        saidas.extend(
            gerado_em
            for gerado_em, incluidos in edital.geracoes_de_matricula.values_list(
                "gerado_em", "requerimentos"
            )
            if not requerimentos.isdisjoint(incluidos)
        )
    if depois_de is not None:
        saidas = [saida for saida in saidas if saida > depois_de]
    return max(saidas, default=None)


__all__ = ["ultima_saida"]
