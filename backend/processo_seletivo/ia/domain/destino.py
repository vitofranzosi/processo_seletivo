"""Para onde o GPS pode mandar pergunta e chave (252, FR-15604, FR-15605).

**A lista fica no código e na implantação, e não na interface.** Quem administra escolhe o endereço
dentro dela. Uma sessão de administrador tomada não aponta o serviço para uma máquina de fora: o
destino não autorizado é recusado antes de qualquer pedido, e não recebe nem a chave nem a pergunta.
"""

from __future__ import annotations

import ipaddress
from urllib.parse import urlsplit

from django.conf import settings

DOMINIO_INSTITUCIONAL = "ifes.edu.br"


class DestinoRecusado(ValueError):
    """O endereço não pode ser usado; a mensagem é para quem o digitou."""


def _em_producao():
    return bool(getattr(settings, "AMBIENTE_DE_PRODUCAO", False))


def _autorizados():
    return tuple(getattr(settings, "IA_DESTINOS_AUTORIZADOS", ()))


def do_ifes(servidor: str) -> bool:
    """Se o nome é do Ifes. Compara o rótulo inteiro: `falsoifes.edu.br` não é."""
    servidor = (servidor or "").lower().rstrip(".")
    return servidor == DOMINIO_INSTITUCIONAL or servidor.endswith(f".{DOMINIO_INSTITUCIONAL}")


def _origem(partes) -> str:
    return f"{partes.scheme}://{partes.netloc.lower()}"


def servidor_autorizado(servidor: str) -> bool:
    """Se um nome de servidor é do Ifes ou foi autorizado pela implantação."""
    servidor = (servidor or "").lower()
    nomes = {(urlsplit(item).hostname or "") if "://" in item else item for item in _autorizados()}
    return do_ifes(servidor) or servidor in nomes


def normalizar(endereco: str) -> str:
    """O endereço conferido, sem barra nem `/v1` no fim, ou `DestinoRecusado`.

    `http` só passa fora de produção e com a origem autorizada **por extenso** — é o caminho do
    serviço simulado dos testes, e nunca de uma chave de verdade em claro na rede.
    """
    endereco = (endereco or "").strip()
    try:
        partes = urlsplit(endereco)
        servidor, _ = (partes.hostname or "").lower(), partes.port
        # O que o cliente HTTP não saberia escrever: um nome com dois pontos seguidos ou com um
        # pedaço longo demais, e um caminho com acento. `UnicodeError` é um `ValueError`.
        servidor.encode("idna")
        partes.path.encode("ascii")
    except ValueError:
        raise DestinoRecusado("O endereço não é válido.") from None
    if partes.scheme not in ("https", "http") or not servidor:
        raise DestinoRecusado("Informe o endereço completo, começando por https://.")
    if partes.username or partes.password or partes.query or partes.fragment:
        raise DestinoRecusado(
            "Informe só o endereço do serviço, sem usuário, senha ou parâmetros. A chave tem campo "
            "próprio."
        )
    origem = _origem(partes)
    por_extenso = origem in _autorizados()
    if partes.scheme == "http" and (_em_producao() or not por_extenso):
        raise DestinoRecusado("A conexão precisa ser segura: use um endereço https://.")
    if not (por_extenso or servidor_autorizado(servidor)):
        raise DestinoRecusado(
            "Este endereço não é do Ifes. O GPS só envia perguntas e chave a endereços "
            f"terminados em {DOMINIO_INSTITUCIONAL}."
        )
    caminho = partes.path.rstrip("/").removesuffix("/v1").rstrip("/")
    return origem + caminho


def interno(servidor: str) -> bool:
    """Se o nome é de rede interna: endereço privado, ou nome que não existe na internet."""
    try:
        return ipaddress.ip_address(servidor).is_private
    except ValueError:
        return "." not in servidor or servidor.endswith((".local", ".internal", ".svc"))


def servidor_de(endereco: str) -> str:
    return (urlsplit(endereco).hostname or "").lower()


def origem_de(endereco: str) -> str:
    """A origem — esquema, servidor e porta — a que uma chave fica presa (FR-15614)."""
    return _origem(urlsplit(endereco))
