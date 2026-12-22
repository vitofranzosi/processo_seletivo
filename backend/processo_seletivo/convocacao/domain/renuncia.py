"""A renúncia à vaga pela pessoa convocada: a situação dela, e quando se pode renunciar (208).

**Puro, e um só para a tela e para o comando.** A tela pergunta para decidir se oferece o caminho; o
comando pergunta de novo sob trava, porque entre uma pergunta e a outra a comissão pode ter
registrado um desfecho. Duas regras divergiriam na primeira mudança.

**A situação é derivada, e nunca gravada** (`data-model.md`): coluna exigiria `UPDATE` numa tabela
append-only.
"""

# --- A situação da renúncia ---------------------------------------------------------------------
A_ESPERA = "A_ESPERA"
REGISTRADA = "REGISTRADA"
SEM_EFEITO = "SEM_EFEITO"
SEM_REGISTRO = "SEM_REGISTRO"

# --- Por que a oferta não vale agora ------------------------------------------------------------
DESLIGADA = "desligada"
SEM_CONVOCACAO = "sem_convocacao"
RENUNCIA_EXISTENTE = "renuncia_existente"
PROCESSO_ENCERRADO = "processo_encerrado"
DEPOIS_DA_PASSAGEM = "depois_da_passagem"
MENOR_DE_IDADE = "menor_de_idade"

#: As que a página troca pela orientação de falar com o atendimento; as outras nada mostram.
ORIENTAM_AO_ATENDIMENTO = (DEPOIS_DA_PASSAGEM, MENOR_DE_IDADE)

# --- O estado de cada convocação alcançada ------------------------------------------------------
EM_ABERTO = "EM_ABERTO"
COM_INCLUSAO = "COM_INCLUSAO"

MAIORIDADE = 18


def situacao(*, tornada_sem_efeito, registrada, processo_final):
    """Em qual das quatro situações a renúncia está, na precedência do `data-model.md`."""
    if tornada_sem_efeito:
        return SEM_EFEITO
    if registrada:
        return REGISTRADA
    return SEM_REGISTRO if processo_final else A_ESPERA


def e_menor(nascimento, hoje):
    """Menos de 18 anos na data local do ato (FR-11214, D-019).

    **Sem a data, não é menor**: as inscrições anteriores à `180` não a têm, e recusar todas
    trocaria um caso raro por uma recusa que a tela não saberia explicar.
    """
    if nascimento is None:
        return False
    fez_aniversario = (hoje.month, hoje.day) >= (nascimento.month, nascimento.day)
    return hoje.year - nascimento.year - (0 if fez_aniversario else 1) < MAIORIDADE


def motivo_da_recusa(
    *,
    ligada,
    estados,
    ha_renuncia_valida,
    processo_final,
    nascimento,
    hoje,
    saiu_depois_do_aceite=False,
):
    """O primeiro motivo por que a renúncia não é admitida, ou `""` quando é (contrato, `admissao`).

    `estados` são os das convocações visíveis que a renúncia alcançaria. **A ordem é decisão**: quem
    já renunciou lê a situação da renúncia, e não que o Processo se encerrou.

    `saiu_depois_do_aceite` é a passagem dos dados ao setor da matrícula **posterior** à inclusão: a
    partir dela a desistência envolve quem o GPS não avisa, e só a comissão a registra (FR-11212).
    """
    if ha_renuncia_valida:
        return RENUNCIA_EXISTENTE
    # A chave governa a oferta, e nunca o que já foi confirmado (FR-11282, FR-11283).
    if not ligada:
        return DESLIGADA
    if not estados:
        return SEM_CONVOCACAO
    if processo_final:
        return PROCESSO_ENCERRADO
    if COM_INCLUSAO in estados and saiu_depois_do_aceite:
        return DEPOIS_DA_PASSAGEM
    if e_menor(nascimento, hoje):
        return MENOR_DE_IDADE
    return ""


def declaracao(*, curso, edital):
    """A declaração que a pessoa confirma, palavra por palavra (D-012): a tela e o ato a leem."""
    return (
        f"Declaro que renuncio, de forma definitiva, à vaga em {curso} do Edital {edital}, em "
        "todas as listas desta inscrição, e sei que não poderei desfazer esta renúncia."
    )


__all__ = [
    "A_ESPERA",
    "COM_INCLUSAO",
    "DEPOIS_DA_PASSAGEM",
    "DESLIGADA",
    "EM_ABERTO",
    "MENOR_DE_IDADE",
    "ORIENTAM_AO_ATENDIMENTO",
    "PROCESSO_ENCERRADO",
    "REGISTRADA",
    "RENUNCIA_EXISTENTE",
    "SEM_CONVOCACAO",
    "SEM_EFEITO",
    "SEM_REGISTRO",
    "declaracao",
    "e_menor",
    "motivo_da_recusa",
    "situacao",
]
