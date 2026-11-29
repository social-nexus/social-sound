# Biblioteca de modelos Social Nexus — especificação comum

Versão da especificação: **3** · Gerenciador: `helper/storage_manager.ps1` **2.2.0** · Motor compartilhado: `runtime_compartilhado.py` (Social Sound: `server/`; Social Music Beat: `helper/`)

Este documento vale para **Social Sound** e **Social Music Beat**. Os dois repositórios devem ter
uma cópia idêntica deste arquivo, do `helper/storage_manager.ps1` e do `runtime_compartilhado.py`. Qualquer mudança é feita
primeiro em um repositório e copiada sem alterações para o outro, subindo a versão nos dois.

## Objetivo

- **Um SSD:** instalar uma ou as duas ferramentas e baixar uma única vez os modelos que elas têm em comum.
- **Dois ou mais SSDs:** instalar os programas em qualquer unidade e guardar os modelos na unidade
  escolhida pela pessoa. Nada obriga a usar o disco do Windows (C:).
- Os programas e os ambientes Python continuam na pasta de cada instalação. Só os **pesos e caches** vão para a biblioteca.

## Onde fica a configuração

| Sistema | Arquivo | Conteúdo |
| --- | --- | --- |
| Windows | `%LOCALAPPDATA%\SocialNexus\model-storage.bat` | `@echo off` e `set "SOCIAL_NEXUS_MODELS_DIR=<raiz>"` |
| Linux/macOS | `${XDG_CONFIG_HOME:-~/.config}/social-nexus/model-storage.sh` | `export SOCIAL_NEXUS_MODELS_DIR="<raiz>"` |

- No Windows, o arquivo é escrito **somente** pelo `storage_manager.ps1`, de forma atômica (arquivo temporário e depois troca).
- No Linux/macOS, o arquivo é criado manualmente (ou a variável é exportada no ambiente). Uma variável já definida no ambiente tem prioridade.
- A raiz precisa ser um caminho absoluto, não pode ser a raiz do disco (`D:\`) e não pode conter
  `" & | < > ^ % ! ; ( )`. Os parênteses quebram blocos `if (...)` nos `.bat`.

## Estrutura da biblioteca

```
<raiz>\                      ex.: D:\IA_MODELS  (ou C:\IA_MODELS com um SSD só)
├── HuggingFace\hub\         COMPARTILHADO  VoxCPM2, Whisper, OmniVoice, F5-TTS, Chatterbox e outros repositórios HF
├── Torch\                   COMPARTILHADO  cache PyTorch (Demucs etc.)
├── LLM\<id>\                COMPARTILHADO  GGUF do catálogo (qwen3-4b-q4km, gemma3-4b-it-q4km) e importados
├── Narradores\Supertonic3\  Social Sound
├── Social-Sound\MARK\       Social Sound   (modelo de acentos da aba Roteiro)
├── ACE-Step\                Social Music Beat (via junction NTFS no caminho original do ACE-Step)
├── Runtimes\llama.cpp\<variante>\  COMPARTILHADO  motor da IA local (win-cpu-x64, win-cuda124-x64...)
├── Cache\pip\               COMPARTILHADO  pacotes baixados pelo pip ao instalar motores (pode ser apagado)
└── SHARED\                   ARQUIVOS PRONTOS (da pessoa; nunca apagados automaticamente)
    ├── SOCIAL SOUND\NARRACOES\      Narracao\, Fila\<id>\ e Dialogo\ (WAV + SRT)
    └── SOCIAL MUSIC BEAT\MUSICAS\   músicas, faixas separadas, legendas e biblioteca.json
```

Regras para novas pastas:
- Modelo que as duas ferramentas podem usar → pasta compartilhada com o nome do formato (`HuggingFace`, `Torch`, `LLM`).
- Modelo exclusivo de uma ferramenta → `<raiz>\<Ferramenta>\<Modelo>` (ex.: `Social-Sound\MARK`).
- Os IDs do catálogo GGUF e o layout `LLM\<id>\<arquivo>.gguf` + `model.json` precisam continuar iguais nas duas ferramentas.
- O que a ferramenta **produz** (narrações, músicas) vai para `SHARED\<FERRAMENTA>\<TIPO>`, como a pasta
  de saída do ComfyUI, em vez da pasta Downloads do navegador. O botão "Abrir pasta" abre esse lugar.
- Motor llama.cpp: as duas ferramentas usam a mesma versão (catálogo `b12359`). Quem abre o motor grava
  `Runtimes\llama.cpp\.em-uso-<app>-<variante>.json` com o PID; desinstalar ou reinstalar uma variante aberta
  na outra ferramenta é recusado. No Windows a pasta é renomeada antes de apagar, então nada fica pela metade.

## Variáveis que o `config.bat` / `config.sh` de cada ferramenta define

Com biblioteca configurada:

| Variável | Valor |
| --- | --- |
| `HF_HOME` | `<raiz>\HuggingFace` |
| `HF_HUB_CACHE`, `HUGGINGFACE_HUB_CACHE`, `TRANSFORMERS_CACHE` | `<raiz>\HuggingFace\hub` |
| `TORCH_HOME` | `<raiz>\Torch` |
| `SOCIAL_SOUND_MODELS_DIR` / `SOCIAL_MUSIC_BEAT_MODELS_DIR` | `<raiz>\LLM` |
| `SUPERTONIC_CACHE_DIR` (Social Sound) | `<raiz>\Narradores\Supertonic3` |
| MARK (Social Sound, calculado em Python) | `<raiz>\Social-Sound\MARK` |
| `PIP_CACHE_DIR` | `<raiz>\Cache\pip` |
| Motor llama.cpp (calculado em Python a partir de `SOCIAL_NEXUS_MODELS_DIR`) | `<raiz>\Runtimes\llama.cpp` |
| Narrações do Social Sound (calculado em Python) | `<raiz>\SHARED\SOCIAL SOUND\NARRACOES` |
| Músicas do Social Music Beat (calculado em Python) | `<raiz>\SHARED\SOCIAL MUSIC BEAT\MUSICAS` |

Mudança para a versão 3 da especificação: na primeira vez que cada ferramenta abre com a biblioteca, ela
traz o que estava fora (motor em `%LOCALAPPDATA%\<Ferramenta>\runtime`, narrações em
`%LOCALAPPDATA%\SocialSound\narracoes` e `server\saidas`, músicas em `helper\musicas`) copiando para um
nome temporário, publicando com uma troca e só então apagando a origem. O gerenciador 2.2.0 faz o mesmo
com os motores quando roda pelo instalador ou pelo `configurar_armazenamento.bat`.

Sem biblioteca (instalação antiga que ainda não passou pelo instalador novo): as ferramentas usam
os caches padrão do sistema (`%USERPROFILE%\.cache\huggingface`, `%USERPROFILE%\.cache\torch`),
que também são compartilhados entre as duas. Assim nada é baixado duas vezes.

## Fluxos

**Instalação (`instalar.bat`):**
1. Sem configuração → executa `configurar_armazenamento.bat` (assistente). Se a pessoa cancelar, a instalação para.
2. Com configuração e a raiz acessível → executa `storage_manager.ps1 -Root <raiz>` para trazer
   para a biblioteca algum cache antigo que ainda esteja fora dela (reparo).
3. Com configuração e a raiz inacessível (SSD desconectado) → para com uma mensagem. **Nunca** baixa silenciosamente para C:.

**Uso diário (`iniciar.bat`):** se a raiz configurada não estiver acessível, avisa e para.

**Trocar de unidade (`configurar_armazenamento.bat`):** o assistente mostra a raiz atual. Se outra for escolhida,
move **toda** a biblioteca antiga para a nova (inclusive o que pertence à outra ferramenta) e
redireciona a junction do ACE-Step. Se o ACE-Step não puder ser redirecionado, a troca é recusada sem alterar nada.

## O que o gerenciador migra

Destino e origens procuradas (sempre as duas ferramentas, não importa qual executou):

| Destino | Origens |
| --- | --- |
| `HuggingFace` | `%USERPROFILE%\.cache\huggingface`; pastas das variáveis `HF_HOME`, `HF_HUB_CACHE`, `HUGGINGFACE_HUB_CACHE` salvas no Windows; `<raiz antiga>\HuggingFace` |
| `Torch` | `%USERPROFILE%\.cache\torch`; pasta da variável `TORCH_HOME` salva no Windows; `<raiz antiga>\Torch` |
| `LLM` | `%LOCALAPPDATA%\SocialSound\models`; `%LOCALAPPDATA%\SocialMusicBeat\models`; `<raiz antiga>\LLM` |
| `Narradores` | `%LOCALAPPDATA%\SocialNexus\Models\Narradores`; `<raiz antiga>\Narradores` |
| `Social-Sound` | `<raiz antiga>\Social-Sound` |
| `ACE-Step` | pasta de checkpoints do ACE-Step (Music Beat) ou `<raiz antiga>\ACE-Step` |

As variáveis do Windows são lidas do registro (usuário e depois máquina), não do processo, porque o `config.bat`
já as troca para a biblioteca. Os testes definem `SOCIAL_NEXUS_STORAGE_ENV_SCOPE=Process` para nunca
enxergar os caches reais do computador. A variável do Windows não é alterada: outros programas continuam usando-a.

O MARK que ficou dentro da instalação (`server\modelos\mark`) é movido pelo próprio Social Sound quando ele liga.

Garantias da cópia:
- Só copia arquivos que ainda não existem no destino. Nunca sobrescreve.
- Cada arquivo copiado é conferido pelo tamanho e pelo SHA-256.
- Um arquivo que já existia no destino com o mesmo conteúdo conta como duplicata. Com conteúdo
  diferente, é um **conflito**: a origem é mantida intacta e aparece no relatório.
- Confere o espaço livre antes de começar.
- Links simbólicos e junctions dentro das origens não são seguidos. Uma origem que contém algum deles nunca é apagada automaticamente.
- Os originais só são apagados depois de tudo conferido e com confirmação (`[S/n]`). No modo
  `-NonInteractive`, só com `-RemoveOriginals`.

Parâmetros: `-Root <pasta>`, `-App social-sound|social-music-beat`, `-NonInteractive`, `-RemoveOriginals`.
Códigos de saída: `0` concluído, `1` erro (os originais são preservados), `2` cancelado pela pessoa.

## Remoção de modelos pelas ferramentas

- Pesos em pastas **compartilhadas** (`HuggingFace`, `Torch`, `LLM`) só são apagados com uma ação
  explícita da pessoa, e a tela avisa que a outra ferramenta pode estar usando o modelo.
- A desinstalação de um motor remove o ambiente Python dele, mas preserva o cache HF compartilhado,
  a menos que a pessoa marque a opção de apagá-lo.

## Checklist para portar ao Social Music Beat

- [ ] Copiar `helper/storage_manager.ps1` e `docs/ARMAZENAMENTO.md` **sem alterações**.
- [ ] `configurar_armazenamento.bat`: passar `-App social-music-beat`.
- [ ] `instalar.bat`: manter o fluxo atual. Trocar a chamada de reparo para
      `storage_manager.ps1 -App social-music-beat -Root "%SOCIAL_NEXUS_MODELS_DIR%"` e não repetir o reparo logo depois do assistente.
- [ ] Trocar os blocos `if ... ( ... echo %SOCIAL_NEXUS_MODELS_DIR% ... )` por `goto`.
- [ ] `config.sh`: ler `${XDG_CONFIG_HOME:-~/.config}/social-nexus/model-storage.sh`.
- [ ] Aviso de biblioteca compartilhada ao excluir um GGUF (`shared_library` no status da IA local).
- [ ] Copiar os testes do gerenciador (`tests/test_storage_manager.py`) e adaptar os caminhos.

No Social Music Beat os testes ficam em `helper/tests/test_storage_manager.py` (unittest, como o CI de lá).
O Social Music Beat não tem botão para excluir GGUF na interface; o status da IA local só informa `shared_library`.
