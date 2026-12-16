---
name: video-compositions
description: Cria, pré-visualiza e renderiza composições locais com HyperFrames ou Remotion no AI Video Studio.
---

# Composições para edição de vídeo

1. Leia as orientações em `references/` e escolha o motor solicitado. Use HyperFrames para composições HTML e Remotion para composições React ou TypeScript.
2. Crie ou edite a composição em `work/<projeto>/`. Use os modelos em `templates/` como ponto de partida. Para HyperFrames, coloque os arquivos usados em `assets/` dentro da composição. Para Remotion, use `staticFile()` e passe `--public-dir=work/<projeto>/public` ao abrir a prévia ou renderizar.
3. Execute `scripts/video.py` com o Python da `.venv` para usar as ferramentas do clone. No HyperFrames, rode `check` na composição e abra `preview`. No Remotion, abra `studio` com o arquivo de entrada. Use a URL que a ferramenta imprimir para a revisão.
4. Preserve os ajustes de duração, enquadramento e áudio entre a prévia e o render aprovado. Exporte intermediários em `work/` e a entrega em `output/`. Se a composição entrar numa edição com outros trechos, use a duração e o FPS do plano de edição ao renderizar.

Use a seção de composições do [README](../../README.md) para os comandos de prévia e render. Consulte a [documentação do HyperFrames](https://hyperframes.heygen.com/quickstart) e a [documentação do Remotion](https://www.remotion.dev/docs/brownfield) para as opções de cada motor.

Para codificar H.264 diretamente com FFmpeg, use o encoder e, quando aplicável, o dispositivo registrados em `gpu.local.json`. O `scripts/video.py` já aplica as opções automáticas de GPU aos renders compatíveis. [Aceleração por GPU no README](../../README.md#aceleração-por-gpu)
