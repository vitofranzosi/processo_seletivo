from dataclasses import dataclass, field


@dataclass(frozen=True)
class Actor:
    subject: str
    institution_scope: str
    permissions: frozenset[str] = field(default_factory=frozenset)
    #: Entra na unidade só por integrar comissão, sem papel nenhum nela (249, FR-15203). Não dá nem
    #: tira permissão: recorta a **leitura** aos Processos da pessoa, em `leitura_do_nao_publicado`.
    so_pela_comissao: bool = False

    @property
    def is_authenticated(self) -> bool:
        return True

    def can(self, permission: str) -> bool:
        return permission in self.permissions
