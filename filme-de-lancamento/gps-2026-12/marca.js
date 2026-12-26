'use strict';
/* A marca do GPS: identidade visual, versão B, revisão 02 (proposta para avaliação, de 24/12/2026).
   Gerado de marca/GPS-B-v2.svg, sem tocar no desenho: o caminho em degraus, o ponto de chegada e a
   sigla em curvas. As cores não vêm do arquivo, que é o de fundo claro: o estudo indica, para fundo
   escuro, #57CA73 no caminho, #FF373E no ponto e a sigla em branco (p. 4 de GPS-B-revisao-02.pdf). */
const MARCA = {
  larg: 352.324, alt: 96,
  caminho: 'M9 94.679 V63 Q9 53 19 53 H36 Q46 53 46 43 V23 Q46 13 56 13 H65',
  ponto: [87, 13, 13],
  siglaG: 'translate(118 4) scale(1.0000000)', siglaT: 'translate(-5.645 90.679) scale(0.06005222)',
  sigla: 'M795 20Q586 20 428.5 -72.5Q271 -165 182.5 -336.5Q94 -508 94 -743Q94 -985 186 -1156.5Q278 -1328 435 -1419Q592 -1510 788 -1510Q914 -1510 1022.5 -1473.5Q1131 -1437 1215.5 -1370Q1300 -1303 1353.5 -1211.5Q1407 -1120 1423 -1009H1113Q1097 -1063 1068.5 -1105.5Q1040 -1148 999.5 -1178Q959 -1208 907 -1223.5Q855 -1239 793 -1239Q678 -1239 590 -1181.5Q502 -1124 453 -1014Q404 -904 404 -746Q404 -588 452.5 -477.5Q501 -367 589 -309Q677 -251 797 -251Q905 -251 982 -290Q1059 -329 1100.5 -401.5Q1142 -474 1142 -571L1206 -562H818V-794H1438V-608Q1438 -412 1355 -271.5Q1272 -131 1127 -55.5Q982 20 795 20ZM1610 0V-1490H2191Q2361 -1490 2480 -1425.5Q2599 -1361 2661.5 -1247.5Q2724 -1134 2724 -987Q2724 -839 2660.5 -726.5Q2597 -614 2476.5 -550.5Q2356 -487 2184 -487H1810V-733H2135Q2229 -733 2289.5 -765.5Q2350 -798 2379.5 -855Q2409 -912 2409 -987Q2409 -1062 2379.5 -1118.5Q2350 -1175 2289 -1206.5Q2228 -1238 2134 -1238H1915V0ZM3421 22Q3242 22 3109.5 -33Q2977 -88 2903 -196Q2829 -304 2825 -462H3122Q3128 -387 3167 -336.5Q3206 -286 3271 -261Q3336 -236 3418 -236Q3500 -236 3560.5 -259.5Q3621 -283 3655 -326Q3689 -369 3689 -426Q3689 -477 3658.5 -511.5Q3628 -546 3571 -571Q3514 -596 3432 -615L3268 -656Q3079 -702 2972 -800.5Q2865 -899 2865 -1061Q2865 -1196 2937.5 -1297Q3010 -1398 3136.5 -1454Q3263 -1510 3425 -1510Q3590 -1510 3713 -1453.5Q3836 -1397 3905 -1296.5Q3974 -1196 3976 -1065H3681Q3673 -1155 3604.5 -1204Q3536 -1253 3422 -1253Q3345 -1253 3290 -1231Q3235 -1209 3206.5 -1170Q3178 -1131 3178 -1081Q3178 -1026 3211 -989.5Q3244 -953 3299 -930.5Q3354 -908 3416 -893L3551 -860Q3645 -839 3726 -803Q3807 -767 3868 -714.5Q3929 -662 3962.5 -590Q3996 -518 3996 -424Q3996 -289 3928 -188.5Q3860 -88 3731 -33Q3602 22 3421 22Z',
  verde: '#57CA73', vermelho: '#FF373E', branco: '#ffffff',
};

/* A marca do Ifes Ads, animada, para o fecho. O usuário entregou o vídeo (marca/Ifes-Ads.mp4, fundo
   branco), e não um vetor: tools/marca-ifes-ads.py separa os quadros do branco e lhes dá as cores de
   fundo escuro do estudo da marca do GPS, que é da mesma família. A versão em negativo é adaptação
   deste filme. `fw` × `fh` é o quadro na grade; (`cx`, `cy`) e `larg`, o centro e a largura da marca
   pronta dentro dele. */
const MARCA_ADS = { src: 'marca/ifes-ads-quadros.png', fw: 876, fh: 204, cols: 7, n: 63, fps: 30, cx: 312, cy: 102, larg: 608 };
window.PRE_CARGA = [MARCA_ADS.src];
