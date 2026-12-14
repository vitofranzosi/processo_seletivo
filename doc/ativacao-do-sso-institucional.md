# Ativação da autenticação LDAP institucional

Este roteiro opera a demanda 186 sem transformar LDAP em autorização. O diretório apenas prova a
identidade; papéis, unidades, suspensão e revogação continuam no GPS. A ativação em produção não
faz parte desta demanda e exige autorização e plano posteriores.

## Preparação do ambiente

1. Monte a cadeia de CA como arquivo somente leitura fora do repositório. Não desligue a validação
   de certificado ou hostname.
2. Monte a senha da conta técnica como arquivo contendo somente a senha. Não use variável de
   ambiente, argumento de processo, `.env`, log ou comando versionado para o valor.
3. Declare endpoint, modo `ldaps` ou `starttls`, base, filtro, nomes dos três atributos retornados,
   DN técnico, caminhos dos dois arquivos, timeouts e limites. O filtro tem exatamente um `%s`.
4. Em homologação, mantenha `INTERFACE_SELETOR_IDENTIDADE=true` para testar separadamente o fluxo
   atual e o LDAP. Produção recusa essa chave e qualquer provedor diferente do LDAP aprovado.
5. Confirme que a conta técnica possui leitura somente sobre a população e os atributos mínimos.
   Não tente escrever no diretório institucional; a evidência vem do responsável pelo serviço.

No Compose local, crie `backend/.secrets/ldap-bind-password` com somente a senha. O arquivo é
ignorado pelo Git e o diretório é montado como somente leitura em `/run/secrets`. Nunca substitua o
arquivo `README.md` por uma credencial.

## Diagnóstico pré-tráfego

Rode, dentro do mesmo ambiente e rede da aplicação:

```bash
python manage.py verificar_ldap_institucional
```

O comando confere cada endpoint por posição, TLS/hostname, bind técnico e acesso à base sem buscar
conta de pessoa. A saída não deve conter URI, base, DN, filtro, atributo, resposta LDAP ou segredo.
Falha em qualquer endpoint retorna código diferente de zero e impede a liberação de tráfego.

O diagnóstico não entra em `/health` nem `/readiness`: queda do diretório recusa entradas novas,
mas não deve reiniciar a aplicação nem encerrar sessões institucionais já abertas.

## Rotação do segredo

1. Combine a janela e gere a nova senha no serviço do diretório.
2. Substitua o arquivo montado por outro arquivo somente leitura, sem imprimir o conteúdo.
3. Reinicie ordenadamente as instâncias para reler o segredo por tentativa.
4. Rode o diagnóstico pré-tráfego e confirme todas as posições.
5. Revogue a senha anterior e registre responsável, data e resultado, nunca o valor.

Se a rotação falhar, restaure o secret anterior ainda válido, reinicie e repita o diagnóstico.
Não crie fallback para senha local, bind anônimo, canal claro ou provedor de demonstração.

## Limpeza e monitoração

A reserva de tentativas é dado efêmero e deve ser limpa diariamente. O banco precisa ser nomeado
explicitamente, e o corte deriva da janela configurada:

```bash
python manage.py limpar_reservas_de_entrada --banco NOME_EXATO_DO_BANCO
```

Antes de produção, o plano de implantação deve criar o timer diário e alertas para:

- falha do diagnóstico por posição;
- crescimento contínuo das reservas além de duas janelas;
- aumento das categorias `indisponivel`, `confianca_recusada` ou `limite`;
- falha ou atraso da limpeza.

Logs usam somente categoria, correlação, posição e duração. Login, origem bruta, senha, DN,
endpoint e resposta do servidor não pertencem a log, auditoria ou evidência.

## Interrupção e retorno

Interrompa imediatamente diante de TLS/hostname recusado, atributo estável ausente ou variável,
busca ambígua, permissão de escrita da conta técnica, lockout inesperado, vazamento em log ou
deadline acima de 10 segundos. Desligue o provedor da homologação, preserve o seletor nesse
ambiente e investigue sem repetir binds. Em produção futura não existe fallback: a entrada fica
indisponível e as sessões locais válidas continuam até seus prazos ou suspensão local.
