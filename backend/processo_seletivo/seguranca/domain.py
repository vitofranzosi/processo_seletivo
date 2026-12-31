from dataclasses import dataclass, field, replace


@dataclass(frozen=True)
class Actor:
    subject: str
    institution_scope: str
    permissions: frozenset[str] = field(default_factory=frozenset)
    #: Entra na unidade só por integrar comissão, sem papel nenhum nela (249, FR-15203). Não dá nem
    #: tira permissão: recorta a **leitura** aos Processos da pessoa, em `leitura_do_nao_publicado`.
    so_pela_comissao: bool = False

    #: `{processo: permissões}` dos papéis que valem só naquele Processo (259).
    nos_processos: dict[str, frozenset[str]] = field(default_factory=dict, hash=False)
    #: As do Processo que a página mostra. É o que as telas perguntam; o comando não se fia nelas, e
    #: confere o Processo do objeto que altera (`require_permission`).
    aqui: frozenset[str] = field(default_factory=frozenset)

    def no(self, processo_id):
        """O mesmo ator, diante deste Processo: soma o que ele pode só ali."""
        if not self.nos_processos:
            return self
        return replace(self, aqui=self.nos_processos.get(str(processo_id), frozenset()))

    @property
    def is_authenticated(self) -> bool:
        return True

    def can(self, permission: str) -> bool:
        return permission in self.permissions or permission in self.aqui

    def na_unidade(self, permission: str) -> bool:
        """Em todos os Processos da unidade, sem contar o que vale só num deles."""
        return permission in self.permissions

    def em_algum(self, permission: str) -> bool:
        """Na unidade, ou em ao menos um Processo: a pergunta de quem lista vários."""
        return self.can(permission) or bool(self.processos_em_que(permission))

    def processos_em_que(self, permission: str) -> list[str]:
        """Os Processos em que a pode por papel que vale só neles."""
        return [processo for processo, tem in self.nos_processos.items() if permission in tem]
