"""As fixtures da biblioteca de Modelos de Edital (188), visíveis aos testes deste diretório.

Pelo `conftest`, e não por importação em cada módulo: importada, a fixture vira nome do módulo, e o
parâmetro do teste que a usa a sombreia — a regra `F811` do lint acusa cada um.
"""

from tests.fixtures.modelos_de_edital import (  # noqa: F401
    base_rica,
    campus,
    curadora,
    vazio_do_cefor,
    vazio_sem_publicado,
)
