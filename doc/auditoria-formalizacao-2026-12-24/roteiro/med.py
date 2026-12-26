from drv import *
def f(s):
    b=s.inst("Bia"); b.goto(FORM); 
    for n in (3,40): 
        if n==40: b.evaluate("()=>{const a=[...document.querySelectorAll('article')];for(let i=0;i<37;i++)a[a.length-1].after(a[i%3].cloneNode(true))}")
        print("atual",n,b.evaluate("[document.documentElement.scrollHeight,document.querySelectorAll('article').length, document.querySelector('.exportar-da-formalizacao').getBoundingClientRect().top+scrollY]"))
rodar(f)
