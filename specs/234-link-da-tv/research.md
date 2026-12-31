# Research: O link da TV, criado pela tela

## D-001 Uma tabela, e a mesma entrada

A `232` já resolve o difícil: a chave sai do endereço, vira cookie assinado restrito à central, e o cookie leva o resumo dela. Muda só onde se pergunta se o resumo vale: numa linha em vigor da
tabela, e não num arquivo. Trocar ou retirar tira a TV na consulta seguinte sem código novo.

## D-002 Permissão própria, e só do Gestor

`captacao:consultar` também é do papel Captação, que só olha. Dar um endereço que abre os números sem login é outra coisa, e por isso é outra permissão.

## D-003 O link guarda o que a TV mostra

Os Editais e o rodízio ficam na linha, e não no endereço: o link fica curto, a lista diz o que cada TV mostra, e o alcance é do servidor. Os Editais são os próprios, e não os números. Assim, o que
encerrou some da tela sem aparecer como "não encontrado". O parâmetro `unidade` deixa de existir: ninguém mais vê todas as unidades, e a leitura passa a negar quem não traz alcance nenhum.

## D-004 A chave: 26 caracteres, sem os que se confundem

Sorteados de um alfabeto de 31 letras minúsculas e números, dão 128 bits. Contra isso, o resumo simples basta: não é senha escolhida por gente. O endereço cabe numa linha e pode ser digitado.

## D-005 O link aparece na resposta do próprio envio

O costume da gestão é redirecionar depois de gravar, mas o link teria de viajar pela sessão, que mora no banco. Por isso a página o mostra na resposta, sem guardar em cache. Recarregar repete o
envio, e as duas repetições são recusadas: a criação, pelo nome já em uso; a troca, porque o formulário leva o instante do link que ela substitui.

## D-006 A última consulta, uma vez por minuto

A TV consulta a cada 10 segundos. Gravar uma vez por minuto basta para a pergunta "ela está ligada?". A escrita mora em `televisoes.py`, só alcança a linha da TV e só acontece quando quem consulta é
uma TV. A alternativa era cortá-la, mas sem ela ninguém sabe qual link pode retirar.

## D-007 O botão de copiar é o do kit de divulgação

`interface/kit-de-divulgacao.js` copia o texto de um elemento e anuncia o resultado. Serve como está.
