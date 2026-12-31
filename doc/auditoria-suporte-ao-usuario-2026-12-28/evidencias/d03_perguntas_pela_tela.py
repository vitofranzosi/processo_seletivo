"""As 29 perguntas da auditoria, repetidas pela tela: o termo é o que viria no e-mail."""
import html, re, sys
from pathlib import Path
P=Path(__file__).parent; sys.path.insert(0,str(P))
from foto import cliente
from sup import sql
A="/gestao/apoio-ao-atendimento/"
COD=(P/"codigo_erro").read_text(); PROT=sql("select protocolo from inscricoes_inscricao where email='helena.prado@exemplo.test'")[0]["protocolo"]
REC=sql("select protocolo from recursos_recurso limit 1")[0]["protocolo"]
c={p:cliente(p,s) for p,s in (("apoio","silvia.moraes"),("gestor","gustavo.nogueira"))}
def visivel(r):
    t=re.search(r"<main.*?</main>",r.content.decode(),re.S).group(0)
    return re.sub(r"\s+"," ",html.unescape(re.sub(r"<[^>]+>"," ",re.sub(r"<(script|style).*?</\1>"," ",t,flags=re.S))))
def perguntar(n,q,termo,espera,papel="apoio",escolher=None,extra=""):
    k=c[papel]; k.post(A,{"termo":termo}); lista=k.get(A).content.decode()
    links=re.findall(rf'href="({A}(?:pessoas|enderecos|codigos|equipe)/[^"]+)"',lista)
    gestos=1
    if not links: print(f"{n:>2} SEM ACHADO  {q}"); return
    alvo=next((l for l in links if escolher and escolher in l),links[0]); pag=visivel(k.get(alvo+extra)); gestos=2
    faltam=[e for e in espera if not re.search(e,pag)]
    print(f"{n:>2} {'ok   ' if not faltam else 'FALTA'} {gestos} gestos, {len(links)} achado(s) | {q} | por: {termo}"+(f" | FALTOU {faltam}" if faltam else ""))
ber="cefor-c26r1p02@treinamento.exemplo.test"
perguntar(1,"Não estou recebendo o código",ber,["Há impedimento provável","Recusada pelo servidor","99999-0002"])
perguntar(2,"Tento entrar e não consigo","igor.sales",["Errou o código 5 vezes, e ele foi cancelado","antes de passar 1 minuto","digitado errado"])
perguntar(3,"Digitei meu e-mail errado","rita.prates",["Possível erro de digitação","@gmail.com"])
perguntar(4,"Perdi o acesso ao e-mail",ber,["Há impedimento provável","Sem o e-mail, ela não recebe o código"])
perguntar(5,"Fiz a inscrição e não aparece","davi.leme@exemplo.test",["Começada e não enviada","Pode enviar a inscrição até","Ainda falta"])
perguntar(6,"Não recebi o comprovante",PROT,["confirmação por e-mail não saiu","O comprovante está no portal","Reenviar a confirmação"],"gestor")
perguntar(7,"Deu erro na inscrição","Helena Prado",["Falha do sistema",COD,"Faltava documento"])
perguntar(8,"Tentei enviar antes do encerramento","helena.prado@exemplo.test",["Tentou enviar a inscrição Não concluído \d\d/\d\d/\d{4} \d\d:\d\d:\d\d","Faltava marcar as declarações"])
perguntar(9,"Não consegui anexar","helena.prado@exemplo.test",["O arquivo era uma imagem, e não um PDF","passava do limite de tamanho.*11,0 MB"])
perguntar(10,"Enviei um documento e não aparece","davi.leme@exemplo.test",["Removeu um documento","Anexou um documento"])
perguntar(11,"Substituí: qual foi recebido","helena.prado@exemplo.test",["Anexou um documento.*5 KB.*Anexou um documento.*3 KB"])
perguntar(12,"Não vejo minha classificação","cefor-c09r1p06@treinamento.exemplo.test",["Ver o percurso na seleção"],"gestor")
perguntar(13,"Minha classificação está errada","cefor-c09r1p06@treinamento.exemplo.test",["Ver o percurso na seleção"],"gestor")
perguntar(14,"Não consigo recorrer","cefor-c08r1p06@treinamento.exemplo.test",["Tentou recorrer","sem fundamentação","Pode recorrer até|Não há prazo de recurso"])
perguntar(15,"Não recebi minha convocação",ber,["Aviso: convocação publicada","Recusada pelo servidor","Está convocada"])
perguntar(16,"Não aparece aceitar a vaga",ber,["precisa atender até"])
perguntar(17,"Requerimento preenchido e nada avançou",ber,["Requerimento de Matrícula"])
perguntar(18,"Entreguei e sigo com pendência","cefor-c12r1p01@treinamento.exemplo.test",["convocad","Enviou um documento da convocação|Abrir a ficha|convocação"])
perguntar(19,"Minha tarefa não aparece","treino.avaliacao1",["O que depende dela agora","Alocação à Etapa","desde"])
perguntar(20,"Sou gestor e não consigo","paulo.presidente",["O que ela tem, e desde quando","Conceder papel é de quem"])
r=visivel(c["apoio"].get(f"{A}codigos/{COD}")); print("21", "ok   " if all(x in r for x in ("O sistema falhou em","Para a infraestrutura","Helena")) else "FALTA","| Erro inesperado | por:",COD)
print("22", "ok   " if "outra pessoa teve" in r else "FALTA", "| Vários relatam o mesmo | página do código conta as outras pessoas")
perguntar(23,"Recebi e-mail de seleção em que não me inscrevi","rita.prates@gmial.com",["não se sabe de quem ele é"])
perguntar(24,"Meu nome ou CPF está errado","helena.prado@exemplo.test",["CPF \*\*\*","Não|Pode cancelar"])
perguntar(25,"Tenho duas contas","azevedo",["principal"]) 
perguntar(26,"Cancelei sem querer","lia.brandao@exemplo.test",["Cancelada","Cancelou a inscrição"])
perguntar(27,"Não recebi o aviso de cancelamento","lia.brandao@exemplo.test",["Aviso de cancelamento da inscrição"])
perguntar(28,"Meu e-mail mudou","helena.azevedo@exemplo.test",["helena.azevedo@exemplo.test principal","Trocou o e-mail principal"])
print("29 fora da tela | O prazo mudou | Histórico público do Edital, como antes")
perguntar("+","Pelo protocolo do recurso",REC,["Recorreu"])
