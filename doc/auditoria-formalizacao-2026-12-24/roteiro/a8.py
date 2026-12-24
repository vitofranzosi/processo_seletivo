from conf import *
def desfechar(p, q, esp, fund):
    p.goto(url(q, "")); d = p.locator("details", has=p.locator("summary", has_text="Registrar desfecho")).first
    d.evaluate("d=>d.open=true"); fm = p.locator("main form", has=p.locator("select[name=especie]")).filter(has=p.get_by_role("button", name="Registrar desfecho")).first
    fm.locator("select[name=especie]").select_option(esp); fm.locator("[name=fundamento]").fill(fund); fm.get_by_role("button", name="Registrar desfecho").click(); p.wait_for_timeout(500); p.wait_for_load_state()
    b = p.locator("main button", has_text=re.compile("^Registrar ")).filter(visible=True)
    if "conferir-o-texto" in p.url or p.locator("#conferir-o-texto").count(): b.first.click(); p.wait_for_timeout(700); p.wait_for_load_state()
    print(q, esp, p.url[-60:], "|", " / ".join(x.inner_text() for x in p.locator("main .sucesso, main .erro, main [role=alert], main [role=status]").all())[:300]); return p
def f(s):
    em = next(x["email"] for x in I["pessoas"] if x["nome"].startswith("Bernardo")); c = s.candidato(em); c.goto(f"{B}/selecoes/inscricoes/{P['Bernardo']['insc']}/convocacao")
    from django.conf import settings
    sys.path.insert(0, "/Users/saymoncastro/Projetos/processo_seletivo/.claude/worktrees/auditoria-formalizacao-gps-b8fb56/backend")
    import processo_seletivo.treinamento.construcao as k
def g(s):
    p = s.demo("treino.presidencia"); print("Bernardo v2", conferir(p, "Bernardo")); foto(p, "11-bernardo-versoes")
    desfechar(p, "Alice", "ACEITE", "Documentos conferidos e Requerimento enviado."); foto(p, "12-aceite-alice"); print(txt(p)[:900])
    for q in ("Bernardo", "Heitor", "Isadora"): desfechar(p, q, "ACEITE", "Documentos conferidos e Requerimento enviado.")
    desfechar(p, "João", "INDEFERIMENTO", "Não comprovou a conclusão do ensino médio."); desfechar(p, "Estela", "DESISTENCIA_EXPRESSA", "Por e-mail, em 23/12/2026: conseguiu vaga em outro curso.")
if __name__ == "__main__": rodar(g)
