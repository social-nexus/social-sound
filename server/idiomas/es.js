/* Social Sound - interface em espanhol, para todas as telas.
   As páginas são escritas em português; com ?lang=es este arquivo traduz o que aparece na tela,
   inclusive o que é criado depois. Textos da pessoa (roteiros, nomes de vozes) não são tocados:
   só é traduzido o que bate exatamente com uma frase daqui. */
(function () {
  "use strict";
  var DICT = {
    // menu
    "Produção": "Producción", "Inteligência Artificial": "Inteligencia Artificial", "Idioma da ferramenta": "Idioma de la herramienta",
    "Idioma": "Idioma", "Roteiro / Humanização": "Guion / Humanización", "Narração": "Narración", "Estúdio de Voz": "Estudio de Voz",
    "Fila de Narrações": "Cola de Narraciones", "Diálogo": "Diálogo", "Legendas": "Subtítulos", "Roteiros": "Guiones",
    "Motores de Voz": "Motores de Voz", "Configurações de IA": "Configuración de IA", "Prompts Visuais": "Prompts Visuales",
    "Estúdio de Voz - Social Sound": "Estudio de Voz - Social Sound", "Fila de Narrações — Social Sound": "Cola de Narraciones — Social Sound",
    "Motores de Voz — Social Sound": "Motores de Voz — Social Sound",

    // estúdio de voz
    "Grave sua voz ou importe uma referência, prepare o áudio e salve uma identidade vocal para reutilizar nas narrações.": "Graba tu voz o importa una referencia, prepara el audio y guarda una identidad vocal para reutilizarla en las narraciones.",
    "Nova referência vocal": "Nueva referencia vocal",
    "Recomendação: 5 a 15 segundos, limite de 30 segundos. Grave em local silencioso e use apenas voz autorizada.": "Recomendación: de 5 a 15 segundos, límite de 30 segundos. Graba en un lugar silencioso y usa solo una voz autorizada.",
    "NOME DA VOZ": "NOMBRE DE LA VOZ", "Ex.: Minha Voz Principal": "Ej.: Mi voz principal", "● GRAVAR PELO MICROFONE": "● GRABAR CON EL MICRÓFONO",
    "■ PARAR": "■ DETENER", "↑ IMPORTAR ÁUDIO": "↑ IMPORTAR AUDIO", "REFERÊNCIA SELECIONADA": "REFERENCIA SELECCIONADA",
    "Nenhum áudio selecionado.": "Ningún audio seleccionado.", "TRANSCRIÇÃO EXATA DA REFERÊNCIA": "TRANSCRIPCIÓN EXACTA DE LA REFERENCIA",
    "Digite exatamente o que foi falado no áudio (opcional, mas melhora a clonagem).": "Escribe exactamente lo que se dice en el audio (opcional, pero mejora la clonación).",
    "TRANSCREVER AUTOMATICAMENTE": "TRANSCRIBIR AUTOMÁTICAMENTE",
    "Whisper local; a transcrição precisa ser exatamente o que é falado no áudio.": "Whisper local; la transcripción debe ser exactamente lo que se dice en el audio.",
    "PREPARAÇÃO DE ÁUDIO": "PREPARACIÓN DEL AUDIO",
    "Converte para WAV mono 16 kHz PCM, remove offset DC, ajusta o nível de pico com limite de segurança e verifica duração. Não aplica redução agressiva de ruído, compressão ou alteração de pitch/velocidade.": "Convierte a WAV mono 16 kHz PCM, elimina el offset DC, ajusta el nivel de pico con un límite seguro y verifica la duración. No aplica reducción agresiva de ruido, compresión ni cambios de tono o velocidad.",
    "PREPARAR E SALVAR VOZ": "PREPARAR Y GUARDAR VOZ", "Biblioteca de vozes": "Biblioteca de voces",
    "Vozes salvas ficam disponíveis na tela Narração. Exclua apenas as identidades que não quiser mais manter.": "Las voces guardadas quedan disponibles en Narración. Elimina solo las que ya no quieras conservar.",
    "Com transcrição": "Con transcripción", "Sem transcrição": "Sin transcripción", "Excluir": "Eliminar", "Áudio pronto para preparação.": "Audio listo para preparar.",
    "Áudio gravado": "Audio grabado", "Preparando e salvando…": "Preparando y guardando…", "Voz salva com sucesso.": "Voz guardada correctamente.", "Falha": "Error",
    "Permita o acesso ao microfone para gravar.": "Permite el acceso al micrófono para grabar.", "Gravação excedeu 30 segundos e foi encerrada.": "La grabación superó los 30 segundos y se detuvo.",
    "O áudio deve ter até 30 segundos.": "El audio debe durar como máximo 30 segundos.", "A gravação tem menos de 5 segundos; recomenda-se uma referência mais longa.": "La grabación dura menos de 5 segundos; se recomienda una referencia más larga.",
    "Não há suporte a gravação neste navegador.": "Este navegador no permite grabar.", "Nenhuma voz salva.": "No hay voces guardadas.", "Voz": "Voz",
    "Excluir esta voz e sua transcrição?": "¿Eliminar esta voz y su transcripción?", "Informe o nome da voz.": "Escribe el nombre de la voz.",
    "Transcrevendo com o Whisper local…": "Transcribiendo con Whisper local…", "Transcrição pronta. Confira o texto antes de salvar.": "Transcripción lista. Revisa el texto antes de guardar.",
    "Limpar uma narração pronta": "Limpiar una narración terminada",
    "Tira chiado, zumbido e estalos e deixa o volume parelho, sem perder qualidade. O arquivo original não muda. Palavras comidas ou mal pronunciadas não têm conserto aqui: refaça a parte na Fila de Narrações.": "Quita el siseo, el zumbido y los chasquidos y nivela el volumen, sin perder calidad. El archivo original no cambia. Las palabras omitidas o mal pronunciadas no se arreglan aquí: rehaz esa parte en la Cola de Narraciones.",
    "NARRAÇÃO DA FILA": "NARRACIÓN DE LA COLA", "Escolha uma narração...": "Elige una narración...", "ou": "o", "ESCOLHER ARQUIVO": "ELEGIR ARCHIVO",
    "FORÇA DA LIMPEZA": "INTENSIDAD DE LA LIMPIEZA", "Leve": "Suave", "Média (recomendada)": "Media (recomendada)", "Forte": "Fuerte", "Ajustar o volume": "Nivelar el volumen",
    "LIMPAR ÁUDIO": "LIMPIAR AUDIO", "ANTES": "ANTES", "DEPOIS": "DESPUÉS", "BAIXAR ÁUDIO LIMPO": "DESCARGAR AUDIO LIMPIO", "ABRIR PASTA": "ABRIR CARPETA",
    "Limpando o áudio…": "Limpiando el audio…", "Escolha uma narração ou um arquivo.": "Elige una narración o un archivo.",
    "Chiado reduzido.": "Siseo reducido.", "Não havia chiado audível para tirar.": "No había siseo audible que quitar.",
    "Não encontrei pausas para medir o chiado, então não mexi nele.": "No encontré pausas para medir el siseo, así que no lo toqué.",

    // narração
    "Narração e clonagem de voz": "Narración y clonación de voz",
    "Escreva ou carregue um TXT/SRT, escolha a voz e o tom e gere o áudio já com a legenda.": "Escribe o carga un TXT/SRT, elige la voz y el tono y genera el audio ya con subtítulos.",
    "Carregando vozes...": "Cargando voces...", "Aguardando o servidor": "Esperando al servidor", "Salva na pasta de narrações": "Se guarda en la carpeta de narraciones",
    "Salvo na pasta de narrações:": "Guardado en la carpeta de narraciones:", "Não foi possível abrir a pasta.": "No se pudo abrir la carpeta.",
    "Motor de voz": "Motor de voz", "Para usar outros motores, instale-os na aba Motores de Voz.": "Para usar otros motores, instálalos en la pestaña Motores de Voz.",
    "O tom e o estilo extra só funcionam no VoxCPM2.": "El tono y el estilo extra solo funcionan en VoxCPM2.", "Voz própria do Chatterbox": "Voz propia de Chatterbox",
    "Voz predefinida": "Voz predefinida", "Nenhuma voz serve para este motor. Salve uma voz com transcrição no Estúdio de Voz.": "Ninguna voz sirve para este motor. Guarda una voz con transcripción en el Estudio de Voz.",
    "Natural": "Natural", "Animado": "Animado", "Sério": "Serio", "Sussurro": "Susurro", "Calmo": "Tranquilo", "Dramático": "Dramático", "Business": "Negocios",
    "Anunciante": "Anunciante", "História": "Historia", "Urgente": "Urgente", "Épico": "Épico", "Bravo": "Enojado", "Triste": "Triste", "Alegre": "Alegre",
    "Pausa Curta": "Pausa corta", "Pausa 1s": "Pausa 1 s", "Pausa Longa": "Pausa larga", "Divisão Ativa": "División activa", "Dividir": "Dividir",
    "Entrada de Texto & Personalização": "Entrada de texto y personalización", "Inserir Direções de Atuação": "Insertar indicaciones de actuación", "Inserir direções de atuação": "Insertar indicaciones de actuación",
    "Digite o texto aqui. Use os botões acima para inserir pausas. O tom e o estilo extra ficam no painel ao lado.": "Escribe el texto aquí. Usa los botones de arriba para insertar pausas. El tono y el estilo extra están en el panel lateral.",
    "ENVIAR PARA FILA (DIVIDIDO)": "ENVIAR A LA COLA (DIVIDIDO)", "GERAR ÁUDIO": "GENERAR AUDIO", "GERANDO...": "GENERANDO...", "Fila de Geração": "Cola de generación", "pendentes": "pendientes",
    "Um único SRT para todos os itens concluídos, na ordem da fila": "Un único SRT para todos los elementos terminados, en el orden de la cola", "Narração Pronta": "Narración lista", "BAIXAR": "DESCARGAR",
    "Diretriz de Tom Global": "Indicación de tono global", "Isto define o contexto e a personalidade base da narração.": "Define el contexto y la personalidad base de la narración.",
    "Estilo extra opcional (ex.: slightly faster, cheerful)": "Estilo extra opcional (ej.: slightly faster, cheerful)", "Pausa entre parágrafos (segundos)": "Pausa entre párrafos (segundos)",
    "Gerar legenda SRT junto com o áudio": "Generar subtítulos SRT junto con el audio", "Máx. de caracteres por legenda": "Máx. de caracteres por subtítulo",
    "Para gravar ou importar uma nova voz, use a aba Estúdio de Voz. As vozes salvas lá aparecem na lista abaixo.": "Para grabar o importar una voz nueva, usa la pestaña Estudio de Voz. Las voces guardadas allí aparecen en la lista de abajo.",
    "Abrir Estúdio de Voz": "Abrir Estudio de Voz", "Vozes (padrão e a sua)": "Voces (predefinidas y la tuya)", "Buscar voz...": "Buscar voz...", "Remover esta voz": "Quitar esta voz",
    "Gerar outra versão desta voz (o resultado varia a cada vez)": "Generar otra versión de esta voz (el resultado varía cada vez)", "Ouvir amostra de voz": "Escuchar muestra de voz",
    "Cancelar": "Cancelar", "Adicionar à fila": "Añadir a la cola", "Remover": "Quitar", "Concluído": "Terminado", "Erro": "Error", "SRT ÚNICO": "SRT ÚNICO", "LIMPAR": "LIMPIAR",
    "INICIAR TUDO": "INICIAR TODO", "Aguardando": "En espera", "Gerando...": "Generando...", "Limite de Caracteres": "Límite de caracteres", "Padrão": "Predefinida", "Meu áudio": "Mi audio",
    "Clone": "Clon", "Fem": "Fem", "Masc": "Masc", "Clonagem máxima (com transcrição)": "Clonación máxima (con transcripción)", "Clonagem controlável": "Clonación controlable",
    "Grave e firme, estilo documentário": "Grave y firme, estilo documental", "Suave e acolhedora, ritmo calmo": "Suave y cálida, ritmo tranquilo", "Jovem, animado, estilo YouTube": "Joven, animado, estilo YouTube",
    "Jovem, alegre e expressiva": "Joven, alegre y expresiva", "Caloroso e envolvente": "Cálido y envolvente", "Profunda e dramática, estilo trailer": "Profunda y dramática, estilo tráiler",
    "Insere a tag <short pause> no texto": "Inserta la etiqueta <short pause> en el texto", "Insere a tag <pause 1s> no texto": "Inserta la etiqueta <pause 1s> en el texto", "Insere a tag <long pause> no texto": "Inserta la etiqueta <long pause> en el texto",
    "Por favor, digite algum texto para narrar.": "Escribe algún texto para narrar.", "Servidor de voz offline. Rode o iniciar.bat e aguarde carregar.": "El servidor de voz no responde. Abre Social Sound de nuevo y espera a que cargue.",

    // fila
    "Divisão Inteligente de Narrações": "División inteligente de narraciones",
    "Fila automática, persistente e sequencial — escolha entre os motores instalados ao adicionar uma narração.": "Cola automática, persistente y secuencial: elige uno de los motores instalados al añadir una narración.",
    "Adicionar narração à fila": "Añadir narración a la cola", "Texto da narração": "Texto de la narración",
    "Cole aqui uma narração curta ou longa. Textos longos serão divididos automaticamente, respeitando frases e palavras.": "Pega aquí una narración corta o larga. Los textos largos se dividen automáticamente, respetando frases y palabras.",
    "Abrir arquivo TXT": "Abrir archivo TXT", "Você também pode colar o texto diretamente.": "También puedes pegar el texto directamente.", "Duração-alvo por parte": "Duración objetivo por parte",
    "30 segundos": "30 segundos", "45 segundos": "45 segundos", "60 segundos": "60 segundos", "90 segundos": "90 segundos", "120 segundos": "120 segundos",
    "Estilo / direção de voz (opcional)": "Estilo / indicación de voz (opcional)", "Ex.: voz calma, ritmo de documentário, tom acolhedor": "Ej.: voz tranquila, ritmo de documental, tono cálido",
    "Áudio de referência (WAV, FLAC ou OGG, até 25 MB)": "Audio de referencia (WAV, FLAC u OGG, hasta 25 MB)", "Transcrição exata do áudio de referência": "Transcripción exacta del audio de referencia",
    "Digite exatamente o que é falado no áudio enviado.": "Escribe exactamente lo que se dice en el audio enviado.", "Analisar divisão": "Analizar división",
    "A duração é uma estimativa. O tamanho real de cada áudio varia conforme a voz, o ritmo e as pausas. A fila continua automaticamente e é recuperada quando o Social Sound é aberto novamente.": "La duración es una estimación. El tamaño real de cada audio varía según la voz, el ritmo y las pausas. La cola continúa automáticamente y se recupera al volver a abrir Social Sound.",
    "Fila e histórico": "Cola e historial", "Atualizar": "Actualizar", "Carregando fila...": "Cargando cola...", "Na fila": "En cola", "Em andamento": "En curso", "Concluída": "Terminada", "Falhou": "Falló", "Interrompida": "Interrumpida", "pending": "pendiente",
    "Nenhuma narração na fila ainda.": "Todavía no hay narraciones en la cola.", "Baixar legenda (.srt)": "Descargar subtítulos (.srt)", "pendente": "pendiente", "Regenerar esta parte": "Regenerar esta parte",
    "Editar texto": "Editar texto", "Gerar com este texto": "Generar con este texto", "Texto novo:": "Texto nuevo:", "Gerando… pode levar alguns minutos": "Generando… puede tardar unos minutos", "O texto da parte não pode ficar vazio.": "El texto de la parte no puede quedar vacío.",
    "Nova versão — aguardando sua aprovação": "Nueva versión: pendiente de tu aprobación", "Aprovar e substituir": "Aprobar y reemplazar", "Descartar": "Descartar", "Áudio completo": "Audio completo",
    "Ver partes e versões": "Ver partes y versiones", "↑ Subir": "↑ Subir", "↓ Descer": "↓ Bajar", "Remover da fila": "Quitar de la cola", "Tentar novamente": "Reintentar", "Nenhuma voz encontrada": "No se encontró ninguna voz",
    "Voz automática": "Voz automática", "Clonar voz com áudio de referência": "Clonar voz con audio de referencia", "Criar voz por descrição": "Crear voz por descripción",
    "Supertonic 3 usa 10 vozes predefinidas. Clonagem de áudio não está disponível.": "Supertonic 3 usa 10 voces predefinidas. La clonación de audio no está disponible.",
    "OmniVoice é somente para uso não comercial. Use apenas sua voz ou uma voz com autorização.": "OmniVoice es solo para uso no comercial. Usa solo tu voz o una voz autorizada.",
    "F5-TTS PT-BR é um modelo comunitário experimental e somente para uso não comercial. Use uma voz autorizada.": "F5-TTS PT-BR es un modelo comunitario experimental y solo para uso no comercial. Usa una voz autorizada.",
    "Chatterbox: uso comercial permitido. Clona a voz só pelo áudio, sem transcrição. Use apenas vozes com autorização.": "Chatterbox: uso comercial permitido. Clona la voz solo con el audio, sin transcripción. Usa solo voces autorizadas.",
    "O VoxCPM2 aceita vozes salvas e vozes predefinidas.": "VoxCPM2 acepta voces guardadas y predefinidas.", "Fila ativa": "Cola activa", "Fila pausada após o trabalho atual": "La cola se pausa después del trabajo actual",
    "Continuar fila": "Continuar cola", "Pausar após a atual": "Pausar después de la actual", "Adicionada à fila.": "Añadida a la cola.", "Cole ou carregue o texto primeiro.": "Primero pega o carga el texto.",
    "Selecione o áudio de referência.": "Selecciona el audio de referencia.", "Informe a transcrição do áudio de referência.": "Escribe la transcripción del audio de referencia.",
    "Não foi possível carregar o catálogo de motores.": "No se pudo cargar el catálogo de motores.", "Remover esta narração que ainda não começou?": "¿Quitar esta narración que todavía no empezó?", "Abrir pasta": "Abrir carpeta",
    "Limpar a memória da placa depois de cada narração": "Limpiar la memoria de la tarjeta después de cada narración", "Limpar memória agora": "Limpiar memoria ahora",
    "⚠ Outros programas estão ocupando a placa de vídeo. Feche o que puder (Blender, jogos, navegadores) antes de gerar, ou a narração ficará lenta.": "⚠ Otros programas están ocupando la tarjeta gráfica. Cierra lo que puedas (Blender, juegos, navegadores) antes de generar, o la narración será lenta.",
    "Há uma narração sendo gerada. Limpe a memória quando ela terminar.": "Se está generando una narración. Limpia la memoria cuando termine.",
    "Ex.: voz feminina adulta, grave, acolhedora, sotaque brasileiro, ritmo calmo": "Ej.: voz femenina adulta, grave, cálida, ritmo tranquilo", "Descreva as características desejadas. Não imite pessoa real sem autorização.": "Describe las características deseadas. No imites a una persona real sin autorización.",

    // diálogo
    "Diálogo com várias vozes": "Diálogo con varias voces", "Escreva as falas como": "Escribe los diálogos como", "Nome: fala": "Nombre: diálogo",
    ", escolha uma voz para cada personagem e gere um áudio só (com a legenda).": ", elige una voz para cada personaje y genera un solo audio (con subtítulos).",
    "Roteiro com falas": "Guion con diálogos", "Uma fala por linha, no formato": "Un diálogo por línea, con el formato",
    ". Linhas sem nome usam a voz do Narrador. Uma linha em branco separa os blocos (pausa maior). Pausas: <pause 1s>. Limite: 200.000 caracteres e 2.000 linhas.": ". Las líneas sin nombre usan la voz del Narrador. Una línea en blanco separa los bloques (pausa mayor). Pausas: <pause 1s>. Límite: 200.000 caracteres y 2.000 líneas.",
    "Inserir um exemplo": "Insertar un ejemplo", "Vozes": "Voces",
    "O tom só existe no VoxCPM2 e funciona em vozes sem transcrição (as vozes padrão e as suas clonadas sem transcrição). Personagens sem a marca \"é personagem\" ficam como texto comum, lido pelo Narrador.": "El tono solo existe en VoxCPM2 y funciona con voces sin transcripción (las predefinidas y las tuyas clonadas sin transcripción). Los personajes sin la marca \"es personaje\" quedan como texto normal, leído por el Narrador.",
    "Usa as vozes salvas no Estúdio de Voz que têm transcrição. Somente uso não comercial.": "Usa las voces guardadas en el Estudio de Voz que tienen transcripción. Solo uso no comercial.",
    "Usa as vozes salvas no Estúdio de Voz (não precisa de transcrição) ou a voz própria do motor. Uso comercial permitido.": "Usa las voces guardadas en el Estudio de Voz (no necesita transcripción) o la voz propia del motor. Uso comercial permitido.",
    "Usa 10 vozes predefinidas. Não clona voz.": "Usa 10 voces predefinidas. No clona voces.", "Minhas vozes": "Mis voces", "Vozes padrão": "Voces predefinidas", "Opções": "Opciones", "Pausa entre as falas": "Pausa entre diálogos",
    "Pausa entre blocos (linha em branco)": "Pausa entre bloques (línea en blanco)", "Mostrar o nome de quem fala na legenda": "Mostrar el nombre de quien habla en los subtítulos", "Gerar diálogo": "Generar diálogo", "Resultado": "Resultado",
    "Copiar legenda": "Copiar subtítulos", "Copiado ✔": "Copiado ✔", "Trabalhando...": "Trabajando...", "Começando...": "Empezando...", "Escreva o roteiro.": "Escribe el guion.", "Escolha a voz do Narrador.": "Elige la voz del Narrador.", "é personagem": "es personaje",
    "Narrador": "Narrador", "(linhas sem nome)": "(líneas sin nombre)", "(1 fala)": "(1 diálogo)", "A legenda aparece aqui.": "Los subtítulos aparecen aquí.", "Nenhum personagem encontrado ainda. Escreva falas como  Maria: Olá!": "Todavía no se encontró ningún personaje. Escribe diálogos como  María: ¡Hola!",
    "O servidor de voz não respondeu. Abra o programa pelo iniciar.bat.": "El servidor de voz no respondió. Vuelve a abrir Social Sound.",

    // legendas
    "Legendas e timestamps": "Subtítulos y marcas de tiempo",
    "Suba o áudio pronto e cole o roteiro: gere a legenda normal, a legenda palavra por palavra ou a lista de timestamps, sem refazer a narração.": "Sube el audio terminado y pega el guion: genera subtítulos normales, palabra por palabra o la lista de marcas de tiempo, sin rehacer la narración.",
    "Áudio pronto": "Audio terminado", "Escolher áudio": "Elegir audio", "Texto do roteiro (o mesmo que foi narrado)": "Texto del guion (el mismo que se narró)", "Usar o último roteiro enviado pela aba Roteiro": "Usar el último guion enviado desde la pestaña Guion",
    "Formato": "Formato", "Legenda normal (.srt, frases)": "Subtítulos normales (.srt, frases)", "Legenda palavra por palavra (.srt)": "Subtítulos palabra por palabra (.srt)", "Timestamps [00:00] Frase (.txt)": "Marcas de tiempo [00:00] Frase (.txt)",
    "Palavras por vez": "Palabras por vez", "1 palavra": "1 palabra", "2 palavras": "2 palabras", "3 palavras": "3 palabras", "Nunca junta palavras de frases diferentes.": "Nunca junta palabras de frases distintas.", "Modo": "Modo",
    "Rápido: usa as pausas do áudio (nada para baixar)": "Rápido: usa las pausas del audio (no descarga nada)", "Preciso: Whisper ouve o áudio (mais lento)": "Preciso: Whisper escucha el audio (más lento)", "Modelo": "Modelo",
    "base (cerca de 150 MB)": "base (unos 150 MB)", "small (cerca de 480 MB, mais exato)": "small (unos 480 MB, más exacto)",
    "Rápido: costuma acertar bem quando a voz tem velocidade regular e pausas entre as frases. Se a legenda sair fora de lugar em algum trecho, use o modo Preciso.": "Rápido: suele acertar cuando la voz tiene una velocidad regular y pausas entre frases. Si los subtítulos se desplazan en algún tramo, usa el modo Preciso.",
    "Gerar legenda": "Generar subtítulos", "Baixar .srt": "Descargar .srt", "Baixar .txt": "Descargar .txt", "Copiar": "Copiar", "Cole aqui o roteiro...": "Pega aquí el guion...", "O resultado aparece aqui.": "El resultado aparece aquí.",

    // motores
    "O VoxCPM2 é o motor padrão. Os motores instalados aqui aparecem no seletor de motor das abas Fila de Narrações e Diálogo, e as vozes salvas no Estúdio de Voz servem para todos os motores que clonam voz (OmniVoice e F5-TTS precisam da transcrição da gravação; o Chatterbox não). Chatterbox e Supertonic 3 permitem uso comercial; OmniVoice e F5-TTS são somente para uso não comercial.": "VoxCPM2 es el motor predeterminado. Los motores instalados aquí aparecen en el selector de las pestañas Narración, Cola de Narraciones y Diálogo, y las voces guardadas en el Estudio de Voz sirven para todos los motores que clonan voz (OmniVoice y F5-TTS necesitan la transcripción de la grabación; Chatterbox no). Chatterbox y Supertonic 3 permiten uso comercial; OmniVoice y F5-TTS son solo para uso no comercial.",
    "Confira licenças, tamanho dos downloads e espaço livre estimado. Instalações opcionais executam em ambiente Python separado, sem substituir o VoxCPM2. A instalação pode levar bastante tempo e depende da conexão e do hardware.": "Revisa las licencias, el tamaño de las descargas y el espacio libre estimado. Los motores opcionales se instalan en un entorno Python separado, sin reemplazar VoxCPM2. La instalación puede tardar bastante según la conexión y el equipo.",
    "Consultando catálogo…": "Consultando catálogo…", "Instalador integrado:": "Instalador integrado:",
    "a instalação é executada em segundo plano, sem abrir ou procurar arquivos BAT. O sistema permite apenas uma instalação de motor por vez. Para OmniVoice e F5-TTS, os pesos são restritos a uso não comercial; confirme antes de instalar.": "la instalación se ejecuta en segundo plano, sin abrir ni buscar archivos BAT. Solo se puede instalar un motor a la vez. Los pesos de OmniVoice y F5-TTS están restringidos a uso no comercial; confírmalo antes de instalar.",
    "Li e entendi as licenças; vou usar somente para fins não comerciais (sem monetização, publicidade ou serviços pagos).": "He leído y entendido las licencias; lo usaré solo con fines no comerciales (sin monetización, publicidad ni servicios de pago).",
    "Li os avisos e a licença do motor/modelo e entendi suas restrições de uso.": "He leído los avisos y la licencia del motor/modelo y entiendo sus restricciones de uso.", "Confirmo explicitamente que o uso será não comercial.": "Confirmo explícitamente que el uso será no comercial.",
    "Instalado": "Instalado", "Integrado": "Integrado", "Opcional": "Opcional", "Download não estimado": "Descarga no estimada", "não estimado": "no estimado", "Modelo/licença": "Modelo/licencia", "Código": "Código", "Licença tokenizer": "Licencia del tokenizer",
    "Liberar pesos baixados": "Liberar pesos descargados", "Desinstalar e excluir": "Desinstalar y eliminar", "Solicitando instalação…": "Solicitando instalación…", "Instalação iniciada. Pode demorar; acompanhe aqui.": "Instalación iniciada. Puede tardar; sigue el progreso aquí.",
    "Instalação concluída e verificada.": "Instalación terminada y verificada.", "Instalação concluída e verificada. Atualizando catálogo…": "Instalación terminada y verificada. Actualizando catálogo…", "Desinstalando com segurança…": "Desinstalando de forma segura…", "Instalação enfileirada.": "Instalación en cola.", "Preparando instalador…": "Preparando instalador…",
    "Modelo: ~400 MB · dependências: ~150–400 MB": "Modelo: ~400 MB · dependencias: ~150–400 MB", "Modelos: ~3 GB · dependências: ~2–4 GB": "Modelos: ~3 GB · dependencias: ~2–4 GB", "Modelos: ~3,2 GB · dependências: ~3–4 GB": "Modelos: ~3,2 GB · dependencias: ~3–4 GB", "Checkpoint/vocoder: ~1.6 GB · dependências: ~3–4 GB": "Checkpoint/vocoder: ~1,6 GB · dependencias: ~3–4 GB",
    "Espaço livre recomendado: ~1 GB": "Espacio libre recomendado: ~1 GB", "Espaço livre recomendado: ~6 GB": "Espacio libre recomendado: ~6 GB", "Espaço livre recomendado: ~8 GB": "Espacio libre recomendado: ~8 GB",
    "Estimativa para o modelo ONNX e dependências Python; pode variar conforme cache e versões.": "Estimación para el modelo ONNX y las dependencias de Python; puede variar según la caché y las versiones.",
    "Estimativa baseada no repositório de modelos (aprox. 3 GB) e ambiente PyTorch CUDA separado. Pode variar por versões/cache.": "Estimación basada en el repositorio de modelos (aprox. 3 GB) y un entorno PyTorch CUDA separado. Puede variar según versiones/caché.",
    "Pesos multilíngues do Chatterbox (aprox. 3,2 GB) mais um ambiente PyTorch CUDA separado. Pode variar por versões/cache.": "Pesos multilingües de Chatterbox (aprox. 3,2 GB) más un entorno PyTorch CUDA separado. Puede variar según versiones/caché.",
    "Checkpoint PT-BR de 1.35 GB mais vocoder/vocab e ambiente PyTorch CUDA isolado; tamanho total varia conforme versões/cache.": "Checkpoint PT-BR de 1,35 GB más vocoder/vocab y un entorno PyTorch CUDA aislado; el tamaño total varía según versiones/caché.",
    "Motor atualmente integrado. A licença permite uso comercial; o cartão do modelo proíbe impersonação, fraude e desinformação e recomenda identificar conteúdo gerado por IA.": "Motor integrado. La licencia permite uso comercial; la ficha del modelo prohíbe la suplantación, el fraude y la desinformación y recomienda identificar el contenido generado por IA.",
    "Modelo ONNX leve, 31 idiomas incluindo português e 10 vozes predefinidas. O SDK Python oficial foi arquivado em setembro de 2026; a versão 1.3.1 permanece disponível, sem novas correções ou suporte. OpenRAIL-M impõe restrições de uso, inclusive contra impersonação sem consentimento e conteúdo enganoso.": "Modelo ONNX ligero, 31 idiomas, incluido el español, y 10 voces predefinidas. El SDK oficial de Python se archivó en septiembre de 2026; la versión 1.3.1 sigue disponible, sin correcciones ni soporte. OpenRAIL-M impone restricciones de uso, incluso contra la suplantación sin consentimiento y el contenido engañoso.",
    "Motor da Resemble AI com 23 idiomas, incluindo português. Clona uma voz a partir de poucos segundos de áudio, sem precisar de transcrição, e tem uma voz própria para quando não houver referência. Código e pesos MIT: uso comercial permitido. Cada áudio gerado recebe uma marca d'água inaudível (Perth) que identifica conteúdo criado por IA. Use apenas vozes com autorização.": "Motor de Resemble AI con 23 idiomas. Clona una voz a partir de pocos segundos de audio, sin transcripción, y tiene una voz propia para cuando no hay referencia. Código y pesos MIT: uso comercial permitido. Cada audio generado lleva una marca de agua inaudible (Perth) que identifica contenido creado por IA. Usa solo voces autorizadas.",
    "O código é Apache-2.0, mas os pesos oficiais são CC-BY-NC por restrições dos dados de treinamento. O tokenizer Higgs Audio V2 possui licença comunitária separada (https://huggingface.co/bosonai/higgs-audio-v2-tokenizer). Leia também esses termos. Não usar para conteúdo monetizado ou outras finalidades comerciais sem autorização/licença diferente.": "El código es Apache-2.0, pero los pesos oficiales son CC-BY-NC por restricciones de los datos de entrenamiento. El tokenizer Higgs Audio V2 tiene una licencia comunitaria aparte (https://huggingface.co/bosonai/higgs-audio-v2-tokenizer). Lee también esos términos. No lo uses para contenido monetizado ni otros fines comerciales sin una autorización distinta.",
    "Checkpoint comunitário ajustado para português brasileiro, usando a API oficial F5-TTS. Pesos CC-BY-NC-4.0: somente uso não comercial. O checkpoint não é mantido pelo projeto oficial e a qualidade deve ser validada antes de uso em produção.": "Checkpoint comunitario ajustado para portugués de Brasil con la API oficial de F5-TTS. Pesos CC-BY-NC-4.0: solo uso no comercial. El proyecto oficial no lo mantiene; valida la calidad antes de usarlo en producción.",

    // roteiro
    "Preparar roteiro": "Preparar guion", "Coloca os acentos que faltam, escreve números por extenso e põe vírgulas nas frases longas, para a narração sair mais natural. Você revisa tudo antes de enviar.": "Añade los acentos que faltan, escribe los números en letras y pone comas en las frases largas para que la narración suene más natural. Tú revisas todo antes de enviar. (Pensado para textos en portugués.)",
    "Seu roteiro": "Tu guion", "Acentos": "Acentos", "Motor": "Motor", "Automático": "Automático", "Modelo Mark": "Modelo Mark", "Dicionário": "Diccionario", "Idioma do texto (Mark)": "Idioma del texto (Mark)",
    "Este idioma orienta o Mark na restauração de acentos. Dicionário, números por extenso e regras de vírgulas continuam focados em português.": "Este idioma guía a Mark al restaurar acentos. El diccionario, los números en letras y las reglas de comas siguen enfocados en el portugués.",
    "O Mark não oferece inglês; para roteiros em inglês, use a IA de roteiros (Qwen/Gemma ou provedor externo) e deixe os acentos desligados.": "Mark no ofrece inglés; para guiones en inglés, usa la IA de guiones (Qwen/Gemma o un proveedor externo) y deja los acentos desactivados.",
    "Cuidado": "Precaución", "Corrigir tudo": "Corregir todo", "Equilibrado": "Equilibrado", "Só os mais certos": "Solo los más seguros", "Verificando o modelo de acentos...": "Verificando el modelo de acentos...", "Números e abreviações por extenso": "Números y abreviaturas en letras",
    "(7 → sete, Sr. → Senhor, R$ 10 → dez reais)": "(7 → sete, Sr. → Senhor, R$ 10 → dez reais)", "Vírgulas em frases longas": "Comas en frases largas", "acima de": "más de", "palavras": "palabras", "Humanizar": "Humanizar", "Limpar": "Limpiar",
    "O resultado aparece aqui. Clique numa parte colorida para desfazer a mudança.": "El resultado aparece aquí. Haz clic en una parte de color para deshacer el cambio.", "acento": "acento", "número ou abreviação": "número o abreviatura", "vírgula": "coma", "Copiar texto": "Copiar texto", "Enviar para a Narração": "Enviar a Narración",
    "Excluir modelo Mark": "Eliminar modelo Mark", "Excluindo...": "Eliminando...", "Excluir os arquivos do modelo Mark? O dicionário, os números por extenso, seus roteiros e os demais recursos serão preservados.": "¿Eliminar los archivos del modelo Mark? Se conservan el diccionario, los números en letras, tus guiones y lo demás.",

    // IA
    "IA — Roteiros e Narração": "IA — Guiones y narración", "IA — Roteiros": "IA — Guiones", "Crie, revise, adapte e prepare textos para narrar.": "Crea, revisa, adapta y prepara textos para narrar.", "Preparação do roteiro": "Preparación del guion", "Tema ou título (opcional)": "Tema o título (opcional)", "Tema principal do vídeo": "Tema principal del vídeo",
    "Shorts / Reels / TikTok": "Shorts / Reels / TikTok", "Vídeo longo": "Vídeo largo", "Formato livre": "Formato libre", "Duração": "Duración", "60–70 segundos": "60–70 segundos", "3 minutos": "3 minutos", "5 minutos": "5 minutos", "10 minutos": "10 minutos", "15 minutos": "15 minutos",
    "Tom e estilo": "Tono y estilo", "Natural, humano e envolvente": "Natural, humano y envolvente", "Comédia": "Comedia", "Documentário sério": "Documental serio", "Emocionante e reflexivo": "Emotivo y reflexivo", "Educativo e didático": "Educativo y didáctico", "Suspense": "Suspenso", "Marketing e vendas": "Marketing y ventas", "Personalizado": "Personalizado",
    "Público": "Público", "Texto base, ideia ou informações que devem ser mantidas": "Texto base, idea o información que se debe mantener", "Cole o texto, rascunho, tópicos ou contexto do roteiro.": "Pega el texto, borrador, puntos o contexto del guion.", "Instruções extras": "Instrucciones extra", "Gerar com IA": "Generar con IA",
    "Resultado do roteiro": "Resultado del guion", "O roteiro gerado aparecerá aqui. Você pode editar antes de enviar para narração.": "El guion generado aparecerá aquí. Puedes editarlo antes de enviarlo a narración.", "Salvar TXT": "Guardar TXT", "Enviar para Narração": "Enviar a Narración", "Português brasileiro": "Portugués de Brasil", "Inglês": "Inglés", "Espanhol": "Español",
    "Provedor de IA": "Proveedor de IA", "IA selecionada": "IA seleccionada", "Modelo API": "Modelo de API", "Digite ou escolha o identificador do modelo": "Escribe o elige el identificador del modelo", "Chave API (se for cadastrar ou atualizar)": "Clave API (para registrar o actualizar)", "Cole sua chave API": "Pega tu clave API",
    "Salvar chave segura": "Guardar clave segura", "Testar conexão": "Probar conexión", "Remover chave salva": "Quitar clave guardada", "Salvar provedor/modelo": "Guardar proveedor/modelo", "Chaves API ficam no cofre de credenciais do sistema operacional, não no arquivo de configuração.": "Las claves API se guardan en el almacén de credenciales del sistema, no en el archivo de configuración.",
    "IA local — Modelos e Runtime": "IA local — Modelos y runtime", "Consultando estado do gerenciador local…": "Consultando el estado del gestor local…", "Runtime compatível com seu sistema": "Runtime compatible con tu sistema", "Instalar llama.cpp": "Instalar llama.cpp", "Atualizar estado": "Actualizar estado", "Camadas de modelo na GPU (0 = CPU)": "Capas del modelo en la GPU (0 = CPU)",
    "Se a GPU tiver pouca VRAM, comece com 0 (CPU) e aumente gradualmente. O modelo Qwen 4B quantizado é uma opção relativamente compacta.": "Si la GPU tiene poca VRAM, empieza con 0 (CPU) y aumenta poco a poco. El modelo Qwen 4B cuantizado es una opción relativamente compacta.", "Importar modelo GGUF (opcional)": "Importar modelo GGUF (opcional)", "Importar GGUF": "Importar GGUF", "Importar modelo GGUF": "Importar modelo GGUF", "Catálogo e modelos instalados": "Catálogo y modelos instalados",
    "Ex.: público geral, crianças, fãs de histórias…": "Ej.: público general, niños, fans de las historias…", "Ex.: curiosidades sobre o espaço, história bíblica, humor cotidiano…": "Ej.: curiosidades del espacio, historia bíblica, humor cotidiano…", "Modelo importado": "Modelo importado",
    "Li e aceito os termos de licença": "He leído y acepto los términos de la licencia", "Abrir licença": "Abrir licencia", "Baixar modelo": "Descargar modelo", "Modelo ativo": "Modelo activo", "Ativar modelo": "Activar modelo", "Gerando…": "Generando…",
    "Informe um tema ou cole um texto base antes de gerar.": "Escribe un tema o pega un texto base antes de generar.", "Cole um roteiro, ideia ou descrição de cena antes de gerar.": "Pega un guion, idea o descripción de escena antes de generar.", "Modelos locais disponíveis após baixar e ativar um modelo GGUF.": "Los modelos locales estarán disponibles al descargar y activar un modelo GGUF.",
    "Uma chave já está salva no cofre seguro. Para substituir, digite uma nova chave.": "Ya hay una clave guardada en el almacén seguro. Para reemplazarla, escribe una nueva.", "A chave será salva no cofre de credenciais do sistema, não em arquivo.": "La clave se guardará en el almacén de credenciales del sistema, no en un archivo.", "Ative um modelo local antes de testar.": "Activa un modelo local antes de probar.",
    "Uma chave já está salva": "Ya hay una clave guardada", "Chave removida do cofre seguro. Nenhuma conta ou dado do provedor foi excluído.": "Clave eliminada del almacén seguro. No se eliminó ninguna cuenta ni dato del proveedor.", "Runtime instalado, não está ativo.": "Runtime instalado, no está activo.", "Runtime llama.cpp ainda não instalado.": "El runtime llama.cpp todavía no está instalado.", "Runtime ativo — será desligado ao desinstalar.": "Runtime activo: se apagará al desinstalar.", "Runtime instalado.": "Runtime instalado.",
    "Desinstalar runtime e excluir arquivos": "Desinstalar runtime y eliminar archivos", "Nenhum runtime compatível encontrado": "No se encontró ningún runtime compatible", "Nenhum modelo no catálogo. Verifique a conexão com o gerenciador de IA.": "No hay modelos en el catálogo. Comprueba la conexión con el gestor de IA.", "Importando modelo GGUF…": "Importando modelo GGUF…", "Escolha um arquivo .gguf para importar.": "Elige un archivo .gguf para importar.", "Importar este arquivo GGUF? A licença do modelo não será verificada automaticamente.": "¿Importar este archivo GGUF? La licencia del modelo no se verifica automáticamente.",
    "A tarefa começou. Aguarde…": "La tarea empezó. Espera…", "A tarefa falhou.": "La tarea falló.", "Informe o nome do modelo para o provedor selecionado.": "Escribe el nombre del modelo del proveedor seleccionado.", "Selecione um provedor externo e informe a chave API.": "Selecciona un proveedor externo y escribe la clave API.", "Chave salva no cofre de credenciais do sistema.": "Clave guardada en el almacén de credenciales del sistema.",
    "Selecione um runtime compatível.": "Selecciona un runtime compatible.", "Instale e selecione um runtime compatível.": "Instala y selecciona un runtime compatible.", "Inicializando modelo. Isso pode levar alguns minutos…": "Iniciando el modelo. Puede tardar unos minutos…", "Texto copiado para a área de transferência.": "Texto copiado al portapapeles.", "Texto copiado.": "Texto copiado.", "Gere ou escreva o roteiro antes de enviar.": "Genera o escribe el guion antes de enviarlo.",
    "Roteiro enviado para a área de Narração. Abra a aba Narração no menu lateral.": "Guion enviado a Narración. Abre la pestaña Narración en el menú lateral.", "Não consegui enviar o texto para a Narração.": "No se pudo enviar el texto a Narración.", "Runtime já instalado.": "El runtime ya está instalado.", "Baixando runtime oficial llama.cpp…": "Descargando el runtime oficial llama.cpp…", "Runtime instalado e verificado.": "Runtime instalado y verificado.", "Consultando hash e tamanho no Hugging Face…": "Consultando hash y tamaño en Hugging Face…",
    "Modelo já instalado e verificado.": "El modelo ya está instalado y verificado.", "Validando SHA-256 do modelo…": "Validando el SHA-256 del modelo…", "Modelo baixado e verificado.": "Modelo descargado y verificado.",
    "Baixe modelos locais, instale o llama.cpp e cadastre chaves API. As abas Roteiros e Prompts Visuais só escolhem uma IA preparada aqui.": "Descarga modelos locales, instala llama.cpp y registra claves API. Las pestañas Guiones y Prompts Visuales solo eligen una IA preparada aquí.", "Dica": "Consejo", "Você pode baixar vários modelos locais. Só um fica ativo por vez; ao escolher outro nas abas Roteiros ou Prompts Visuais, ele é ativado sozinho (leva alguns segundos).": "Puedes descargar varios modelos locales. Solo uno está activo a la vez; al elegir otro en Guiones o Prompts Visuales, se activa solo (tarda unos segundos).",
    "IA usada nesta aba": "IA usada en esta pestaña", "Escolha a IA": "Elige la IA", "Abrir Configurações de IA": "Abrir Configuración de IA", "Atualizar lista": "Actualizar lista", "Modelos locais e chaves API são baixados e cadastrados na aba Configurações de IA.": "Los modelos locales se descargan y las claves API se registran en la pestaña Configuración de IA.", "Nenhuma IA preparada ainda": "Todavía no hay ninguna IA preparada", "Baixe um modelo local ou cadastre uma chave API na aba Configurações de IA.": "Descarga un modelo local o registra una clave API en Configuración de IA.",
    "Modelo local ativo e pronto.": "Modelo local activo y listo.", "Este modelo será ativado ao gerar (leva alguns segundos e desativa o outro modelo local).": "Este modelo se activará al generar (tarda unos segundos y desactiva el otro modelo local).", "IA na nuvem: o texto é enviado ao provedor escolhido.": "IA en la nube: el texto se envía al proveedor elegido.", "Instale o llama.cpp na aba Configurações de IA.": "Instala llama.cpp en la pestaña Configuración de IA.",
    "IA — Prompts para Vídeos e Imagens": "IA — Prompts para vídeos e imágenes", "Transforme roteiros e ideias em prompts visuais detalhados.": "Convierte guiones e ideas en prompts visuales detallados.", "Direção visual": "Dirección visual", "Tipo de prompt": "Tipo de prompt", "Vídeo (movimento e sequência)": "Vídeo (movimiento y secuencia)", "Imagem (composição estática)": "Imagen (composición estática)", "Ferramenta de destino (opcional)": "Herramienta de destino (opcional)", "Estilo visual e consistência (opcional)": "Estilo visual y consistencia (opcional)", "Número de cenas": "Número de escenas", "Determinar automaticamente": "Determinar automáticamente", "Idioma dos prompts": "Idioma de los prompts", "Inglês (recomendado para geradores)": "Inglés (recomendado para generadores)", "Roteiro, cenas ou ideia": "Guion, escenas o idea", "Gerar prompts com IA": "Generar prompts con IA", "Resultado — prompts visuais": "Resultado — prompts visuales",
    // avisos e progresso
    "(não comercial)": "(no comercial)", "Preparando o áudio...": "Preparando el audio...", "Whisper instalado ✔": "Whisper instalado ✔", "Whisper não instalado: rode o instalar.bat de novo": "Whisper no instalado: ejecuta instalar.bat de nuevo",
    "Escolha o arquivo de áudio.": "Elige el archivo de audio.", "Cole o texto do roteiro.": "Pega el texto del guion.", "O Whisper ainda não está instalado. Rode o instalar.bat de novo (ele instala o Whisper) e abra o programa outra vez.": "Whisper todavía no está instalado. Ejecuta instalar.bat de nuevo (instala Whisper) y vuelve a abrir el programa.",
    "Gerar timestamps": "Generar marcas de tiempo", "Preciso: o Whisper ouve o áudio e o roteiro é casado com o que ele ouviu. Na primeira vez baixa o modelo escolhido.": "Preciso: Whisper escucha el audio y alinea el guion con lo que oyó. La primera vez descarga el modelo elegido.",
    "Ouvindo o áudio com o Whisper (na primeira vez baixa o modelo; pode levar alguns minutos)...": "Escuchando el audio con Whisper (la primera vez descarga el modelo; puede tardar unos minutos)...", "Casando o roteiro com o que foi ouvido...": "Alineando el guion con lo escuchado...", "Analisando as pausas do áudio...": "Analizando las pausas del audio...",
    "Carregando o modelo de voz (na primeira vez demora alguns minutos)...": "Cargando el modelo de voz (la primera vez tarda unos minutos)...", "Pronto.": "Listo.",
    "O roteiro excede o limite de 2.000 linhas.": "El guion supera el límite de 2.000 líneas.", "Nenhum item concluído com legenda ainda.": "Todavía no hay elementos terminados con subtítulos.",
    "Deseja também excluir os pesos deste motor do cache Hugging Face compartilhado? Isso pode afetar outros aplicativos que usem exatamente esses mesmos arquivos.\n\nEscolha Cancelar para preservar o cache compartilhado.": "¿Eliminar también los pesos de este motor de la caché compartida de Hugging Face? Puede afectar a otras aplicaciones que usen esos mismos archivos.\n\nElige Cancelar para conservar la caché compartida.",
    "Desinstalação concluída.": "Desinstalación terminada.", "Limpeza concluída.": "Limpieza terminada.",
    "Modelo multilíngue de 4B parâmetros, quantização Q4_K_M. Download direto do repositório oficial Qwen.": "Modelo multilingüe de 4B parámetros, cuantización Q4_K_M. Descarga directa del repositorio oficial de Qwen.",
    "Bem melhor que o 4B para roteiros em português. Roda na CPU com 16 GB de RAM; mais rápido com GPU de 8 GB.": "Bastante mejor que el 4B para guiones. Funciona en la CPU con 16 GB de RAM; más rápido con una GPU de 8 GB.",
    "Textos mais elaborados. Pede 16 GB de RAM (32 GB recomendado) ou GPU de 12 GB; na CPU é lento.": "Textos más elaborados. Pide 16 GB de RAM (32 GB recomendado) o una GPU de 12 GB; en la CPU es lento.",
    "Qualidade de modelo grande com velocidade de modelo pequeno (só 3B ativos por palavra). Pede 32 GB de RAM.": "Calidad de modelo grande con velocidad de modelo pequeño (solo 3B activos por palabra). Pide 32 GB de RAM.",
    "Modelo aberto da OpenAI, bom em seguir instruções. Pede 16 GB de RAM livres ou GPU de 16 GB.": "Modelo abierto de OpenAI, bueno siguiendo instrucciones. Pide 16 GB de RAM libres o una GPU de 16 GB.",
    "Alternativa da IBM do mesmo porte do Qwen3 8B. Roda na CPU com 16 GB de RAM.": "Alternativa de IBM del mismo tamaño que Qwen3 8B. Funciona en la CPU con 16 GB de RAM.",
    "Gemma 3 4B Instruct em GGUF Q4_K_M. Requer leitura e aceite dos Gemma Terms of Use antes do download.": "Gemma 3 4B Instruct en GGUF Q4_K_M. Requiere leer y aceptar los Gemma Terms of Use antes de la descarga.",
    "Cole um roteiro, descrição de cena ou ideia. A IA transforma isso em prompts visuais organizados.": "Pega un guion, descripción de escena o idea. La IA lo convierte en prompts visuales organizados.",
    "Os prompts gerados aparecerão aqui. Revise e edite antes de copiar ou salvar.": "Los prompts generados aparecerán aquí. Revísalos y edítalos antes de copiar o guardar.",
    "Modelo Mark não baixado (42 MB).": "Modelo Mark no descargado (42 MB).", "Baixar agora": "Descargar ahora", "IA local (llama.cpp)": "IA local (llama.cpp)",
    "Português": "Português"
  };

  // Textos com um pedaço que muda (números, nomes, horários).
  var RULES = [
    [/^Motor: (.+?) · Voz: (.+?) · Criada: (.+)$/, "Motor: $1 · Voz: $2 · Creada: $3"],
    [/^(\d+) de (\d+) partes concluídas$/, "$1 de $2 partes terminadas"],
    [/^⏱ Tempo em andamento: ?/, "⏱ Tiempo en curso: "], [/^⏱ Tempo de geração: ?/, "⏱ Tiempo de generación: "],
    [/^(.+) · (\d+) parte\(s\)$/, "$1 · $2 parte(s)"], [/^(\d+) parte\(s\) estimada\(s\)\.$/, "$1 parte(s) estimada(s)."],
    [/^(.+) \(não comercial\)$/, "$1 (no comercial)"], [/^(.+) — Minha voz$/, "$1 — Mi voz"], [/^(.+) — Padrão$/, "$1 — Predefinida"],
    [/^(.+) — Voz do Estúdio de Voz$/, "$1 — Voz del Estudio de Voz"], [/^(.+) — Voz predefinida$/, "$1 — Voz predefinida"],
    [/^(Memória limpa\. )?Placa de vídeo: ([\d.,]+) de ([\d.,]+) GB em uso$/, function (m, a, b, c) { return (a ? "Memoria limpia. " : "") + "Tarjeta gráfica: " + b + " de " + c + " GB en uso"; }],
    [/^\((\d+) falas\)$/, "($1 diálogos)"], [/^(\d+) falas • (.+)$/, "$1 diálogos • $2"], [/^Fala (\d+) de (\d+): ?/, "Diálogo $1 de $2: "], [/^Trecho (\d+) de (\d+)/, "Fragmento $1 de $2"],
    [/^Carregando (.+) \(na primeira vez demora alguns minutos\)\.\.\./, "Cargando $1 (la primera vez tarda unos minutos)..."],
    [/^Código: /, "Código: "], [/^Pesos: /, "Pesos: "], [/^Clonagem: Sim$/, "Clonación: Sí"], [/^Clonagem: Não$/, "Clonación: No"],
    [/^Instalar (.+)$/, "Instalar $1"], [/^Falha: /, "Error: "], [/^Erro /, "Error "],
    [/^Não foi possível carregar a fila: /, "No se pudo cargar la cola: "], [/^Não foi possível carregar as vozes: /, "No se pudieron cargar las voces: "], [/^Não foi possível (iniciar|desinstalar): /, function (m, v) { return "No se pudo " + v + ": "; }],
    [/^Não foi possível iniciar a tarefa: /, "No se pudo iniciar la tarea: "], [/^Falha ao consultar motores: /, "Error al consultar los motores: "], [/^Erro na geração: /, "Error al generar: "],
    [/^Enviando pedido para /, "Enviando petición a "], [/^Geração concluída usando /, "Generación terminada con "], [/^Licença: /, "Licencia: "], [/^Espaço ocupado: /, "Espacio ocupado: "], [/^Peso estimado do arquivo: /, "Tamaño estimado del archivo: "], [/^Espaço livre recomendado: /, "Espacio libre recomendado: "],
    [/^Modelo local ativado: /, "Modelo local activado: "], [/^Modelo importado: /, "Modelo importado: "], [/^Ativando o modelo /, "Activando el modelo "], [/^Configuração salva\. Provedor atual: /, "Configuración guardada. Proveedor actual: "], [/^Teste concluído: /, "Prueba terminada: "], [/^Teste local: /, "Prueba local: "], [/^Sugestões: /, "Sugerencias: "], [/^Runtime ativo · modelo /, "Runtime activo · modelo "], [/^Runtime removido\. Espaço liberado: /, "Runtime eliminado. Espacio liberado: "], [/^Não consegui consultar o gerenciador de IA: /, "No se pudo consultar el gestor de IA: "],
    [/^Não consegui processar: (.*) \(o servidor do Social Sound está ligado\?\)$/, "No se pudo procesar: $1 (¿está abierto Social Sound?)"],
    [/^(\d+) acentos • (\d+) por extenso • (\d+) vírgulas(?: • motor: (.+))?$/, function (m, a, b, c, d) { return a + " acentos • " + b + " en letras • " + c + " comas" + (d ? " • motor: " + d : ""); }],
    [/^Falha ao remover a voz: /, "No se pudo quitar la voz: "], [/^Não consegui gerar outra versão desta voz: /, "No se pudo generar otra versión de esta voz: "],
    [/^Atalhos: /, "Atajos: "]
  ];
  // Frases usadas dentro de mensagens maiores (status com várias linhas).
  var LINES = [["Estalos corrigidos:", "Chasquidos corregidos:"], ["Salvo em:", "Guardado en:"]];

  var param = new URLSearchParams(location.search).get("lang"), active = param === "es";
  var SKIP = "script,style,textarea,pre,code,[data-no-i18n],[data-part-text],.candidate p,#library strong,#saida:not(.vazio)";
  var done = new WeakMap(), ATTRS = ["placeholder", "title", "aria-label"];

  function line(s) {
    var key = s.trim();
    if (!key) return s;
    var out = DICT[key];
    if (out === undefined) {
      for (var i = 0; i < RULES.length; i++) if (RULES[i][0].test(key)) { out = key.replace(RULES[i][0], RULES[i][1]); break; }
    }
    if (out === undefined) {
      out = key;
      LINES.forEach(function (p) { out = out.split(p[0]).join(p[1]); });
    }
    return out === key ? s : s.replace(key, function () { return out; });
  }
  function translate(s) {
    if (!s) return s;
    var whole = line(s);
    return whole !== s || s.indexOf("\n") < 0 ? whole : s.split("\n").map(line).join("\n");
  }
  window.SocialSoundES = { active: active, translate: translate };

  // Seletores de idioma das próprias páginas: ganham a opção Español.
  function languageSelects(root) {
    var list = root.matches && root.matches("select") ? [root] : root.querySelectorAll ? root.querySelectorAll("select") : [];
    [].forEach.call(list, function (sel) {
      var values = [].map.call(sel.options, function (o) { return o.value; });
      if (sel.dataset.es || sel.hasAttribute("data-no-i18n") || values.join() !== "pt-BR,en" || [].some.call(sel.options, function (o) { return !/^(Português|English)$/.test(o.textContent); })) return;
      sel.dataset.es = "1";
      var o = document.createElement("option"); o.value = "es"; o.textContent = "Español"; sel.appendChild(o);
      if (active) sel.value = "es";
      document.addEventListener("change", function (e) {
        if (e.target !== sel || sel.value !== "es") return;
        e.stopImmediatePropagation();
        var url = new URL(location.href); url.searchParams.set("lang", "es"); location.href = url.toString();
      }, true);
    });
  }
  function textNode(n) {
    if (done.get(n) === n.nodeValue) return;
    var p = n.parentElement;
    if (p && p.closest(SKIP) && !p.matches(".candidate p > strong")) return;
    var out = translate(n.nodeValue);
    done.set(n, out);
    if (out !== n.nodeValue) n.nodeValue = out;
  }
  function element(root) {
    if (root.nodeType === 3) { if (active) textNode(root); return; }
    if (root.nodeType !== 1) return;
    languageSelects(root);
    if (!active) return;
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), n;
    while ((n = walker.nextNode())) textNode(n);
    [root].concat([].slice.call(root.querySelectorAll("[placeholder],[title],[aria-label]"))).forEach(function (el) {
      ATTRS.forEach(function (a) { var v = el.getAttribute && el.getAttribute(a); if (v) { var t = translate(v); if (t !== v) el.setAttribute(a, t); } });
    });
  }
  function start() {
    if (active) {
      document.documentElement.lang = "es";
      document.title = translate(document.title);
      ["alert", "confirm"].forEach(function (name) { var native = window[name].bind(window); window[name] = function (m) { return native(translate(String(m))); }; });
    }
    element(document.body);
    new MutationObserver(function (list) {
      list.forEach(function (m) {
        if (m.type === "childList") [].forEach.call(m.addedNodes, element);
        else if (m.type === "characterData") element(m.target);
        else if (active) { var v = m.target.getAttribute(m.attributeName); if (v) { var t = translate(v); if (t !== v) m.target.setAttribute(m.attributeName, t); } }
      });
    }).observe(document.body, { childList: true, characterData: true, subtree: true, attributes: true, attributeFilter: ATTRS });
  }
  if (document.body) start(); else document.addEventListener("DOMContentLoaded", start);
})();
