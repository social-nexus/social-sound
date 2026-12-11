# Social Sound

Ferramenta **local** para Windows, Linux e macOS que junta, em uma janela só:

- **Roteiro**: prepara o texto para a narração (acentos, números, abreviações e pausas de respiração);
- **Narração**: gera voz com clonagem de voz (VoxCPM2);
- **Diálogo**: narração com várias vozes, uma por personagem;
- **Legendas**: gera o `.srt` (normal ou palavra por palavra) ou a lista de timestamps a partir de um áudio pronto e do roteiro;
- **IA — Roteiros e Narração**: geração, revisão e adaptação de roteiros com provedores online ou modelos locais, com envio direto para a aba Narração.
- **IA — Prompts Visuais**: criação de prompts de imagem e vídeo a partir de roteiros e ideias.
- **Configurações de IA**: provedores, chaves API e modelos GGUF locais.
- **Motores de Voz**: catálogo, licenças, estimativas de download e instalação de motores opcionais.

Tudo roda no seu computador. A internet é usada para baixar runtime/modelos e, quando escolhidas, para conectar às APIs externas.

> Projeto criado com ajuda de inteligência artificial (Claude, da Anthropic) e testado só em parte.
> Oferecido "como está", sem garantia. Veja [AVISOS.md](AVISOS.md).

## Requisitos

- Para as novas áreas de IA: conexão à internet para baixar o runtime llama.cpp e modelos; as APIs externas exigem chave e podem gerar cobrança. As chaves são guardadas no cofre de credenciais do sistema operacional.

- Para usar as IAs locais e os provedores API, a versão atual instala também `llama.cpp` sob demanda, `httpx` e `keyring` (o cofre de credenciais do sistema).

- **Windows, Linux ou macOS** (veja a tabela abaixo)
- Python 3.11 (no Windows, marque **Add python.exe to PATH** na instalação)
- Placa NVIDIA com drivers atualizados (o modelo pede cerca de 8 GB de VRAM; se faltar, ele muda sozinho para a CPU). Sem placa NVIDIA, tudo funciona na CPU, só que bem mais devagar.
- Espaço livre em disco para os modelos (vários GB)

| Sistema | Arquivos | Observação |
|---|---|---|
| Windows | `.bat` | Sistema em que foi criado e mais testado |
| Linux | `.sh` | Placa NVIDIA usa CUDA; sem ela, usa a CPU |
| macOS (Apple Silicon ou Intel) | `.command` (duplo clique) ou `.sh` | Roda na CPU. Em Mac com Intel, o VoxCPM pode não instalar (veja abaixo) |

> Os scripts de Linux e macOS são novos e foram verificados só quanto à lógica de ligar e desligar os servidores. A instalação completa neles ainda não foi testada em máquinas reais.

## Instalação (Windows)

1. Baixe este repositório: botão verde **Code → Download ZIP** (ou `git clone`) e extraia numa pasta de fácil acesso, por exemplo `C:\SocialSound`.
2. Dê duplo clique em `instalar.bat`. Primeiro ele pergunta em que pasta (e em que SSD) guardar os modelos; depois cria o ambiente Python e instala tudo de uma vez (motor de voz, aba Roteiro e aba Legendas) e baixa os modelos. **Demora e baixa vários GB.**

Se algum download falhar, rode o `instalar.bat` de novo: o que já foi baixado não é baixado outra vez.

## Instalação (Linux e macOS)

1. Baixe o repositório (Code → Download ZIP ou `git clone`) e extraia numa pasta, por exemplo `~/SocialSound`.
1. Abra um terminal nessa pasta e libere a execução dos scripts (só uma vez):
   ```
   chmod +x *.sh *.command
   ```
   No Mac, se o ZIP veio do navegador e o sistema bloquear os arquivos `.command` ("desenvolvedor não identificado"), rode também `xattr -dr com.apple.quarantine .` na pasta.
4. Rode `./instalar-linux.sh` (Linux). No Mac, dê duplo clique em `instalar-mac.command` — ele chama o mesmo instalador. Baixa vários GB.

**Python 3.11:** se não tiver, instale (`brew install python@3.11` no Mac; `sudo apt install python3.11 python3.11-venv` no Debian/Ubuntu). Se a sua distribuição Linux não tiver o 3.11, instale o [uv](https://docs.astral.sh/uv/): o `instalar.sh` o usa para baixar o Python 3.11 sozinho.

**Mac com Intel:** o PyTorch mais novo não existe para esse Mac. O instalador usa o 2.2.2, e o VoxCPM pode não funcionar com ele. Se falhar, a narração não é suportada nesse computador.

**Mac com chip Apple:** a narração roda na CPU por padrão. Dá para tentar a GPU do Mac com `export DEVICE=mps` no `config.sh`, mas isso não foi testado.

## Uso diário (Linux e macOS)

- **Ligar:** Linux: `./iniciar-linux.sh`. Mac: duplo clique em `iniciar-mac.command`. Os servidores rodam em segundo plano e abrem a janela com as abas no Chrome, Edge, Brave ou Chromium, se algum estiver instalado; senão, no navegador padrão. Os logs ficam na pasta `logs`.
- **Desligar:** Linux: `./parar-linux.sh`. Mac: duplo clique em `parar-mac.command`. Fechar só a janela não desliga os servidores.

## Onde ficam os modelos (biblioteca Social Nexus)

Os pesos de IA ficam numa **biblioteca de modelos** compartilhada com o Social Music Beat. Os programas e os ambientes Python continuam na pasta de cada instalação.

- **Um SSD:** instale uma ou as duas ferramentas. O que elas têm em comum (VoxCPM2, Whisper, Qwen/Gemma, cache PyTorch) é baixado uma vez só.
- **Dois ou mais SSDs:** instale os programas em qualquer unidade e escolha em que SSD os modelos vão ficar. Nada obriga a usar o disco do Windows.

Na primeira instalação, o `instalar.bat` pergunta onde criar a biblioteca. Ele sugere um segundo SSD com espaço livre (por exemplo `D:\IA_MODELS`) e, se não houver, `C:\IA_MODELS`. Se o Social Music Beat já criou a biblioteca, o Social Sound usa a mesma pasta sem perguntar. Modelos antigos que estejam fora dela (`%USERPROFILE%\.cache\huggingface`, `%USERPROFILE%\.cache\torch`, `%LOCALAPPDATA%\SocialSound\models`, `%LOCALAPPDATA%\SocialMusicBeat\models`, `%LOCALAPPDATA%\SocialNexus\Models`) são copiados para a biblioteca e conferidos um a um pelo SHA-256 antes de os originais serem apagados, e só com a sua confirmação. Nenhum arquivo que já existe na biblioteca é sobrescrito.

Para **trocar de SSD** depois, feche as duas ferramentas e execute `configurar_armazenamento.bat`. A biblioteca inteira é movida para a nova pasta, inclusive os modelos do Social Music Beat.

```
<biblioteca>├── HuggingFace\            compartilhado (VoxCPM2, Whisper, OmniVoice, F5-TTS, Chatterbox)
├── Torch\                  compartilhado
├── LLM\                    compartilhado (GGUF Qwen/Gemma e importados)
├── Narradores\Supertonic3\ Social Sound
├── Social-Sound\MARK\      Social Sound (acentos da aba Roteiro)
├── ACE-Step\               Social Music Beat
├── Runtimes\llama.cpp\     compartilhado (motor da IA local, baixado uma vez para as duas ferramentas)
└── SHARED\SOCIAL SOUND\NARRACOES\   narrações prontas: Narracao\, Fila\ e Dialogo\ (WAV + SRT)
```

- Se o SSD da biblioteca não estiver conectado, o instalador e o inicializador avisam e param. Eles nunca baixam uma cópia no disco do Windows por conta própria.
- Ao excluir um modelo GGUF, a tela avisa que ele pode estar sendo usado pelo Social Music Beat. Desinstalar um motor de voz preserva o cache Hugging Face, a menos que você marque a opção de apagá-lo.
- O MARK baixado antes na pasta da instalação (`server\modelos\mark`) é movido para a biblioteca quando o Social Sound liga. Para usar outra pasta só para ele, defina `SOCIAL_SOUND_MARK_DIR` no `config.bat`/`config.sh`.
- Instalações antigas, sem biblioteca, continuam usando os caches padrão do sistema, que as duas ferramentas também compartilham.

No Linux/macOS, exporte `SOCIAL_NEXUS_MODELS_DIR` ou crie `~/.config/social-nexus/model-storage.sh` com `export SOCIAL_NEXUS_MODELS_DIR="/caminho/IA_MODELS"`. O `config.sh` aponta os caches para as mesmas subpastas.

Detalhes técnicos e regras comuns às duas ferramentas: [docs/ARMAZENAMENTO.md](docs/ARMAZENAMENTO.md).

## Uso diário (Windows)

- **Programa (recomendado):** duplo clique em `Social Sound.exe`, que fica na mesma pasta do `instalar.bat` (baixe-o nos anexos do [release](https://github.com/social-nexus/social-sound/releases)). Abre em janela própria, sem navegador e sem a janela do servidor; fechar a janela desliga tudo e libera a placa de vídeo. As mensagens do servidor ficam em `logs\servidor.log`. O `.exe` não substitui a instalação: rode o `instalar.bat` antes. Para compilá-lo a partir do código, use `desktop\compilar.bat` (precisa do Rust).
- **Ligar pelo navegador:** duplo clique em `iniciar.bat`. Abre uma janela própria (Edge, sem barra de endereço) com a navegação lateral. Uma janela preta fica minimizada (servidor local): **não feche**.
- **Desligar:** duplo clique em `parar.bat`. Fechar só a janela do programa **não** desliga os servidores nem libera a placa de vídeo.
- **Atalhos:** `Ctrl+1` Roteiro · `Ctrl+2` Narração · `Ctrl+3` Diálogo · `Ctrl+4` Legendas · `Ctrl+5` IA Roteiros · `Ctrl+6` IA Prompts · `Ctrl+7` Fila de Narrações · `Ctrl+8` Motores de Voz · `Ctrl+9` Configurações de IA.
- Feche o ComfyUI (ou outro programa que use a placa) antes de ligar.

## IA, provedores e modelos locais

- **Provedores online:** OpenAI, Anthropic Claude, Google Gemini, OpenRouter, DeepSeek, Groq e Mistral. Cada serviço exige sua própria chave e pode cobrar pelo uso.
- **Chaves:** guardadas no cofre de credenciais do sistema operacional (Windows Credential Manager, Keychain ou Secret Service/KWallet compatível). Se o cofre seguro não estiver disponível, o programa não salva a chave em texto simples.
- **IA local:** o runtime `llama.cpp` é instalado sob demanda, pela aba de configuração, com pacote compatível com o sistema e a arquitetura. Ele não faz parte do `instalar.bat`.
- **Modelos do catálogo:** Qwen 3 4B Instruct Q4_K_M (~2,50 GB, Apache-2.0) e Gemma 3 4B Instruct Q4_K_M (~2,49 GB, Gemma Terms — leia e aceite antes do download). Os tamanhos de download e espaço livre recomendado aparecem na interface.
- **Importação GGUF:** permite importar outros modelos, mas a licença do arquivo importado não é verificada automaticamente. Confira os termos do modelo original.
- **GPU e memória:** o número de camadas enviado à GPU é ajustável. Comece com 0 (CPU) se tiver pouca VRAM; aumente aos poucos. A quantidade de VRAM necessária depende do modelo, contexto e camadas. O tamanho do arquivo GGUF não é igual ao consumo de VRAM.
- Os downloads oficiais do runtime e do catálogo são verificados por SHA-256; os modelos do catálogo são verificados usando o hash informado pelo Hugging Face. O runtime local escuta apenas em `127.0.0.1`.


## As abas

### Roteiro
Cole o roteiro e clique em **Humanizar**. Revise as marcações: verde = acento, amarelo = número ou abreviação, azul = vírgula de respiração. Clique numa parte colorida para desfazer. Depois, **Enviar para a Narração**.

O `instalar.bat` baixa o modelo de acentos [Mark](https://huggingface.co/Mythologic/mark) (cerca de 42 MB, Apache 2.0). Ele roda na CPU e só troca acentos; não inventa nem apaga palavras. Sem o modelo, a aba usa um dicionário simples, que acerta menos.

### Narração
- Escolha uma voz padrão ou clone a sua no cartão **Clonar minha voz**.
- Escreva ou carregue um TXT/SRT, escolha o tom e gere. **BAIXAR SRT** baixa a legenda.
- Vozes padrão: criadas na primeira vez que você usa cada uma (`server\voices\_padrao`).
- Pausas: `<short pause>` = 0,5 s · `<pause 1s>` = 1 s (qualquer valor) · `<long pause>` = 1,2 s. Cada quebra de linha vira uma pausa de parágrafo (padrão 0,8 s, ajustável no painel de tom).
- Para forçar a CPU, coloque `set DEVICE=cpu` no `iniciar.bat` (Windows), antes do `start`, ou `export DEVICE=cpu` no `config.sh` (Linux/macOS).

### Divisão Inteligente de Narrações
- Abra a aba **Fila de Narrações** (atalho `Ctrl+7`) para enviar textos longos sem bloquear a tela principal.
- Escolha a voz VoxCPM2, o estilo e a duração-alvo por parte (30, 45, 60, 90 ou 120 segundos). A divisão tenta respeitar frases e nunca corta palavras; o tempo é estimado e pode variar conforme a voz e o ritmo.
- Os trabalhos são processados automaticamente, um por vez. Você pode adicionar outros textos enquanto um áudio está sendo gerado, reordenar os próximos e remover os que ainda não começaram.
- **Pausar fila** impede o início do próximo trabalho, mas deixa a narração atual terminar com segurança; **Continuar fila** libera os próximos.
- Cada parte é salva separadamente e o sistema monta também o áudio completo. A fila e o histórico ficam salvos no computador, e os arquivos de áudio ficam na pasta de dados do usuário, fora da instalação do programa.
- Para corrigir uma parte, use **Regenerar esta parte**. A nova versão fica separada para ouvir; só substitui a parte e reconstrói o áudio completo depois de clicar em **Aprovar e substituir**. Se descartar, o áudio anterior permanece.

A Fila também pode **limpar a memória da placa de vídeo** depois de cada narração (ligado por padrão) e avisa quando outros programas estão ocupando a placa.

### Estúdio de Voz: limpar uma narração

Em **Estúdio de Voz → Limpar uma narração pronta**, escolha uma narração da Fila ou um arquivo. A limpeza tira chiado, zumbido e estalos e nivela o volume, sem baixar modelos e na qualidade original; o resultado vai para `NARRACOES\Limpos` e o original não muda. Palavras omitidas ou mal pronunciadas não têm conserto aqui: refaça a parte na Fila.

### Diálogo
- Escreva uma fala por linha no formato `Nome: fala`. Linhas sem nome usam a voz do Narrador.
- A aba encontra os nomes sozinha; escolha uma voz (e um tom) para cada personagem. As escolhas ficam lembradas.
- Cada fala é gerada sozinha, depois tudo é juntado num áudio só, com a legenda (opcionalmente com o nome de quem fala). Pausa entre falas e entre blocos (linha em branco) ajustáveis.
- As falas não se sobrepõem. Os áudios ficam em `server\saidas` e são apagados depois de 14 dias.

### Legendas
Esqueceu de baixar o SRT? Suba o áudio pronto, cole o roteiro e a legenda sai sem refazer a narração. Use o **mesmo texto** que foi narrado (as tags de pausa são ignoradas).

- **Modo Rápido** (padrão, nada para baixar): usa as pausas do próprio áudio. Em trechos longos sem pausa, a legenda pode variar 1 a 2 s.
- **Modo Preciso**: o Whisper ouve o áudio e casa com o roteiro (melhor sincronia, mais lento). O `instalar.bat` baixa o modelo `base` (cerca de 150 MB).

Formatos:
- **Legenda normal** (`.srt`): frases quebradas pelo máximo de caracteres.
- **Palavra por palavra** (`.srt`): 1, 2 ou 3 palavras por vez, estilo Shorts/Reels. Nunca junta palavras de frases diferentes. Fica mais exata no modo Preciso.
- **Timestamps** (`.txt`): uma linha por frase com o momento em que ela começa, ex.: `[00:04] Beleza, hoje o treino é esperar.`

### Motores de voz e licenças

O catálogo na aba **Motores de Voz** separa a licença do código da licença dos pesos do modelo. Os motores instalados aparecem no seletor de motor das abas **Narração**, **Fila de Narrações** e **Diálogo**; as vozes salvas no **Estúdio de Voz** servem para todos os motores que clonam voz.

- **Uso comercial permitido:** VoxCPM2 (código e pesos Apache-2.0); Chatterbox Multilingual (código e pesos MIT); Supertonic 3 (código MIT e pesos OpenRAIL-M, com restrições de uso que precisam ser respeitadas).
- **Uso não comercial:** OmniVoice (código Apache-2.0, pesos CC-BY-NC); F5-TTS (código MIT, pesos CC-BY-NC-4.0).

O VoxCPM2 continua sendo o motor instalado na configuração inicial. O **Supertonic 3** pode ser instalado separadamente pelo arquivo `instalar-supertonic.bat`: ele cria seu próprio ambiente Python, baixa cerca de 400 MB de modelos e disponibiliza 10 vozes predefinidas em 31 idiomas, incluindo português. O Supertonic não oferece clonagem direta de áudio nesta integração; estilos JSON criados/exportados anteriormente podem exigir configuração manual.

**Aviso de manutenção:** o SDK Python oficial do Supertonic foi arquivado em 9 de setembro de 2026. A versão 1.3.1 continua disponível no PyPI, mas não recebe novas correções nem suporte. Por isso, a instalação é opcional e fica isolada do VoxCPM2. Se a instalação não estiver presente, o motor não aparece como selecionável.

A licença dos pesos prevalece para o uso do modelo; ter código MIT ou Apache não torna automaticamente os pesos comerciais. O OpenRAIL-M permite uso comercial sujeito às restrições da licença, incluindo proibição de impersonação sem consentimento e de conteúdo enganoso.

O **OmniVoice** também pode ser instalado separadamente por `instalar-omnivoice.bat`. A instalação cria um ambiente Python próprio e baixa o modelo e o tokenizer para o cache Hugging Face compartilhado. Antes de instalar, o script exige confirmação de que o uso será não comercial. Os pesos do modelo são CC-BY-NC; o tokenizer Higgs Audio V2 tem uma licença comunitária separada, que também precisa ser lida e respeitada. Não use OmniVoice em vídeos monetizados, publicidade, serviços pagos ou outras atividades comerciais sem autorização adequada. A geração tenta usar a GPU e recorre à CPU se faltar memória; na CPU, o processamento pode ser consideravelmente mais lento.

Para clonagem, envie um áudio WAV, FLAC ou OGG de até 25 MB e informe a transcrição exata. Use somente gravação própria ou de pessoa que tenha autorizado a clonagem. Também existem os modos de voz automática e criação por descrição.

O **F5-TTS PT-BR** pode ser instalado separadamente por `instalar-f5tts.bat`. A integração usa o código oficial F5-TTS e o checkpoint comunitário [Cataldir/F5-TTS-pt-br](https://huggingface.co/Cataldir/F5-TTS-pt-br), ajustado para português brasileiro. O checkpoint é experimental e não é mantido pelo projeto oficial F5-TTS; a qualidade deve ser avaliada antes de uso em produção. Os pesos são CC-BY-NC-4.0, portanto somente uso não comercial. A instalação cria ambiente Python separado e baixa o checkpoint e o vocoder para o cache compartilhado. A geração usa clonagem com áudio de referência e sua transcrição. Antes da síntese, o programa converte a referência enviada (WAV, FLAC ou OGG) para um WAV temporário, removido ao final do processamento, para evitar depender de codecs externos do FFmpeg nessa etapa.

O **Chatterbox Multilingual** (Resemble AI) pode ser instalado pela aba Motores de Voz ou por `instalar-chatterbox.bat`. Ele cria um ambiente Python próprio (PyTorch 2.6 CUDA) e baixa cerca de 3,2 GB de modelos para o cache Hugging Face compartilhado. Fala 23 idiomas, incluindo português, e clona uma voz a partir de poucos segundos de áudio sem precisar de transcrição; sem referência, usa a voz própria do modelo. Código e pesos são MIT (uso comercial permitido). Cada áudio gerado recebe uma marca d'água inaudível (Perth) que identifica conteúdo criado por IA. Use somente vozes próprias ou autorizadas.

Fontes oficiais: [código OmniVoice](https://github.com/k2-fsa/OmniVoice), [modelo e licença dos pesos](https://huggingface.co/k2-fsa/OmniVoice) e [licença do tokenizer Higgs Audio V2](https://huggingface.co/bosonai/higgs-audio-v2-tokenizer).


Fontes oficiais: [VoxCPM2](https://huggingface.co/openbmb/VoxCPM2), [Supertonic 3 e licença](https://huggingface.co/Supertone/supertonic-3), [OmniVoice](https://huggingface.co/k2-fsa/OmniVoice), [F5-TTS](https://huggingface.co/SWivid/F5-TTS) e [Chatterbox](https://huggingface.co/ResembleAI/chatterbox).

## Estrutura do projeto

```
social-sound/
├── instalar / iniciar / parar    .bat (Windows) · .sh e .command (Linux/macOS)
├── config.bat / config.sh        configurações opcionais
├── _comum.sh                     arquivo de apoio dos scripts
├── server/          servidor Python (FastAPI) e interface já compilada
│   ├── server.py, roteiro.py, dialogo.py, legenda.py
│   ├── web/             tela de Narração (compilada)
│   ├── estudio/         janela com abas
│   └── roteiro_web/, dialogo_web/, legenda_web/
└── web/             código-fonte da tela de Narração (React + Vite + Tailwind)
```

## Personalização

- **Logo e ícone:** troque `web\public\logo.png`, `favicon.png` e `favicon.ico`, depois rode o build (abaixo). A barra com abas usa `server\web\logo.png`.
- **Cores e fontes:** o código fica em `web\` (precisa do [Node.js](https://nodejs.org)):
  ```
  cd web
  npm install
  npm run build
  ```
  Depois copie o conteúdo de `web\dist` para `server\web`. A tela com abas fica em `server\estudio\index.html`.

## Atualizando uma versão antiga

Baixe o repositório de novo (ou `git pull`) e substitua os arquivos. Depois rode o `instalar.bat` uma vez para os complementos novos. Suas vozes (`server\voices`) continuam como estão.

## Projeto relacionado

- [Social Sound Beat](https://github.com/pedroibd/social-sound-beat): cria música a partir da letra, separa voz e instrumental e gera legendas de música. Usa a mesma placa de vídeo, então não rode os dois ao mesmo tempo.

## Créditos e licença

Código deste repositório sob licença [MIT](LICENSE). Modelos e programas de terceiros (VoxCPM2, PyTorch, Whisper etc.) são baixados direto das fontes oficiais e seguem as licenças próprias; a lista completa está em [AVISOS.md](AVISOS.md).

**Use com responsabilidade:** clone apenas a sua própria voz ou a de quem autorizou, e siga as regras de aviso de conteúdo sintético das plataformas onde publicar.

Autor: **Pedoibd** · Comunidade: [IA Voz e Vídeo no Discord](https://discord.gg/nEjHQzgz3d)
