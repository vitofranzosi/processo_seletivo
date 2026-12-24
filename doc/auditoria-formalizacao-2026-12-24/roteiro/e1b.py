from a8 import *
def h(s):
    p=s.demo('treino.presidencia'); p.goto(B+M["INF"]); p.locator("details",has=p.locator("summary",has_text="Chamar uma pessoa da fila")).first.evaluate("d=>d.open=true")
    p.locator("input[name=vencimento]:visible").first.fill("2027-01-30T18:00"); p.get_by_role("button",name="Conferir antes de convocar").click(); p.wait_for_timeout(500)
    p.locator("main select:visible").last.select_option(index=1); p.get_by_role("button",name=re.compile("^Convocar Fernando")).click(); p.wait_for_timeout(900); p.wait_for_load_state(); print(p.url[-80:], txt(p)[:500])
rodar(h)
