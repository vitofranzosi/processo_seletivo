import pathlib,re
d=pathlib.Path(__file__).parent; L=lambda n:(d/n).read_text()
depois=L("depois.html").replace("</body>","<script>"+L("app2.js")+"</script></body>")
h='<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Protótipo: equipe do Processo, 2ª rodada</title><style>'+L("casca.css")+L("proto2.css")+"</style></head>"+L("antes.html")+depois+"</html>"
(d/"index2.html").write_text(h); print(len(h))
