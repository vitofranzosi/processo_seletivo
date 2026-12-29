"""Capturas reais: foto.py <pasta> — cada página do Apoio em cinco larguras, com as medidas."""
import sys, json
from playwright.sync_api import sync_playwright
from hom import *
def contexto(nav, papeis, quem, largura, altura=900):
    g=gestao(papeis,quem); c=nav.new_context(viewport={"width":largura,"height":altura},locale="pt-BR")
    c.add_cookies([{"name":k.name,"value":k.value,"url":BASE} for k in g.jar]); return c,g
