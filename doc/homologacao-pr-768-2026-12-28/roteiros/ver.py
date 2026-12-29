import sys
from hom import *
def abrir(papeis, termo, qual=0, quem="silvia.moraes"):
    g=gestao(papeis,quem); r=procurar(g,termo); ls=links(r); return g,r,ls
if __name__=="__main__":
    g,r,ls=abrir(sys.argv[1].split(","),sys.argv[2]); print("LISTA:",r.texto()); print(ls)
    for l in ls[:int(sys.argv[3]) if len(sys.argv)>3 else 1]: print("\nPAGINA",l,"\n",g.get(l).texto())
