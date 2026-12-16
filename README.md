# ai-video-studio

Editor de vídeo operado pelo Codex ou por outro agente.

> **Beta.** A instalação, a prévia e o render foram validados no Linux. O setup e o teste de GPU também foram validados no Windows com AMD Radeon RX 7600. A validação em hardware NVIDIA e AMD VAAPI segue pendente.

## Instalação após clonar

Se você abriu o clone no Codex ou em outro agente que leia `AGENTS.md`, peça **“Configure este repositório e verifique se está pronto para editar vídeos.”** O agente verifica o ambiente, executa o setup correspondente e confere as ferramentas locais.

Em um clone existente, você precisa dos seguintes pré-requisitos para o setup.

| Sistema | Pré-requisitos |
| --- | --- |
| Windows x64 | Windows PowerShell 5.1 ou superior e internet para a primeira instalação. |
| Linux x86_64 | Bash, `curl`, `tar`, `sha256sum` e internet para a primeira instalação. |

No Windows x64, abra o PowerShell na raiz do repositório e execute o comando abaixo.

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\setup.ps1
```

No Linux x86_64, execute `bash setup.sh`. O script usa `curl`, `tar` e `sha256sum`.

A primeira instalação precisa de acesso à internet. O script instala `uv`, Python, FFmpeg com FFprobe e Node.js em `.tools/`. Ele sincroniza a `.venv/` com `uv.lock`, instala HyperFrames e Remotion em `node_modules/` a partir de `package-lock.json` e prepara os navegadores que os dois motores usam para renderizar. `.tools/`, `.venv/` e `node_modules/` ficam fora do Git. O setup dispensa permissões de administrador e instalações prévias de Python, FFmpeg e Node.js. Nas próximas execuções, ele reutiliza as dependências já instaladas.

O uso da GPU depende do hardware e dos drivers instalados no sistema. Veja como o setup testa quais modos de aceleração estão disponíveis no seu clone.

Na raiz, use `.\.venv\Scripts\python.exe` no Windows ou `.venv/bin/python` no Linux. Ao final, o setup também imprime o caminho do diretório local com `ffmpeg` e `ffprobe`.

O setup cria `input/` para os originais, `references/` para orientações e materiais de referência, `library/` para mídias reutilizáveis, `work/` para composições e arquivos intermediários e `output/` para os resultados. Essas pastas também ficam fora do Git por padrão.

### Verificação após o setup

Confirme que o setup terminou com sucesso. No Windows, rode os comandos abaixo na raiz. No Linux, substitua `& $python` por `.venv/bin/python` e pule a primeira linha.

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python --version
& $python scripts/video.py hyperframes --help
& $python scripts/video.py remotion --help
```

Os três comandos devem terminar com código zero. O setup também valida o FFmpeg e o FFprobe e prepara os navegadores dos dois motores. Os exemplos da próxima seção permitem testar a prévia e o render.

### Aceleração por GPU

O setup identifica os adaptadores disponíveis, tenta codificar 12 quadros H.264 com NVIDIA NVENC e AMD AMF e, no Linux, também testa VAAPI nos dispositivos AMD encontrados. O teste do navegador do Remotion roda separadamente e verifica a aceleração WebGL. Os resultados, inclusive falhas e a escolha de CPU quando necessário, ficam em `gpu.local.json`, na raiz do clone e ignorado pelo Git.

Para gerar o perfil em um clone já configurado, use `scripts/video.py gpu` com o Python da `.venv`. O comando reutiliza o resultado salvo. Use `gpu --refresh` após trocar a GPU, atualizar o driver ou investigar uma falha de aceleração.

- **FFmpeg direto.** Para encodar em H.264, consulte `preferred_h264_encoder`. Use `-c:v` com o encoder escolhido. Para `h264_vaapi`, passe `-vaapi_device` com `preferred_h264_device` antes da entrada e termine o filtro de vídeo com `format=nv12,hwupload`. Use `libx264` para codificar por CPU ou quando o formato, os filtros ou a resolução exigirem.
- **HyperFrames.** O navegador usa a seleção automática do HyperFrames. Para renders locais com as opções padrão de MP4, o wrapper ativa a codificação por GPU quando o teste aprova NVENC, AMF ou VAAPI. O HyperFrames verifica qual encoder pode usar com as dimensões e opções do render. [Opções de render do HyperFrames](https://github.com/heygen-com/hyperframes/blob/main/skills/hyperframes-cli/references/preview-render.md#render)
- **Remotion.** O wrapper aplica o backend gráfico aprovado ao render. Para o codec padrão, também pede codificação acelerada quando o NVENC passa. A aceleração gráfica no Chromium é independente da codificação do vídeo. [Opções gráficas do Remotion](https://www.remotion.dev/docs/gl-options)

Se o render falhar com uma opção automática de GPU, o wrapper repete a execução com os argumentos originais.

## Montagem de vários vídeos

Coloque os clipes em `input/`. Numere os nomes na ordem desejada, como `01-abertura.mp4` a `05-final.mp4`, ou indique a sequência no pedido. Por exemplo:

> Junte os cinco vídeos de `input/` na ordem dos nomes. Gere um MP4 com legendas em português gravadas na imagem, entregue também o SRT e sugira três títulos e uma descrição para YouTube com base na fala.

O agente segue este fluxo com o FFmpeg e o FFprobe instalados pelo setup.

1. Liste os clipes na ordem da edição e confira com o FFprobe a duração, o enquadramento, a taxa de quadros e as faixas de áudio. Registre a ordem e os cortes em `work/<projeto>/`.
2. Para cortes simples com parâmetros e faixas compatíveis, use o demuxer `concat` do FFmpeg com cópia de streams. Se os clipes diferirem, prepare intermediários com a mesma resolução, taxa de quadros, formato de pixel e formato de áudio. Preserve a proporção e preencha as bordas quando necessário. Acrescente áudio silencioso aos clipes sem faixa e alinhe a duração do áudio à do vídeo antes de concatenar.
3. Transcreva o vídeo já montado em `work/transcricoes/<projeto>/`. Assim, o SRT usa uma única linha do tempo, inclusive nas junções e nos intervalos sem fala. Se o corte mudar, atualize a legenda para a nova versão.
4. Entregue o MP4 e o SRT ou VTT pedidos em `output/`. Para gravar as legendas na imagem, aplique o filtro `subtitles` do FFmpeg ao vídeo montado depois da revisão. Use a transcrição da montagem para criar títulos e descrições. Confira a duração, a ordem, o áudio nas junções e a sincronização antes da entrega.

O mesmo fluxo funciona com outra quantidade de clipes. Informe no pedido se quiser transições, cortes específicos ou um formato de tela como 9:16.

## Transcrição e legendas

Peça ao agente, por exemplo, **“Transcreva o vídeo em `input/entrevista.mp4`, gere legendas SRT e sugira três títulos e uma descrição para YouTube.”** O agente usa a mesma transcrição para preparar as legendas e fundamentar o texto.

O HyperFrames inclui a transcrição local com Parakeet, que aceita português. O modelo roda em CPU e é instalado quando necessário. A primeira instalação baixa cerca de 670 MB e o setup de vídeo pode ser usado antes disso. O áudio é processado na máquina.

No PowerShell, na raiz do clone:

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python scripts/video.py hyperframes models list
# Execute a instalação se o Parakeet ainda não estiver disponível.
& $python scripts/video.py hyperframes models install parakeet

New-Item -ItemType Directory -Force 'work/transcricoes/entrevista' | Out-Null
& $python scripts/video.py hyperframes transcribe 'input/entrevista.mp4' --engine parakeet --language pt --dir 'work/transcricoes/entrevista' --to srt
```

No Linux, use `.venv/bin/python scripts/video.py` e crie o diretório com `mkdir -p work/transcricoes/entrevista`.

O comando grava `transcript.json`, com texto e tempos por palavra, e `transcript.srt` para revisão. Use uma pasta diferente para cada vídeo ou versão do corte. Se você já tem um SRT ou VTT sincronizado, o agente pode ler o arquivo diretamente. Para exportar um VTT a partir do JSON salvo, sem transcrever o áudio de novo, use:

```powershell
& $python scripts/video.py hyperframes transcribe 'work/transcricoes/entrevista/transcript.json' --to vtt --output 'output/entrevista.vtt'
```

Para entregar um SRT, revise a legenda e copie a versão aprovada para `output/`. Se o vídeo foi cortado depois da transcrição, confira os tempos na versão final antes de exportar.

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
