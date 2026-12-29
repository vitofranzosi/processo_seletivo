# Estado da 093

A recusa da verificação anti-falsificação na moldura do sistema (o resíduo que a `091` e a `092` registraram): a página de falha de CSRF do Django, com estilo embutido e por isso sem desenho sob a política, dá lugar a `erros.falha_de_csrf`, que serve a recusa da gestão sob `/gestao/` e a do portal no resto, com 403, "Nada foi gravado" e o que fazer. O motivo técnico vai ao registro, e não à página; o link de reabrir só aponta para página do próprio sistema. A política e o que a verificação recusa não mudam
