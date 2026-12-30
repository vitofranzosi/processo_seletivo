"""Segunda rodada: homônimas, pessoa só com rascunho sem nada, e quem pede código e erra o e-mail por uma letra."""
from hom import *
correio("normal"); nova_rede()
for mail,sem,tel in (("ana.souza@exemplo.test",112233445,"(27) 99811-0001"),("anapsouza@exemplo.test",223344556,"(27) 99811-0002")):
    a=Candidato(mail); a.entrar(); i,req,b=inscrever(a,"SIM02",nome="Ana Paula Souza",semente=sem,tel=tel); anexar(a,b,req[0])
    if mail.startswith("ana."): print(enviar(a,b).path)
c=Candidato("caio.brandt@exemplo.test"); c.entrar(); i,req,b=inscrever(c,"SIM02",nome="Caio Brandt Rosa",semente=334455667); anexar(c,b,req[0]); print(enviar(c,b).path)
Candidato("caio.brant@exemplo.test").pedir()
