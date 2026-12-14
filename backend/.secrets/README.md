# Segredos locais

Arquivos deste diretório não entram no Git nem na imagem. Para testar a autenticação LDAP da
demanda 186, crie `ldap-bind-password` com somente a senha da conta técnica, sem aspas. O Compose
monta o diretório como somente leitura em `/run/secrets`. A CA institucional pública pode ser
montada como `ldap-ca.pem`; obtenha-a de uma loja ou canal institucional confiável, nunca aceite
automaticamente o certificado apresentado pelo servidor LDAP.
