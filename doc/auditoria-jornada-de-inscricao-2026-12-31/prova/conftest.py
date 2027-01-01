"""As fixtures da suíte, trazidas para cá: o pytest só as enxerga no conftest da própria árvore."""

from tests.conftest import *  # noqa: F403
from tests.navegador.conftest import navegador  # noqa: F401
