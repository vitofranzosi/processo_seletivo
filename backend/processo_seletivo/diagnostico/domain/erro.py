"""O erro dito sem a mensagem dele (222, FR-12403).

A mensagem de uma exceção repete o que o outro lado respondeu: um servidor de correio devolve a
conta que recusou, um diretório devolve o nome da conta técnica, um driver de banco devolve o
endereço. Nenhum log desta feature pode trazer isso, e por isso **nenhum deles usa
`logger.exception`**, que escreveria a mensagem inteira junto com a pilha.

O que se registra é a classe do erro e o lugar em que ele nasceu — o bastante para achar a causa
no código, e nada do que veio de fora.
"""

import traceback
from pathlib import Path


def sem_mensagem(erro: BaseException) -> str:
    quadros = traceback.extract_tb(erro.__traceback__)
    if not quadros:
        return type(erro).__name__
    ultimo = quadros[-1]
    return f"{type(erro).__name__} em {Path(ultimo.filename).name}:{ultimo.lineno}"
