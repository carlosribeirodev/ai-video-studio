# ai-video-studio

Editor de vídeo operado pelo Codex ou por outro agente.

> **Beta.** A instalação, a prévia e o render foram validados no Linux. Os testes nativos no Windows com GPUs NVIDIA e AMD estão pendentes.

## Instalação após clonar

No Windows x64, abra o PowerShell na raiz do repositório e execute o comando abaixo.

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\setup.ps1
```

No Linux x86_64, execute `bash setup.sh`. O script usa `curl`, `tar` e `sha256sum`.

A primeira instalação precisa de acesso à internet. O script instala `uv`, Python, FFmpeg com FFprobe e Node.js em `.tools/`. Ele sincroniza a `.venv/` com `uv.lock`, instala HyperFrames e Remotion em `node_modules/` a partir de `package-lock.json` e prepara os navegadores que os dois motores usam para renderizar. `.tools/`, `.venv/` e `node_modules/` ficam fora do Git. O setup dispensa permissões de administrador e instalações prévias de Python, FFmpeg e Node.js. Nas próximas execuções, ele reutiliza as dependências já instaladas.

No Windows, o FFmpeg inclui os encoders H.264 por CPU (`libx264`), NVIDIA (`h264_nvenc`) e AMD (`h264_amf`). O uso da GPU depende do hardware e dos drivers instalados no sistema. O script verifica se a compilação contém os encoders e se o FFprobe executa. [Builds do FFmpeg para Windows](https://www.gyan.dev/ffmpeg/builds/)

Na raiz, use `.\.venv\Scripts\python.exe` no Windows ou `.venv/bin/python` no Linux. Ao final, o setup também imprime o caminho do diretório local com `ffmpeg` e `ffprobe`.

O setup cria `input/` para os originais, `references/` para orientações e materiais de referência, `library/` para mídias reutilizáveis, `work/` para composições e arquivos intermediários e `output/` para os resultados. Essas pastas também ficam fora do Git por padrão.

## Composições com HyperFrames e Remotion

Os exemplos abaixo usam PowerShell na raiz do repositório. No Linux, use `.venv/bin/python scripts/video.py` no lugar de `& $python scripts/video.py` e copie o modelo correspondente para `work/`.

### HyperFrames (HTML)

```powershell
$python = '.\.venv\Scripts\python.exe'
Copy-Item -Recurse templates/hyperframes work/intro-html
& $python scripts/video.py hyperframes check work/intro-html
& $python scripts/video.py hyperframes preview work/intro-html
```

Depois de revisar no navegador, renderize com `& $python scripts/video.py hyperframes render work/intro-html --output output/intro-html.mp4`. [Documentação do HyperFrames](https://hyperframes.heygen.com/quickstart)

### Remotion (React e TypeScript)

```powershell
$python = '.\.venv\Scripts\python.exe'
Copy-Item -Recurse templates/remotion work/intro-react
& $python scripts/video.py remotion studio work/intro-react/index.tsx
```

Depois de revisar no Studio, renderize com `& $python scripts/video.py remotion render work/intro-react/index.tsx Abertura output/intro-react.mp4`. Para usar mídias locais na composição, passe `--public-dir=work/intro-react/public` aos comandos de prévia e render e acesse os arquivos com `staticFile()`. [Remotion Studio](https://www.remotion.dev/docs/cli/studio) · [Mídias locais no Remotion](https://www.remotion.dev/docs/staticfile)
