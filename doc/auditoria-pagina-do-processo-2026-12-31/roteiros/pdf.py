import base64,io,os
from PIL import Image
from playwright.sync_api import sync_playwright
D='/tmp/auditoria/proc/fotos/'
O=os.path.abspath('../doc/auditoria-pagina-do-processo-2026-12-31')
def im(n,cel=False,alt=None,larg=1100,todo=False):
    i=Image.open(D+n+('-cel' if cel else '')+'.png').convert('RGB')
    if cel: i=i.crop((0,250,i.width,min(i.height,alt or i.height)))
    elif not todo: i=i.crop((384,84,i.width,min(i.height,alt or i.height)))
    i.thumbnail((larg,9000)); b=io.BytesIO(); i.save(b,'JPEG',quality=86)
    return '<img src="data:image/jpeg;base64,'+base64.b64encode(b.getvalue()).decode()+'">'
def par(t,n,a1=None,a2=None,cap=''):
    return f'<section class="par"><h3>{t}</h3>{f"<p>{cap}</p>" if cap else ""}<div class="dois"><figure><figcaption>Hoje</figcaption>{im("antes-"+n,alt=a1)}</figure><figure><figcaption>Proposta</figcaption>{im("depois-"+n,alt=a2)}</figure></div></section>'
def cel(n,q,a): return f'<figure><figcaption>{q}</figcaption>{im(n,True,a,520)}</figure>'
html=f'''<!doctype html><html lang="pt-BR"><meta charset="utf-8"><style>
@page{{size:A4 landscape;margin:11mm 12mm}}body{{font:10.3pt/1.42 -apple-system,"Helvetica Neue",Arial,sans-serif;color:#1c1c1c;margin:0}}
h1{{font-size:19pt;margin:0 0 2mm}}h2{{font-size:14pt;margin:0 0 2.5mm}}h3{{font-size:11pt;margin:0 0 1.5mm}}p{{margin:0 0 2mm}}
.pg{{break-after:page}}.pg:last-child{{break-after:auto}}.dois{{display:grid;grid-template-columns:1fr 1fr;gap:6mm;align-items:start}}.quatro{{display:grid;grid-template-columns:repeat(6,1fr);gap:4mm;align-items:start}}
figure{{margin:0}}figcaption{{font-weight:600;font-size:9pt;color:#555;margin-bottom:1mm}}img{{width:100%;border:.3mm solid #c8c8c8;display:block}}
table{{border-collapse:collapse;width:100%;font-size:9.4pt}}th,td{{text-align:left;vertical-align:top;padding:1.5mm 2.2mm;border-bottom:.25mm solid #d5d5d5}}th{{background:#f1f3f1}}td.n{{white-space:nowrap;text-align:right}}ul{{margin:0 0 2mm;padding-left:5mm}}li{{margin-bottom:1mm}}.par{{margin-bottom:3.5mm;break-inside:avoid}}small{{color:#555}}</style><body>
<div class="pg"><h1>A página do Processo Seletivo: avaliação e protótipo</h1>
<p><strong>A crítica procede.</strong> Num Processo recém-criado sem Elaborador, a página gasta 201 palavras para dizer uma coisa, repete “em elaboração” cinco vezes e só chega aos Editais a 824 pixels do topo. A proposta diz o mesmo com 64 palavras, e os Editais sobem para 410. Nos Processos ativos o ganho é menor, e está sobretudo na ordem e no espaço. Nada foi alterado no produto.</p>
{par("Processo recém-criado, sem Elaborador, visto pelo gestor do campus","1-campus-gestor",None,1100)}</div>
<div class="pg"><h2>Antes da publicação</h2><div class="dois"><div>
<section class="par"><h3>Com equipe permanente: hoje</h3>{im("antes-2-cefor-gestor",alt=1040)}</section><section class="par"><h3>Proposta</h3>{im("depois-2-cefor-gestor",alt=750)}</section></div><div>
<section class="par"><h3>Aberto por quem elabora: proposta</h3>{im("depois-3-elaborador",alt=590)}</section>
<section class="par"><h3>Aguardando homologação, sem Homologador: hoje</h3>{im("antes-4-revisao-campus",alt=720)}</section><section class="par"><h3>Proposta</h3>{im("depois-4-revisao-campus",alt=520)}</section></div></div>
<p><strong>Um defeito que a revisão mostrou:</strong> com o Edital já enviado para homologação, a página de hoje diz que “o próximo passo é compor e publicar o Edital”, e não avisa que ninguém pode homologar. A mesma orientação passa a valer nas três etapas: elaborar, homologar e publicar.</p></div>
<div class="pg"><h2>Processo ativo</h2>{par("Quatro Editais, com pendências e marcos","6-quatro",1640,1330,"O trabalho e a atenção ficam juntos à esquerda, e os marcos, à direita. Hoje a direita fica vazia sob a atenção. A linha de cada Edital não muda.")}</div>
<div class="pg"><h2>Processo ativo com presidência por definir, e Processo encerrado</h2>{par("Pendências reais e inscrições abertas","5-ativo-gestor",1200,1200)}
<div class="dois"><figure><figcaption>Encerrado, hoje</figcaption>{im("antes-7-encerrado",alt=780)}</figure><figure><figcaption>Encerrado, proposta</figcaption>{im("depois-7-encerrado",alt=560)}</figure></div></div>
<div class="pg"><h2>No celular, a 390 pixels</h2><div class="quatro">{cel("antes-1-campus-gestor","Sem Elaborador, hoje",3130)}{cel("depois-1-campus-gestor","Proposta",1790)}{cel("depois-3-elaborador","Quem elabora",1300)}{cel("depois-2-cefor-gestor","Equipe permanente",1690)}{cel("antes-5-ativo-rico","Três Editais, hoje",3130)}{cel("depois-5-ativo-rico","Proposta",3130)}</div></div>
<div class="pg"><h2>O que muda e com qual decisão anterior conflita</h2><table><tr><th style="width:25%">Hoje</th><th style="width:36%">Proposta</th><th>Conflito e consequência</th></tr>
<tr><td>“Onde estamos”, “Situação administrativa” e a contagem no título</td><td>A situação fica no selo, e a contagem, no título dos Editais. As inscrições viram uma linha, só depois da primeira publicação.</td><td>FR-5301, FR-5302, FR-5321 e UX-441 da 147. Sai o desenho igual ao topo da página do Edital, que lá continua fazendo sentido: o Edital tem fases, e o Processo não.</td></tr>
<tr><td>Parágrafo que enumera classificação, sorteio, matrícula etc.</td><td>Uma linha, só no Processo ativo: “Os demais atos ficam em cada Edital, e o que é da sua comissão, em Minhas atividades”.</td><td>FR-5303 da 147. A enumeração nasceu para ninguém tomar a faixa por fila completa (129). A linha curta mantém esse aviso, e a lista por extenso continua na Lista de Processos.</td></tr>
<tr><td>“Precisa de atenção” sem ocorrências</td><td>Some antes da publicação e depois do fim. <strong>No Processo ativo, vira uma linha</strong>, e não some.</td><td>FR-5318 da 147. A regra de origem (038 e 045) pede que a ausência seja dita, para não parecer que a página falhou, e diz só o que a pessoa alcança. Sumir de todo perderia isso.</td></tr>
<tr><td>“Próximos marcos” vazio</td><td>Some.</td><td>FR-5319 da 147. Sem perda: não há marco antes do cronograma publicado.</td></tr>
<tr><td>Falta de presidência antes da publicação</td><td>Sai daqui. Publicado o Edital, o Processo fica ativo e “Constituir a comissão” aparece como próximo passo.</td><td>Nenhum: é a FR-15112 da 248, que já existe.</td></tr>
<tr><td>Atos do Processo com título, botão e grupo</td><td>Um grupo recolhido, com tudo dentro.</td><td>FR-5306 e FR-5307 da 147. “Ativar” fica a um clique a mais, e o aviso de impedido, dentro do grupo. Publicar o Edital já ativa o Processo.</td></tr>
<tr><td>Orientação só no Edital em elaboração</td><td>Também para homologar e publicar. Dezesseis Editais em elaboração viram uma frase, e não a do primeiro.</td><td>FR-16405 da 260: é ampliada, e o texto muda.</td></tr></table>
<h3 style="margin-top:4mm">Onde penso diferente das sugestões</h3><ul>
<li><strong>Homologador e Publicador que faltam continuam ditos, em meia frase.</strong> O gestor do campus pede tudo a uma pessoa só. Sem a frase, ele pediria três vezes.</li>
<li><strong>Sem verde nem laranja como sinal de estado.</strong> Só a falta que para o trabalho leva o traço âmbar que a linha do Edital já usa. O vermelho sai: no GPS ele é de erro, recusa e cancelamento.</li>
<li><strong>Com a equipe completa, não há botão “Ver equipe”.</strong> O mesmo caminho está no topo, e o gestor não tem o que fazer ali.</li></ul></div>
<div class="pg"><h2>Medidas, custo e o que falta decidir</h2><div class="dois"><div><table><tr><th>Cenário (1366 px)</th><th>Palavras</th><th>Distância até os Editais</th></tr>
<tr><td>1. Sem Elaborador</td><td class="n">201 → 64</td><td class="n">824 → 410 px</td></tr><tr><td>2. Equipe permanente</td><td class="n">188 → 43</td><td class="n">760 → 342 px</td></tr><tr><td>3. Quem elabora</td><td class="n">108 → 25</td><td class="n">536 → 314 px</td></tr><tr><td>4. Aguardando homologação</td><td class="n">173 → 39</td><td class="n">676 → 342 px</td></tr><tr><td>5. Ativo, três Editais</td><td class="n">355 → 275</td><td class="n">999 → 615 px</td></tr><tr><td>5. Ativo, com pendências abertas</td><td class="n">312 → 249</td><td class="n">885 → 838 px</td></tr><tr><td>6. Quatro Editais</td><td class="n">420 → 353</td><td class="n">1.095 → 695 px</td></tr><tr><td>6. Trinta e um Editais</td><td class="n">1.067 → 995</td><td class="n">1.116 → 970 px</td></tr><tr><td>7. Encerrado</td><td class="n">144 → 33</td><td class="n">718 → 230 px</td></tr></table>
<p style="margin-top:2mm"><small>No celular, a distância até os Editais vai de 1.221 para 588 px no cenário 1, e de 1.559 para 1.266 px no Processo ativo com três Editais. Nenhuma das 34 telas rola de lado.</small></p>
<p><strong>Nenhum caminho se perde.</strong> Comparei os links de cada cenário. O único que sai é “Minhas atividades”, antes da publicação e depois do fim, e ele continua na barra lateral.</p></div><div>
<h3>Custo</h3><p>Um modelo de página, a folha dela e a leitura de quem pode cada etapa, que já existe. Sem permissão, tabela, consulta nova por Edital ou componente novo. Rodei 256 testes de hoje contra o protótipo: 230 passam e 26 contrariam a proposta, por texto ou por posição. Eles seriam reescritos junto com os requisitos da tabela anterior.</p>
<h3>Cuidado para a implementação</h3><p>Com o Edital homologado, “Quem publica” precisa tirar quem enviou e homologou, porque essa pessoa não pode publicá-lo. O protótipo ainda não faz isso.</p>
<h3>Os textos da concessão de acessos</h3><ul><li><strong>“Num Processo Seletivo só” → “Em um Processo Seletivo específico”:</strong> concordo. É o nome que a lista de acessos já usa.</li><li><strong>“Apenas neste Processo Seletivo”:</strong> não precisa. Depois da escolha, a página já diz “Só no Processo PS-2027-062”.</li><li><strong>“Mudar onde vale” → “Alterar alcance”:</strong> eu manteria. A pergunta é “Onde pode atuar?”, e “alcance” não aparece na tela.</li></ul>
<h3>A diretriz para o GPS inteiro</h3><p>Concordo, com um limite: esconder o que ainda não se aplica é diferente de calar o que o sistema não sabe. Eu a escreveria nas instruções do projeto como critério de revisão de cada tela que for tocada, sem uma varredura geral.</p>
<h3>Decisões suas</h3><ul><li>Implementar esta versão, num PR próprio, depois do 825.</li><li>Aceitar que os atos do Processo fiquem todos recolhidos, inclusive “Ativar”.</li></ul></div></div></div></body></html>'''
open(S:='/tmp/auditoria/proc/av.html','w').write(html)
with sync_playwright() as p:
    b=p.chromium.launch(); g=b.new_page(); g.goto('file://'+S); g.pdf(path=O+'/pagina-do-processo-avaliacao.pdf',prefer_css_page_size=True,print_background=True)
