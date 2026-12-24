# Mapa da jornada: comissão e candidato

*Como ela é na `main` de 23/12/2026. O [relatório visual](relatorio-visual.html) traz o mesmo mapa com as telas.*

```mermaid
flowchart TD
  subgraph COM["Comissão e equipe"]
    A["Definir até onde se chama<br/><i>presidência</i>"] --> B["Habilitar: distribuir, avaliar, consolidar<br/><i>presidência e avaliação</i>"]
    B --> C["Definir quem ocupa cada vaga<br/><i>presidência</i>"]
    C --> D["Convocar e publicar a relação<br/><i>presidência</i>"]
    D --> E["Conferir os documentos<br/><i>presidência ou conferente</i>"]
    E --> F["Registrar o desfecho<br/><i>presidência</i>"]
    F -->|"aceite"| G["Definir documentos e designar o setor<br/><i>presidência</i>"]
    G --> H["Exportar<br/><i>setor da formalização</i>"]
    F -->|"vaga aberta"| D
    H --> I["Encerrar<br/><i>gestor</i>"]
    D -.->|"prazo vencido, nada enviado"| J["Não atendimento em lote<br/><i>presidência</i>"]
    J -->|"vaga aberta"| D
  end
  subgraph CAN["Candidato"]
    P["Recebe a convocação<br/>por e-mail ou na página pública"] --> Q["Envia documentos<br/>e o Requerimento"]
    Q --> R["Acompanha: com a comissão"]
    R -->|"pendência"| S["Corrige e reenvia"]
    S --> R
    R --> T["Lê o resultado<br/>na página"]
    P -.-> U["Renuncia, com código e protocolo"]
  end
  D ==> P
  Q ==> E
  E ==>|"aviso de pendência"| S
  U ==> F
  F ==> T
```

## Quem faz o quê, e onde a jornada ainda falha

| Momento | Quem age | O que a pessoa vê | Falha de hoje |
|---|---|---|---|
| Corte e habilitação | Presidência, avaliação | Conferência antes do corte; "Próximo nesta lista" | Duas frases de próximo passo que se contradizem (AC-13) |
| Vagas | Presidência | Quantas há e quantas faltam | Lista de cota vazia: 5 atos (AC-08) |
| Convocação | Presidência | Quem, vaga, motivo, prazo, publicação e consequência | Escala (PR 719) |
| Envio | Candidato | O que falta e um botão | **Confirmação ilegível (AC-01)** |
| Conferência | Presidência ou conferente | Arquivo ao lado do formulário | Ordem das pessoas (AC-05) |
| Prazo correndo | Candidato | Data e dias restantes, se abrir o portal | Nenhum lembrete |
| Desfecho | Presidência | O texto que o candidato lerá | **Sem o nome da pessoa (AC-02)** |
| Resultado | Candidato | Frase simples e fundamento recolhido | Sem e-mail; "consulte o Edital" (AC-06) |
| Formalização | Presidência, setor | Pacote com manifesto | O vínculo fica fora do GPS, por decisão |
| Encerramento | Gestor | O que fica em aberto e com quem | — |
