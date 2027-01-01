# Como repetir as medidas

Os roteiros gravam na pasta em que rodam. Use uma pasta vazia fora do repositório: as fotos somam cerca de 1 GB. O leitor de texto (`ler.py`) só existe no macOS.

```bash
E=<repositório>/doc/estudo-digitalizacao-pelo-celular-2027-01-01/experimento
uv venv lab && source lab/bin/activate
uv pip install numpy opencv-python-headless pillow segno playwright pyobjc-framework-Vision pyobjc-framework-Quartz
playwright install chromium webkit     # ou CHROMIUM=<caminho de um já instalado>
```

Com `PLAYWRIGHT_BROWSERS_PATH` apontando para uma pasta própria, a instalação não mexe nos navegadores de outros projetos.

| Passo | Comando |
|---|---|
| Documentos fictícios | `python $E/documentos.py docs` |
| Fotos, uma semente por conjunto | `python $E/fotos.py docs fotos-c final-1` e `fotos-d final-2` |
| Alternativas A, B e C | `python $E/medir.py fotos-c chromium 0/5`, e assim até `4/5` |
| Leitura do texto | `python $E/ler.py saida-fotos-c-chromium` |
| Nota por condição | `python $E/nota.py saida-fotos-c-chromium fotos-c -v` |
| Tabela final | `python $E/resumo.py resultados.json fotos-c fotos-d` |
| Carimbo, marca d'água e QR | `python $E/fiel.py saida-fotos-c-chromium fotos-c` |

Com `servir.py` aberto em outro terminal:

| Passo | Comando |
|---|---|
| Vídeos simulados | `python $E/videos.py` |
| Captura automática | `python $E/aovivo.py 0/1` |
| A câmera desliga sempre | `python $E/gestos_da_camera.py` |
| As telas (pede também `fotos-a`, semente `ajuste`, com todos os documentos) | `python $E/jornada.py chromium` e `webkit` |
| Tempo e memória | `python $E/custo.py` |

`disputa.py` compara os detectores prontos e espera os pacotes do npm abertos em `npm/`. `politica.py` não precisa de servidor.
