# Parecer: digitalizar documentos pelo navegador do celular

*01/01/2027. Estudo e prova de conceito: nada do GPS mudou.*

## A resposta

**Dá para digitalizar com qualidade dentro do navegador, sem aplicativo e sem enviar a foto a ninguém.** A pessoa fotografa, e o próprio celular acha a folha, recorta, endireita, clareia e monta o PDF. O servidor do GPS continua a receber só PDF.

**Funcionou no primeiro celular de verdade.** Você testou num iPhone, com um documento de duas páginas de cabeçalho cinza: as duas saíram inteiras, retas e legíveis, mesmo com o papel amassado e outra folha por perto. É um aparelho e um documento. Os números abaixo são de computador, com documentos fictícios e fotos simuladas, e **falta um Android simples**.

![Foto original e os PDFs das alternativas A, B e C](estudo-digitalizacao-pelo-celular-2027-01-01/comparacao.jpg)

*Da esquerda para a direita: a foto, a alternativa A, a B e a C. Os arquivos estão em [exemplos](estudo-digitalizacao-pelo-celular-2027-01-01/exemplos/).*

## As três alternativas

Mediana ou total em 374 fotos simuladas com a folha no quadro: 17 documentos, 11 condições.

| | A. Foto simples | B. Foto com recorte | C. Câmera ao vivo |
|---|---|---|---|
| O que a pessoa faz | fotografa | fotografa | aponta, e a captura é automática |
| Palavras que um leitor automático reconhece | 83,8% | **88,6%** | 77,2% a 88,0%, conforme a câmera |
| Quanto da página é documento | 54% | **99%** | 99% |
| Recortou | não se aplica | 314 de 374 | 314 a 316 de 374 |
| Na dúvida, deixou a foto inteira e avisou | não se aplica | 60 de 374 | 58 a 60 de 374 |
| **Perdeu conteúdo sem avisar** | 0 | **2 de 374** | 1 a 2 de 374 |
| Tamanho da página | 227 KB | 204 KB | 69 a 214 KB |
| O que o celular baixa, uma vez | quase nada | 1,7 MB | 1,7 MB |

Na C, medi a mesma foto reduzida à definição de três câmeras de vídeo. É o melhor caso dela: vídeo de verdade perde mais.

**A captura automática funcionou** em 16 de 16 vídeos simulados, entre meio e um segundo depois de a folha parar. E não disparou em nenhum dos 10 em que não devia: mesa vazia, folha cortada, escuro, movimento, mão trêmula.

## O ganho real sobre a foto simples

**Não é a legibilidade, na maioria dos casos.** Com a foto tirada de perto e com luz, A e B leem igual: 99,5% e 99,6%. A diferença de leitura vem quase toda da foto tirada de longe: 39% contra 82%.

O ganho está em **quem analisa**. Com a foto simples, quase metade da página é mesa, a folha sai torta e a sombra fica. Com o recorte, a comissão recebe uma página reta, inteira e do tamanho certo, sem o que havia em volta na casa da pessoa.

Nenhuma das três salva foto tremida: ali a leitura cai para cerca de 5%. O protótipo percebeu o tremido em 30 de 34 e pediu outra foto.

## O risco que mais pesa

![As duas falhas sem aviso](estudo-digitalizacao-pelo-celular-2027-01-01/falhas.jpg)

*Papel timbrado curvo, que perdeu a faixa do topo, e crachá de duas cores, que perdeu a metade verde.*

São documentos com **faixa escura até a borda**: o programa toma a divisa das cores pelo fim da folha. A revisão independente achou esse defeito. Antes da correção, ele cortava 14 de cada 22 fotos de papel timbrado. Depois dela, restaram os dois casos acima.

Em toda página, o protótipo pergunta se o documento está inteiro e legível. **Quem confirma é a pessoa.** Quando o programa tem dúvida, mostra também a foto com o recorte marcado. Mostrá-la sempre ajudaria a perceber os dois casos acima, mas confunde quem só quer conferir a página: **você decidiu mostrá-la só na dúvida**, e esses casos dependem de a pessoa notar que falta um pedaço.

O clareamento preservou carimbo, marca d'água e cor nas fotos medidas. Cartão escuro com letra branca fica com as cores da foto, porque clarear apagaria a letra. Nada usa inteligência generativa: nenhum ponto é inventado.

## Recomendação

**Adotar a B, em dois passos, com a A dentro dela.**

1. **Primeiro, a foto que vira PDF**, com a conferência e várias páginas. Já derruba a barreira do candidato e não depende de biblioteca nenhuma. É a solução intermediária suficientemente boa.
2. **Depois, o recorte automático**, com o ajuste à mão. Quando ele duvida, vale o passo 1.

**A C fica para depois.** Ela impressiona, mas a câmera ao vivo costuma ter menos definição que a foto. Num vídeo comum (1080 pontos de largura), a letra pequena perde: 96% de leitura contra 99,6%, e 8% contra 82% de longe. Também pede permissão de câmera, e é mais uma coisa a falhar. Onde o navegador entrega a foto do sensor, ela pode empatar com a B, e só um celular dirá.

## Suas perguntas

| Pergunta | Resposta |
|---|---|
| Conseguimos digitalização automática de qualidade no navegador? | Sim. As medidas dizem, e o teste no iPhone confirmou. |
| Qual o melhor equilíbrio? | A B, com a foto inteira como saída na dúvida. |
| Qual o ganho sobre a foto em PDF? | Página limpa e reta para a comissão. Leitura igual de perto e muito melhor de longe. |
| Atende celular simples? | **Não sei ainda.** A memória usada é de 4% a 28% maior que a da foto simples, e o processamento leva menos de um segundo num processador reduzido de computador. Isso não representa um Android de entrada. |
| Vale antes do primeiro edital? | O passo 1, sim, se o teste no celular for bem. O passo 2 entra quando as duas pendências abaixo fecharem. O lançamento não depende de nenhum. |
| Há solução intermediária? | Sim: o passo 1. |
| Quando pedir o PDF original? | Quando ele já existe: documento com assinatura digital, diploma digital, certidão emitida pela internet, conta baixada do site. A foto perde a assinatura e a validação. |

## O que precisa fechar antes de ir ao produto

1. **Teste num Android simples** (você), dez minutos. O iPhone já passou. Roteiro abaixo.
2. **Origem do modelo** (instituição): o programa é livre (licença MIT), e o modelo que acha a folha também se declara MIT. Mas ele foi treinado, entre outras, com imagens liberadas só para pesquisa. Se o uso institucional é permitido, é pergunta jurídica, que eu não respondo. O passo 1 não depende disso.
3. **Edital que exija "digitalizado"** num sentido que a foto não cumpra (instituição).

## Como testar no seu celular

O protótipo roda no seu computador, e o celular o abre pelo Wi-Fi. Nada vai para a internet, e ele só entrega as próprias telas: não há para onde enviar arquivo.

1. Neste computador, com o celular no mesmo Wi-Fi, rode `uv run doc/estudo-digitalizacao-pelo-celular-2027-01-01/servir.py --celular`. Aparece um QR Code.
2. Aponte a câmera do celular para ele e abra o endereço.
3. O celular avisa que não conhece o certificado. É esperado, porque ele nasce nessa hora. No iPhone: "Mostrar detalhes" e "visitar este site". No Android: "Avançado" e "Continuar".
4. Use só papel sem dados pessoais. Teste as três alternativas, com boa luz, com sombra e de longe.
5. No fim, abra "Medidas deste aparelho", copie e cole na conversa. Vão o tempo e a definição da câmera, sem imagem nenhuma.

O iPhone abriu o protótipo com esse certificado. Se a página não abrir em outro aparelho, a rede pode isolar os aparelhos: use o roteador do próprio celular. Se só a câmera ao vivo não abrir, A e B continuam testáveis.

## Custo

- **Implementação:** uma sessão minha de algumas horas para cada passo, com testes e CI. O que demora é o teste com pessoas e a resposta da instituição.
- **Mudança no GPS:** só no portal. Servidor, banco, regra "somente PDF" e tela da comissão ficam como estão.
- **Manutenção:** o passo 1 é código nosso, pequeno. O passo 2 acrescenta uma biblioteca mantida quase só por uma pessoa. Ela fica guardada conosco, em versão fixa: se for abandonada, o que temos continua a funcionar.

O [anexo técnico](estudo-digitalizacao-pelo-celular-2027-01-01/anexo-tecnico.md) traz as tecnologias comparadas, as licenças, a integração, o método e os limites das medidas.
