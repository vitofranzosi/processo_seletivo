"""Arquivos privados que instruem um caso de CPF coincidente."""

import uuid


def caminho_da_evidencia(instancia, _nome_enviado):
    """O caminho nunca carrega CPF, identidade nem nome fornecido pelo candidato."""
    return f"coincidencias/{instancia.solicitacao.caso_id}/{uuid.uuid4().hex}.pdf"


def caminho_da_consulta(instancia, _nome_enviado):
    """O comprovante da consulta segue a mesma política privada da evidência."""
    return f"coincidencias/{instancia.caso_id}/consultas/{uuid.uuid4().hex}.pdf"
