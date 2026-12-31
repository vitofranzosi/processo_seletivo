from django.apps import AppConfig


class RequerimentosConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "processo_seletivo.requerimentos"
    verbose_name = "Requerimento de Matrícula"

    def ready(self):
        """Liga a porta do endereço à base embutida — **o único lugar que conhece as duas pontas**.

        É aqui, e não no domínio, porque a `FR-389` proíbe o domínio de nomear fornecedor. Trocar a
        base por outra implementação é trocar esta linha, e nada mais; enquanto a injeção
        vivesse dentro de `domain/endereco.py`, a troca alcançaria o domínio e a porta seria porta
        só no nome.

        A troca aconteceu uma vez, na `245`: a tabela carregada por comando deu lugar ao arquivo que
        vem com o sistema, e só esta linha mudou.
        """
        from processo_seletivo.requerimentos.domain import endereco
        from processo_seletivo.requerimentos.infrastructure import referencia_embutida

        endereco.registrar_fornecedor(referencia_embutida.buscar)
