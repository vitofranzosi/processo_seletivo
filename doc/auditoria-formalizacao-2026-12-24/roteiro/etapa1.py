exec(open("/private/tmp/claude-501/s/203744916769/scratchpad/aud/entregas.py").read())
T = {"cpf": "CPF.pdf", "historico": "Scan_20261220_0001.pdf", "residencia": "conta de luz.pdf"}
entregar("Alice", {**T, "certidao": "certidao nasc alice.pdf"}); requerimento("Alice")
entregar("Bernardo", {**T, "historico": "IMG_4432 (1).pdf"}); requerimento("Bernardo", nome_do_pai="Pai Fictício")
entregar("Cecília", T); requerimento("Cecília")
entregar("Davi", T)
entregar("Heitor", T); requerimento("Heitor")
entregar("Isadora", {**T, "autodeclaracao": "documento.pdf"}); requerimento("Isadora")
entregar("João", T); requerimento("João")
