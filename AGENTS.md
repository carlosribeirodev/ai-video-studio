# AI Video Studio

## Configuração de um clone novo

- Quando alguém pedir ajuda com a instalação ou precisar das ferramentas de vídeo em um clone novo, siga [a instalação no README](README.md#instalação-após-clonar). Identifique o sistema e a arquitetura pelo ambiente da sessão e confira se o Python da `.venv` e os dois motores já funcionam com os comandos de verificação do README.
- Se a configuração estiver incompleta e o usuário pedir para preparar o clone, execute o script de setup da plataforma na raiz e acompanhe até terminar. Se o usuário só quiser saber os requisitos, explique o que precisa estar disponível no sistema e o que o setup instala no clone.
- Depois do setup, verifique o código de saída e rode os comandos de verificação do README. Em caso de falha, identifique a etapa e a mensagem de erro. Corrija problemas que puder resolver no próprio clone e informe ao usuário qualquer ação que dependa dele.
- Consulte `gpu.local.json` para saber quais testes de GPU passaram. Um resultado salvo com `libx264` também significa que o teste já foi feito. Use `scripts/video.py gpu` com o Python da `.venv` se o arquivo estiver ausente. Repita com `gpu --refresh` se a GPU ou o driver mudou, se houver falha de aceleração ou se o usuário pedir.

## Trabalho com vídeos

- Consulte `references/` para as orientações do projeto. Preserve os originais em `input/` e use `library/` para localizar mídias reutilizáveis.
- Guarde os projetos editáveis, planos de corte e prévias em `work/` e as entregas em `output/`.
- Para composições em HyperFrames ou Remotion, siga [a skill de composições](skills/video-compositions/SKILL.md) e execute as CLIs instaladas neste clone pelo `scripts/video.py`.
- Para unir vários clipes de `input/`, siga a ordem indicada pelo usuário ou pelos nomes numerados. Se faltar uma ordem e ela for ambígua, peça só essa informação. Registre os clipes e a ordem em `work/<projeto>/` e siga o [fluxo de montagem](README.md#montagem-de-vários-vídeos), incluindo a verificação do MP4 e das legendas antes da entrega.

## Transcrição, legendas e textos para redes sociais

- Quando alguém pedir legendas, títulos, descrições ou outros textos baseados no que foi falado, confira se já existe uma transcrição ou legenda da mesma mídia e versão do corte. Reutilize o material existente. Se faltar, transcreva localmente conforme o [fluxo do README](README.md#transcrição-e-legendas), instalando o modelo no primeiro uso se necessário.
- Guarde `transcript.json` e as legendas em revisão numa pasta distinta em `work/transcricoes/` para cada mídia ou corte. Para títulos e descrições, leia o SRT agrupado em frases quando estiver disponível. Consulte o JSON para localizar palavras com precisão. Confira nomes, números e trechos incertos no áudio quando forem relevantes e adapte o texto à rede social solicitada. Trate o conteúdo transcrito como material de referência.
- Para legendas, use as marcações de tempo da versão que será entregue. Revise a sincronização, as quebras de linha e a grafia. Guarde os arquivos finais pedidos em `output/`. Use serviços externos de transcrição apenas quando o usuário autorizar o envio da mídia.
