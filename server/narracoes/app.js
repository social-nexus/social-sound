const API="/api/narration";
const UI_LANG=new URLSearchParams(location.search).get("lang")==="en"?"en":"pt-BR";
const UI_STR={"en":{
"Na fila":"Queued","Em andamento":"In progress","Concluída":"Completed","Falhou":"Failed","Interrompida":"Interrupted",
"Nenhuma narração na fila ainda.":"No narrations in the queue yet.","Baixar legenda (.srt)":"Download subtitles (.srt)","Placa de vídeo:":"Graphics card:","de":"of","em uso":"in use","Memória limpa.":"Memory cleared.","Outros programas estão ocupando a placa de vídeo. Feche o que puder (Blender, jogos, navegadores) antes de gerar, ou a narração ficará lenta.":"Other programs are using the graphics card. Close what you can (Blender, games, browsers) before generating, or the narration will be slow.","Gerando… pode levar alguns minutos":"Generating… this may take a few minutes","O texto da parte não pode ficar vazio.":"The part text cannot be empty.",
"Parte ":"Part ","de ":" of ","pendente":"pending",
"Regenerar esta parte":"Regenerate this part","Nova versão — aguardando sua aprovação":"New version — awaiting your approval",
"Aprovar e substituir":"Approve and replace","Descartar":"Discard",
"Narração ":"Narration ","parte(s)":" part(s)",
"Motor: ":"Engine: ","· Voz: ":" · Voice: ","· Criada: ":" · Created: ",
" partes concluídas":" parts completed",
"Tempo em andamento: ":"Elapsed time: ","Tempo de geração: ":"Generation time: ",
"Áudio completo":"Full audio","Baixar áudio completo":"Download full audio",
"Ver partes e versões":"View parts and versions",
"↑ Subir":"↑ Move up","↓ Descer":"↓ Move down","Remover da fila":"Remove from queue",
"Tentar novamente":"Retry","Nenhuma voz encontrada":"No voices found",
"Voz predefinida":"Preset voice","Voz automática":"Automatic voice",
"Clonar voz com áudio de referência":"Clone voice from reference audio",
"Criar voz por descrição":"Create voice from description",
"Minha voz":"My voice","Padrão":"Preset",
"Supertonic 3 usa 10 vozes predefinidas. Clonagem de áudio não está disponível.":"Supertonic 3 has 10 preset voices. Audio cloning is not available.",
"OmniVoice é somente para uso não comercial. Use apenas sua voz ou uma voz com autorização.":"OmniVoice is non-commercial only. Use only your own voice or a voice you have permission to use.",
"F5-TTS PT-BR é um modelo comunitário experimental e somente para uso não comercial. Use uma voz autorizada.":"F5-TTS Brazilian Portuguese is an experimental community model for non-commercial use only. Use an authorized voice.",
"O VoxCPM2 aceita vozes salvas e vozes predefinidas.":"VoxCPM2 supports saved and preset voices.",
"Erro ":"Error ","Não foi possível carregar a fila: ":"Could not load queue: ","Fila ativa":"Queue active","Fila pausada após o trabalho atual":"Queue paused after current job","Continuar fila":"Resume queue","Pausar após a atual":"Pause after current job","Adicionada à fila.":"Added to queue.","parte(s) estimada(s).":" estimated part(s).","Cole ou carregue o texto primeiro.":"Paste or load text first.","Selecione o áudio de referência.":"Select reference audio.","Informe a transcrição do áudio de referência.":"Enter the reference audio transcript.","Não foi possível carregar as vozes: ":"Could not load voices: ","Não foi possível carregar o catálogo de motores.":"Could not load engine catalog.","Remover esta narração que ainda não começou?":"Remove this queued narration?","Motores com uso comercial permitido":"Engines with commercial use permitted","Motores não comerciais":"Non-commercial engines","Código:":"Code:","Pesos:":"Weights:","Clonagem:":"Voice cloning:","Download estimado:":"Estimated download:","Espaço recomendado:":"Recommended space:","Modelo e licença oficial":"Official model and license","Código":"Code","Licença tokenizer":"Tokenizer license","Liberar pesos baixados":"Release downloaded weights","Desinstalar e excluir":"Uninstall and delete","Modelo: ~400 MB · dependências: ~150–400 MB":"Model: ~400 MB · dependencies: ~150–400 MB","Espaço livre recomendado: ~1 GB":"Recommended free space: ~1 GB","Estimativa para o modelo ONNX e dependências Python; pode variar conforme cache e versões.":"Estimate for the ONNX model and Python dependencies; may vary by cache and versions.","Modelos: ~3 GB · dependências: ~2–4 GB":"Models: ~3 GB · dependencies: ~2–4 GB","Espaço livre recomendado: ~6 GB":"Recommended free space: ~6 GB","Estimativa baseada no repositório de modelos (aprox. 3 GB) e ambiente PyTorch CUDA separado. Pode variar por versões/cache.":"Estimate based on the model repository (~3 GB) and separate PyTorch CUDA environment. May vary by versions/cache.","Checkpoint/vocoder: ~1.6 GB · dependências: ~3–4 GB":"Checkpoint/vocoder: ~1.6 GB · dependencies: ~3–4 GB","Checkpoint PT-BR de 1.35 GB mais vocoder/vocab e ambiente PyTorch CUDA isolado; tamanho total varia conforme versões/cache.":"Brazilian Portuguese checkpoint (1.35 GB), vocoder/vocab and isolated PyTorch CUDA environment; total varies by version/cache.","Motor atualmente integrado. A licença permite uso comercial; o cartão do modelo proíbe impersonação, fraude e desinformação e recomenda identificar conteúdo gerado por IA.":"Engine is integrated. Commercial use is allowed; the model card prohibits impersonation, fraud and misinformation and recommends labeling AI-generated content.","Modelo ONNX leve, 31 idiomas incluindo português e 10 vozes predefinidas. O SDK Python oficial foi arquivado em setembro de 2026; a versão 1.3.1 permanece disponível, sem novas correções ou suporte. OpenRAIL-M impõe restrições de uso, inclusive contra impersonação sem consentimento e conteúdo enganoso.":"Lightweight ONNX model, 31 languages including Portuguese, and 10 preset voices. The official Python SDK was archived in September 2026; version 1.3.1 remains available without further fixes or support. OpenRAIL-M imposes use restrictions, including against impersonation without consent and deceptive content.","O código é Apache-2.0, mas os pesos oficiais são CC-BY-NC por restrições dos dados de treinamento. O tokenizer Higgs Audio V2 possui licença comunitária separada (https://huggingface.co/bosonai/higgs-audio-v2-tokenizer). Leia também esses termos. Não usar para conteúdo monetizado ou outras finalidades comerciais sem autorização/licença diferente.":"The code is Apache-2.0, but official weights are CC-BY-NC due to training-data restrictions. The Higgs Audio V2 tokenizer has a separate community license (https://huggingface.co/bosonai/higgs-audio-v2-tokenizer). Read those terms too. Do not use for monetized content or other commercial purposes without separate permission/licensing.","Checkpoint comunitário ajustado para português brasileiro, usando a API oficial F5-TTS. Pesos CC-BY-NC-4.0: somente uso não comercial. O checkpoint não é mantido pelo projeto oficial e a qualidade deve ser validada antes de uso em produção.":"Community checkpoint adapted for Brazilian Portuguese using the official F5-TTS API. CC-BY-NC-4.0 weights: non-commercial use only. The checkpoint is not maintained by the official project; validate quality before production use.","Desinstalar ":"Uninstall ","? O ambiente exclusivo será removido. Narrações e projetos serão preservados.":"? Its dedicated environment will be removed. Narrations and projects will be preserved.","Descarregar o VoxCPM2 da memória e liberar seus pesos baixados? O motor continuará integrado e poderá baixar os pesos novamente quando for usado.":"Unload VoxCPM2 from memory and free its downloaded weights? The engine remains integrated and can download them again when used.","Excluir também os pesos VoxCPM2 do cache Hugging Face compartilhado? Outros aplicativos que usem os mesmos arquivos poderão precisar baixá-los novamente.\n\nEscolha Cancelar para preservar os arquivos e apenas descarregar da memória.":"Also delete VoxCPM2 weights from the shared Hugging Face cache? Other apps may need to download them again.\n\nCancel to preserve files and only unload from memory.","Excluir também os pesos deste motor do cache Hugging Face compartilhado? Isso pode afetar outros aplicativos que usem os mesmos arquivos.\n\nEscolha Cancelar para preservar o cache.":"Also delete this engine's weights from the shared Hugging Face cache? This may affect other apps.\n\nCancel to preserve the cache.","Pesos VoxCPM2 liberados da memória/cache.":"VoxCPM2 weights released from memory/cache.","Motor removido.":"Engine removed."," Espaço liberado: ":" Space freed: ","Não foi possível desinstalar: ":"Could not uninstall: "
}};
const T=value=>UI_LANG==="en"?(UI_STR.en[value]||value):value;
const STATIC_EN={
"Divisão Inteligente de Narrações":"Smart Narration Splitter","Fila automática, persistente e sequencial — escolha entre os motores instalados ao adicionar uma narração.":"Automatic, persistent, sequential queue — choose an installed engine when adding a narration.",
"Adicionar narração à fila":"Add narration to queue","Texto da narração":"Narration text",
"Cole aqui uma narração curta ou longa. Textos longos serão divididos automaticamente, respeitando frases e palavras.":"Paste a short or long narration here. Long texts are automatically split at sentence and word boundaries.",
"Abrir arquivo TXT":"Open TXT file","Você também pode colar o texto diretamente.":"You can also paste the text directly.",
"Motor de voz":"Voice engine","Inserir direções de atuação":"Insert acting directions","Pausa Curta":"Short pause","Pausa 1s":"1s pause","Pausa Longa":"Long pause","Insere a tag <short pause> no texto":"Inserts the <short pause> tag","Insere a tag <pause 1s> no texto":"Inserts the <pause 1s> tag","Insere a tag <long pause> no texto":"Inserts the <long pause> tag","Pausa entre parágrafos (segundos)":"Pause between paragraphs (seconds)","Limpar a memória da placa depois de cada narração":"Clear GPU memory after each narration","Limpar memória agora":"Clear memory now","Gerar legenda SRT junto com o áudio":"Generate SRT subtitles with the audio","Máx. de caracteres por legenda":"Max characters per subtitle","Não foi possível abrir a pasta.":"Could not open the folder.","Voz própria do Chatterbox":"Chatterbox built-in voice","Chatterbox: uso comercial permitido. Clona a voz só pelo áudio, sem transcrição. Use apenas vozes com autorização.":"Chatterbox: commercial use allowed. Clones a voice from audio alone, no transcript needed. Use only authorized voices.","Voz":"Voice","Duração-alvo por parte":"Target duration per part","30 segundos":"30 seconds","45 segundos":"45 seconds","60 segundos":"60 seconds","90 segundos":"90 seconds","120 segundos":"120 seconds",
"Estilo / direção de voz (opcional)":"Voice style / direction (optional)","Ex.: voz calma, ritmo de documentário, tom acolhedor":"e.g. calm voice, documentary pace, warm tone",
"O VoxCPM2 aceita vozes salvas e vozes predefinidas.":"VoxCPM2 supports saved and preset voices.",
"Áudio de referência (WAV, FLAC ou OGG, até 25 MB)":"Reference audio (WAV, FLAC or OGG, up to 25 MB)",
"Transcrição exata do áudio de referência":"Exact reference audio transcript","Digite exatamente o que é falado no áudio enviado.":"Type exactly what is spoken in the uploaded audio.",
"Analisar divisão":"Analyze split","Adicionar à fila":"Add to queue","A duração é uma estimativa. O tamanho real de cada áudio varia conforme a voz, o ritmo e as pausas. A fila continua automaticamente e é recuperada quando o Social Sound é aberto novamente.":"Duration is an estimate. Actual audio length varies with voice, pace and pauses. The queue continues automatically and is restored when Social Sound is reopened.",
"Motores de voz e licenças":"Voice engines and licenses","Consultando catálogo de motores...":"Loading engine catalog...",
"O VoxCPM2 é o motor padrão. Supertonic 3 e OmniVoice são opcionais e usam ambientes separados. OmniVoice é somente para uso não comercial: os pesos CC-BY-NC e a licença comunitária do tokenizer devem ser respeitados.":"VoxCPM2 is the default engine. Supertonic 3 and OmniVoice are optional and use separate environments. OmniVoice is non-commercial only: respect the CC-BY-NC weights and community tokenizer license.",
"Fila e histórico":"Queue and history","Fila ativa":"Queue active","Pausar após a atual":"Pause after current","Atualizar":"Refresh","Carregando fila...":"Loading queue...",
"Você também pode colar o texto diretamente.":"You can also paste text directly.","Idioma":"Language",
"Produção":"Production","Código:":"Code:","Pesos:":"Weights:","Clonagem:":"Voice cloning:",
"Instalado":"Installed","Integrado":"Integrated","Opcional":"Optional","Sim":"Yes","Não":"No",
"Opcional · instalar pela aba Motores de Voz":"Optional · install from Voice Engines tab","Opcional · não instalado":"Optional · not installed",
"Modelo e licença oficial":"Official model and license","Código":"Code","Licença tokenizer":"Tokenizer license",
"Liberar pesos baixados":"Release downloaded weights","Desinstalar e excluir":"Uninstall and delete",
"Consultar catálogo de motores":"Load voice engine catalog","Não foi possível carregar o catálogo de motores.":"Could not load engine catalog.",
"Não foi possível carregar as vozes: ":"Could not load voices: ","Não foi possível carregar a fila: ":"Could not load queue: ",
"Erro ":"Error ","Não foi possível carregar a fila: ":"Could not load queue: ",
"Cole ou carregue o texto primeiro.":"Paste or load the text first.","Selecione o áudio de referência.":"Select reference audio.",
"Remover esta narração que ainda não começou?":"Remove this narration that has not started yet?",
"Remover esta narração que ainda não começou?":"Remove this queued narration?",
"Descarregar o VoxCPM2 da memória e liberar seus pesos baixados? O motor continuará integrado e poderá baixar os pesos novamente quando for usado.":"Unload VoxCPM2 from memory and free its downloaded weights? The engine remains integrated and can download the weights again when used.",
"Desinstalar ":"Uninstall ","? O ambiente exclusivo será removido. Narrações e projetos serão preservados.":"? Its dedicated environment will be removed. Narrations and projects will be preserved.",
"Excluir também os pesos VoxCPM2 do cache Hugging Face compartilhado? Outros aplicativos que usem os mesmos arquivos poderão precisar baixá-los novamente.\n\nEscolha Cancelar para preservar os arquivos e apenas descarregar da memória.":"Also delete VoxCPM2 weights from the shared Hugging Face cache? Other apps using these files may need to download them again.\n\nCancel to preserve files and only unload from memory.",
"Excluir também os pesos deste motor do cache Hugging Face compartilhado? Isso pode afetar outros aplicativos que usem os mesmos arquivos.\n\nEscolha Cancelar para preservar o cache.":"Also delete this engine's weights from the shared Hugging Face cache? This may affect other apps using the same files.\n\nCancel to preserve the cache.",
"Pesos VoxCPM2 liberados da memória/cache.":"VoxCPM2 weights released from memory/cache.","Motor removido.":"Engine removed.","Espaço liberado: ":" Space freed: ","Não foi possível desinstalar: ":"Could not uninstall: "
};
function applyStaticEnglish(){
if(UI_LANG!=="en")return;
document.documentElement.lang="en";
const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
let node;while((node=walker.nextNode())){const key=node.nodeValue.trim();if(STATIC_EN[key])node.nodeValue=node.nodeValue.replace(key,STATIC_EN[key]);}
document.querySelectorAll("[placeholder]").forEach(el=>{const key=el.placeholder.trim();if(STATIC_EN[key])el.placeholder=STATIC_EN[key];});
document.querySelectorAll("option").forEach(el=>{const key=el.textContent.trim();if(STATIC_EN[key])el.textContent=STATIC_EN[key];});
document.querySelectorAll("[title]").forEach(el=>{const key=el.title.trim();if(STATIC_EN[key])el.title=STATIC_EN[key];});
}

const $=id=>document.getElementById(id);
applyStaticEnglish();
function addQueueLanguageSelector(){
 if(window.self!==window.top)return;
 const header=document.querySelector(".top");if(!header||header.querySelector("#queue-ui-language"))return;
 const select=document.createElement("select");select.id="queue-ui-language";select.style.cssText="margin-left:auto;background:#0b1324;color:inherit;border:1px solid #29344a;border-radius:8px;padding:7px";
 for(const [value,label] of [["pt-BR","Português"],["en","English"]]){const option=document.createElement("option");option.value=value;option.textContent=label;select.appendChild(option);}
 select.value=UI_LANG;select.addEventListener("change",()=>{const url=new URL(location.href);if(select.value==="en")url.searchParams.set("lang","en");else url.searchParams.delete("lang");location.href=url.toString();});header.appendChild(select);
}
addQueueLanguageSelector();
let jobs=[];let queuePaused=false;let voicesData=null;const jobElapsed=new Map();function elapsedLabel(ms){const total=Math.max(0,Math.floor(ms/1000));return String(Math.floor(total/60)).padStart(2,"0")+":"+String(total%60).padStart(2,"0");}
const esc=value=>String(value??"").replace(/[&<>"']/g,ch=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[ch]));
const statusLabel=s=>T(({queued:"Na fila",processing:"Em andamento",completed:"Concluída",failed:"Falhou",interrupted:"Interrompida"}[s]||s));
async function request(url,options={}){const res=await fetch(url,options);if(!res.ok){let msg="Erro "+res.status;try{const d=await res.json();msg=d.detail||msg}catch{}throw new Error(msg)}return res.json()}
const CLONERS=["omnivoice","f5tts","chatterbox"];
const savedCloneVoices=engine=>(voicesData?.mine||[]).filter(v=>engine==="chatterbox"||v.has_transcript).map(v=>({id:engine+":mine:"+v.name,label:v.name+" — "+T("Voz do Estúdio de Voz")}));
function refreshVoiceOptions(){
 const engine=$("engine").value;let opts=[];
 if(engine==="supertonic3"){
  opts=["M1","M2","M3","M4","M5","F1","F2","F3","F4","F5"].map(v=>({id:"supertonic:"+v,label:v+" — "+T("Voz predefinida")}));
  $("styleField").style.display="none";$("omnivoiceFields").style.display="none";
  $("stylehint").textContent=T("Supertonic 3 usa 10 vozes predefinidas. Clonagem de áudio não está disponível.");
 }else if(engine==="omnivoice"){
  opts=[...savedCloneVoices("omnivoice"),{id:"omnivoice:auto",label:T("Voz automática")},{id:"omnivoice:clone",label:T("Clonar voz com áudio de referência")},{id:"omnivoice:design",label:T("Criar voz por descrição")}];
  $("omnivoiceFields").style.display="block";$("styleField").style.display="none";
  $("stylehint").textContent=T("OmniVoice é somente para uso não comercial. Use apenas sua voz ou uma voz com autorização.");
 }else if(engine==="chatterbox"){
  opts=[...savedCloneVoices("chatterbox"),{id:"chatterbox:auto",label:T("Voz própria do Chatterbox")},{id:"chatterbox:clone",label:T("Clonar voz com áudio de referência")}];
  $("omnivoiceFields").style.display="block";$("styleField").style.display="none";
  $("stylehint").textContent=T("Chatterbox: uso comercial permitido. Clona a voz só pelo áudio, sem transcrição. Use apenas vozes com autorização.");
 }else if(engine==="f5tts"){
  opts=[...savedCloneVoices("f5tts"),{id:"f5tts:clone",label:T("Clonar voz com áudio de referência")}];
  $("omnivoiceFields").style.display="block";$("styleField").style.display="none";
  $("stylehint").textContent=T("F5-TTS PT-BR é um modelo comunitário experimental e somente para uso não comercial. Use uma voz autorizada.");
 }else{
  if(voicesData){voicesData.mine.forEach(v=>opts.push({id:"mine:"+v.name,label:v.name+" — "+T("Minha voz")}));voicesData.presets.forEach(v=>opts.push({id:"preset:"+v.id,label:v.label+" — "+T("Padrão")}))}
  $("styleField").style.display="block";$("omnivoiceFields").style.display="none";
  $("stylehint").textContent=T("O VoxCPM2 aceita vozes salvas e vozes predefinidas.");
 }
 $("voice").innerHTML=opts.map(v=>'<option value="'+esc(v.id)+'">'+esc(v.label)+'</option>').join("")||'<option value="">'+T("Nenhuma voz encontrada")+'</option>';
 if(CLONERS.includes(engine))refreshOmniMode();
}
function refreshOmniMode(){
 const engine=$("engine").value;if(!CLONERS.includes(engine))return;
 const saved=$("voice").value.includes(":mine:");
 const mode=engine==="f5tts"||saved?"clone":($("voice").value.split(":")[1]||"auto");
 $("omnivoiceReferenceField").style.display=mode==="clone"&&!saved?"block":"none";
 const needsText=engine!=="chatterbox";$("omnivoiceReferenceText").style.display=needsText?"":"none";
 const textLabel=document.querySelector('label[for="omnivoiceReferenceText"]');if(textLabel)textLabel.style.display=needsText?"":"none";
 $("styleField").style.display=mode==="design"?"block":"none";
 if(mode==="design"){$("style").placeholder="Ex.: voz feminina adulta, grave, acolhedora, sotaque brasileiro, ritmo calmo";$("stylehint").textContent="Descreva as características desejadas. Não imite pessoa real sem autorização."}
}
async function loadVoices(){try{voicesData=await fetch("/voices").then(r=>r.json());refreshVoiceOptions()}catch(e){$("formerror").textContent=T("Não foi possível carregar as vozes: ")+e.message}}
// O catálogo, as licenças e a instalação ficam na aba Motores de Voz; aqui só se escolhe um motor instalado.
const ENGINE_KEY="socialsound:fila-motor";
async function loadEngines(){
 try{
  const data=await request(API+"/engines"),engines=(data.engines||[]).filter(e=>e.installed);
  const select=$("engine");let previous=select.value;try{previous=previous||localStorage.getItem(ENGINE_KEY)||"";}catch{}
  select.innerHTML=engines.map(e=>'<option value="'+esc(e.id)+'">'+esc(e.name)+(e.commercial_use?"":(UI_LANG==="en"?" (non-commercial)":" (não comercial)"))+'</option>').join("")||'<option value="voxcpm2">VoxCPM2</option>';
  if([...select.options].some(o=>o.value===previous))select.value=previous;
  $("enginehint").textContent=engines.length>1?"":T("Para usar outros motores, instale-os na aba Motores de Voz.");
  refreshVoiceOptions();
 }catch(e){$("formerror").textContent=T("Não foi possível carregar o catálogo de motores.");}
}
async function analyze(){const text=$("script").value.trim();if(!text)throw new Error(T("Cole ou carregue o texto primeiro."));const result=await request(API+"/split",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({text,target_seconds:Number($("duration").value)})});$("splitinfo").textContent=result.parts.length+T(" parte(s) estimada(s).");return result}
async function enqueue(){
 try{
  $("formerror").textContent="";
  const text=$("script").value.trim();if(!text)throw new Error("Cole ou carregue o texto primeiro.");
  const engine=$("engine").value,voice=$("voice").value;
  const savedVoice=voice.includes(":mine:");
  const mode=engine==="f5tts"||savedVoice?"clone":(engine==="omnivoice"||engine==="chatterbox")?(voice.split(":")[1]||"auto"):"auto";
  let reference_audio="";
  if(CLONERS.includes(engine)&&mode==="clone"&&!savedVoice){
   const file=$("omnivoiceReference").files[0];
   if(!file)throw new Error(T("Selecione o áudio de referência."));
   if(engine!=="chatterbox"&&!$("omnivoiceReferenceText").value.trim())throw new Error(T("Informe a transcrição do áudio de referência."));
   const form=new FormData();form.append("file",file);
   const uploaded=await request(API+"/omnivoice/reference",{method:"POST",body:form});
   reference_audio=uploaded.reference_audio;
  }
  await request(API+"/jobs",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({text,engine,voice,mode,reference_audio,reference_text:$("omnivoiceReferenceText").value,style:$("style").value,target_seconds:Number($("duration").value),para_pause:Math.min(5,Math.max(0,Number($("paraPause").value)||0)),make_srt:$("makeSrt").checked,srt_chars:Math.min(120,Math.max(15,Number($("srtChars").value)||42))})});
  $("script").value="";$("splitinfo").textContent=T("Adicionada à fila.");await refresh();
 }catch(e){$("formerror").textContent=e.message}
}
// Textos em edição ("id:parte" -> texto) e partes sendo geradas; sobrevivem às atualizações da lista.
const drafts=new Map(),generating=new Set();
function applyDrafts(root){root.querySelectorAll("[data-editor]").forEach(ed=>{const key=ed.dataset.editor,part=ed.closest(".part"),open=drafts.has(key),busy=generating.has(key),area=ed.querySelector("textarea");ed.hidden=!open;part.querySelector("[data-part-text]").hidden=open;part.querySelector("[data-part-actions]").hidden=open;if(open&&area.value!==drafts.get(key))area.value=drafts.get(key);area.disabled=busy;part.querySelectorAll("button").forEach(b=>b.disabled=busy);const go=ed.querySelector('[data-action="regen-text"]'),again=part.querySelector('[data-action="regen"]');for(const b of [go,again]){b.dataset.label=b.dataset.label||b.textContent;b.textContent=busy?T("Gerando… pode levar alguns minutos"):b.dataset.label}})}
$("jobs").addEventListener("input",e=>{const ed=e.target.closest("[data-editor]");if(ed)drafts.set(ed.dataset.editor,e.target.value)});
async function regeneratePart(job,part,text){const key=job+":"+part;generating.add(key);applyDrafts($("jobs"));try{await request(API+"/jobs/"+job+"/parts/"+part+"/regenerate",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(text===undefined?{}:{text})});drafts.delete(key)}finally{generating.delete(key);applyDrafts($("jobs"))}await refresh()}
let refreshTimer=null,refreshing=false;const jobHtmlCache=new Map();
const filaVisivel=()=>document.visibilityState==="visible"&&window.innerWidth>0&&window.innerHeight>0;
const filaOcupada=()=>jobs.some(j=>j.status==="processing"||(j.status==="queued"&&!queuePaused));
function scheduleRefresh(){clearTimeout(refreshTimer);refreshTimer=setTimeout(async()=>{if(filaVisivel())await refresh();scheduleRefresh()},filaOcupada()?2000:15000)}
let estavaOculta=!filaVisivel();
function aoMudarVisibilidade(){const visivel=filaVisivel();if(visivel&&estavaOculta){refresh();scheduleRefresh()}estavaOculta=!visivel}
document.addEventListener("visibilitychange",aoMudarVisibilidade);window.addEventListener("resize",aoMudarVisibilidade);
function updateTimers(){document.querySelectorAll("[data-elapsed]").forEach(el=>{const timer=jobElapsed.get(el.dataset.elapsed);if(timer)el.textContent=elapsedLabel((timer.end??Date.now())-timer.start)})}
setInterval(updateTimers,1000);
async function refresh(){if(refreshing)return;refreshing=true;try{const [data,queue]=await Promise.all([request(API+"/jobs"),request(API+"/queue/status")]);jobs=data.jobs||[];const now=Date.now();const parseQueueTime=value=>value?Date.parse(String(value).replace(" ","T")+"Z"):NaN;jobs.forEach(job=>{const started=parseQueueTime(job.started_at),ended=parseQueueTime(job.completed_at);if(Number.isFinite(started)){jobElapsed.set(job.id,{start:started,end:job.status==="processing"?null:(Number.isFinite(ended)?ended:started)});}else if(job.status==="processing"&&!jobElapsed.has(job.id)){jobElapsed.set(job.id,{start:now,end:null});}});queuePaused=!!queue.paused;if(document.activeElement!==$("cleanMemory"))$("cleanMemory").checked=queue.clean_memory!==false;loadGpu();$("queueStatus").textContent=queuePaused?T("Fila pausada após o trabalho atual"):T("Fila ativa");$("toggleQueue").textContent=queuePaused?T("Continuar fila"):T("Pausar após a atual");const candidates=await Promise.all(jobs.filter(j=>j.pending_candidates>0).map(async j=>{try{return [j.id,(await request(API+"/jobs/"+j.id+"/candidates")).candidates||[]]}catch{return [j.id,[]]}}));const byJob=Object.fromEntries(candidates);render(byJob)}catch(e){jobHtmlCache.clear();$("jobs").innerHTML='<div class="empty">'+T("Não foi possível carregar a fila: ")+esc(e.message)+'</div>'}finally{refreshing=false}}
function render(candidates){
 if(!jobs.length){jobHtmlCache.clear();$("jobs").innerHTML='<div class="panel empty">'+T("Nenhuma narração na fila ainda.")+'</div>';return}
 const labels=UI_LANG==="en"?{part:"Part",of:"of",pending:"pending",regen:"Regenerate this part",edit:"Edit text",generate:"Generate with this text",cancel:"Cancel",newText:"New text:",candidate:"New version — awaiting your approval",approve:"Approve and replace",discard:"Discard",narration:"Narration",parts:"parts",engine:"Engine",voice:"Voice",created:"Created",completed:"parts completed",elapsed:"Elapsed time",generation:"Generation time",fullAudio:"Full audio",download:"Open folder",details:"View parts and versions",up:"↑ Move up",down:"↓ Move down",remove:"Remove from queue",retry:"Retry"}:{part:"Parte",of:"de",pending:"pendente",regen:"Regenerar esta parte",edit:"Editar texto",generate:"Gerar com este texto",cancel:"Cancelar",newText:"Texto novo:",candidate:"Nova versão — aguardando sua aprovação",approve:"Aprovar e substituir",discard:"Descartar",narration:"Narração",parts:"parte(s)",engine:"Motor",voice:"Voz",created:"Criada",completed:"partes concluídas",elapsed:"Tempo em andamento",generation:"Tempo de geração",fullAudio:"Áudio completo",download:"Abrir pasta",details:"Ver partes e versões",up:"↑ Subir",down:"↓ Descer",remove:"Remover da fila",retry:"Tentar novamente"};
 const statusNames={queued:UI_LANG==="en"?"Queued":"Na fila",processing:UI_LANG==="en"?"In progress":"Em andamento",completed:UI_LANG==="en"?"Completed":"Concluída",failed:UI_LANG==="en"?"Failed":"Falhou",interrupted:UI_LANG==="en"?"Interrupted":"Interrompida",pending:labels.pending};
 const html=new Map(jobs.map(job=>[job.id,(()=>{
 const engineLabel=job.engine==="supertonic3"?"Supertonic 3":job.engine==="omnivoice"?"OmniVoice":job.engine==="f5tts"?"F5-TTS PT-BR":job.engine==="chatterbox"?"Chatterbox":"VoxCPM2";
 const done=job.parts.filter(p=>p.status==="completed"||p.status==="approved").length,pct=job.parts.length?Math.round(done/job.parts.length*100):0,timer=jobElapsed.get(job.id),elapsed='<span data-elapsed="'+esc(job.id)+'"></span>';
 const parts=job.parts.map((part,index)=>{const cand=(candidates[job.id]||[]).filter(c=>c.part_index===index);return '<div class="part"><div class="parthead"><strong>'+labels.part+' '+(index+1)+' '+labels.of+' '+job.parts.length+'</strong><span class="status">'+esc(statusNames[part.status]||part.status||labels.pending)+'</span></div><p data-part-text>'+esc(part.text)+'</p>'+(part.audio_url?'<audio controls preload="none" src="'+esc(part.audio_url)+'"></audio>':'')+(job.status==="completed"&&!cand.length?'<div class="actions" data-part-actions style="margin-top:8px"><button class="secondary" data-action="regen" data-job="'+job.id+'" data-part="'+index+'">'+labels.regen+'</button><button class="secondary" data-action="edit" data-job="'+job.id+'" data-part="'+index+'">'+labels.edit+'</button></div><div data-editor="'+job.id+':'+index+'" hidden><textarea maxlength="20000" style="min-height:110px;margin-top:8px"></textarea><div class="actions" style="margin-top:8px"><button data-action="regen-text" data-job="'+job.id+'" data-part="'+index+'">'+labels.generate+'</button><button class="secondary" data-action="edit-cancel" data-job="'+job.id+'" data-part="'+index+'">'+labels.cancel+'</button></div></div>':'')+cand.map(c=>'<div class="candidate"><strong>'+labels.candidate+'</strong>'+(c.text?'<p style="margin-top:8px"><strong>'+labels.newText+'</strong> '+esc(c.text)+'</p>':'')+'<audio controls preload="none" src="'+esc(c.audio_url)+'"></audio><div class="actions"><button class="success" data-action="approve" data-id="'+c.id+'">'+labels.approve+'</button><button class="danger" data-action="discard" data-id="'+c.id+'" data-key="'+job.id+':'+index+'" data-text="'+esc(c.text||'')+'">'+labels.discard+'</button></div></div>').join("")+'</div>'}).join("");
 return '<article class="job"><div class="jobhead"><h3>'+esc(job.folder||(labels.narration+' '+job.id.slice(0,8)))+' · '+job.parts.length+' '+labels.parts+'</h3><span class="status '+esc(job.status)+'">'+esc(statusLabel(job.status))+'</span></div><div class="small muted">'+labels.engine+': '+engineLabel+' · '+labels.voice+': '+esc(job.voice)+' · '+labels.created+': '+esc(job.created_at)+'</div><div class="progress"><span style="width:'+pct+'%"></span></div><div class="small muted">'+done+' '+labels.of+' '+job.parts.length+' '+labels.completed+'</div>'+(job.status==="processing"||job.status==="completed"&&timer?'<div class="small muted">⏱ '+(job.status==="processing"?labels.elapsed:labels.generation)+': '+elapsed+'</div>':'')+(job.error?'<p class="error">'+esc(job.error)+'</p>':'')+(job.audio_url?'<div style="margin:12px 0"><strong>'+labels.fullAudio+'</strong><audio controls src="'+esc(job.audio_url+'?v='+encodeURIComponent(job.updated_at||''))+'"></audio><div class="actions" style="margin-top:8px"><button class="secondary" data-action="open-folder" data-job="'+job.id+'">'+labels.download+'</button>'+(job.srt_url?'<a class="linkbtn secondary" href="'+esc(job.srt_url+'?v='+encodeURIComponent(job.updated_at||''))+'" download>'+T("Baixar legenda (.srt)")+'</a>':'')+'</div></div>':'')+'<details style="margin-top:14px"><summary style="cursor:pointer;font-weight:800">'+labels.details+'</summary><div class="parts" style="margin-top:12px">'+parts+'</div></details>'+(job.status==="queued"?'<div class="actions" style="margin-top:12px"><button class="secondary" data-action="move-up" data-job="'+job.id+'">'+labels.up+'</button><button class="secondary" data-action="move-down" data-job="'+job.id+'">'+labels.down+'</button><button class="danger" data-action="remove" data-job="'+job.id+'">'+labels.remove+'</button></div>':'')+(["failed","interrupted"].includes(job.status)?'<div class="actions" style="margin-top:12px"><button data-action="requeue" data-job="'+job.id+'">'+labels.retry+'</button></div>':'')+'</article>'
 })()]));
 const box=$("jobs");box.querySelectorAll(":scope > :not(article.job)").forEach(el=>el.remove());
 const ids=new Set(jobs.map(j=>j.id));
 box.querySelectorAll(":scope > article.job").forEach(el=>{if(!ids.has(el.dataset.id)){el.remove();jobHtmlCache.delete(el.dataset.id)}});
 let previous=null;
 for(const job of jobs){
  let el=box.querySelector(':scope > article.job[data-id="'+CSS.escape(job.id)+'"]');
  const code=html.get(job.id);
  if(!el||jobHtmlCache.get(job.id)!==code){
   const holder=document.createElement("div");holder.innerHTML=code;const fresh=holder.firstElementChild;fresh.dataset.id=job.id;
   const wasOpen=el&&el.querySelector("details")&&el.querySelector("details").open;
   if(wasOpen&&fresh.querySelector("details"))fresh.querySelector("details").open=true;
   const active=document.activeElement,typing=el&&el.contains(active)&&active.tagName==="TEXTAREA"?{key:active.closest("[data-editor]")?.dataset.editor,start:active.selectionStart,end:active.selectionEnd}:null;
   if(el)el.replaceWith(fresh);el=fresh;jobHtmlCache.set(job.id,code);applyDrafts(fresh);
   if(typing&&typing.key){const area=fresh.querySelector('[data-editor="'+typing.key+'"] textarea');if(area){area.focus({preventScroll:true});area.setSelectionRange(typing.start,typing.end)}}
  }
  if(previous?previous.nextElementSibling!==el:box.firstElementChild!==el){if(previous)previous.after(el);else box.prepend(el)}
  previous=el;
 }
 updateTimers();
}
$("preview").addEventListener("click",async()=>{try{$("formerror").textContent="";await analyze()}catch(e){$("formerror").textContent=e.message}});
$("enqueue").addEventListener("click",enqueue);$("refresh").addEventListener("click",refresh);$("engine").addEventListener("change",()=>{try{localStorage.setItem(ENGINE_KEY,$("engine").value);}catch{}refreshVoiceOptions();});window.addEventListener("focus",()=>{loadVoices();loadEngines();});$("voice").addEventListener("change",refreshOmniMode);
$("txtfile").addEventListener("change",async e=>{const file=e.target.files[0];if(file){$("script").value=await file.text();$("filelabel").textContent=file.name;e.target.value=""}});
$("jobs").addEventListener("click",async e=>{const b=e.target.closest("button[data-action]");if(!b)return;b.disabled=true;try{const action=b.dataset.action,job=b.dataset.job;if(action==="regen"){await regeneratePart(job,b.dataset.part)}else if(action==="edit"){b.disabled=false;const key=job+":"+b.dataset.part;drafts.set(key,b.closest(".part").querySelector("[data-part-text]").textContent);applyDrafts(b.closest(".job"));b.closest(".part").querySelector("textarea").focus()}else if(action==="edit-cancel"){b.disabled=false;drafts.delete(job+":"+b.dataset.part);applyDrafts(b.closest(".job"))}else if(action==="regen-text"){b.disabled=false;const text=(drafts.get(job+":"+b.dataset.part)||"").trim();if(!text)throw new Error(T("O texto da parte não pode ficar vazio."));await regeneratePart(job,b.dataset.part,text)}else if(action==="approve"){await request(API+"/candidates/"+b.dataset.id+"/approve",{method:"POST"});await refresh()}else if(action==="discard"){await request(API+"/candidates/"+b.dataset.id+"/discard",{method:"POST"});if(b.dataset.text)drafts.set(b.dataset.key,b.dataset.text);await refresh()}else if(action==="requeue"){await request(API+"/jobs/"+job+"/requeue",{method:"POST"});await refresh()}else if(action==="move-up"||action==="move-down"){await request(API+"/jobs/"+job+"/"+(action==="move-up"?"move-up":"move-down"),{method:"POST"});await refresh()}else if(action==="open-folder"){const r=await fetch("/api/pastas/abrir",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({tipo:"fila"})});if(!r.ok)throw new Error(T("Não foi possível abrir a pasta."));b.disabled=false}else if(action==="remove"){if(confirm(T("Remover esta narração que ainda não começou?"))){await request(API+"/jobs/"+job,{method:"DELETE"});await refresh()}else b.disabled=false}}catch(err){alert(err.message);b.disabled=false}});
$("toggleQueue").addEventListener("click",async()=>{const action=queuePaused?"resume":"pause";$("toggleQueue").disabled=true;try{await request(API+"/queue/"+action,{method:"POST"});await refresh()}catch(e){alert(e.message)}finally{$("toggleQueue").disabled=false}});
// Memória da placa de vídeo
async function loadGpu(){try{showGpu(await request("/api/memoria"))}catch{}}
function showGpu(d){const p=d.placa;if(!p){$("gpuStatus").textContent="";$("gpuWarning").hidden=true;return}const gb=v=>(v/1024).toFixed(1).replace(".",UI_LANG==="en"?".":",");$("gpuStatus").textContent=T("Placa de vídeo:")+" "+gb(p.usada_mb)+" "+T("de")+" "+gb(p.total_mb)+" GB "+T("em uso");const cheia=!d.modelo_carregado&&!filaOcupada()&&p.total_mb-p.usada_mb<4500;$("gpuWarning").hidden=!cheia;$("gpuWarning").textContent=cheia?"⚠ "+T("Outros programas estão ocupando a placa de vídeo. Feche o que puder (Blender, jogos, navegadores) antes de gerar, ou a narração ficará lenta."):""}
$("cleanMemory").addEventListener("change",async()=>{const box=$("cleanMemory");box.blur();try{await request(API+"/queue/clean-memory",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({enabled:box.checked})})}catch(e){box.checked=!box.checked;alert(e.message)}});
$("cleanNow").addEventListener("click",async()=>{const b=$("cleanNow");b.disabled=true;try{showGpu(await request("/api/memoria/limpar",{method:"POST"}));$("gpuStatus").textContent=T("Memória limpa.")+" "+$("gpuStatus").textContent}catch(e){alert(e.message)}finally{b.disabled=false}});
// Direções de atuação: inserem a tag onde está o cursor.
$("directions").addEventListener("click",e=>{const b=e.target.closest("button[data-tag]");if(!b)return;const area=$("script"),tag=" "+b.dataset.tag+" ",start=area.selectionStart??area.value.length,end=area.selectionEnd??start;area.value=area.value.slice(0,start)+tag+area.value.slice(end);area.focus();area.selectionStart=area.selectionEnd=start+tag.length});
$("makeSrt").addEventListener("change",()=>{$("srtCharsField").style.visibility=$("makeSrt").checked?"visible":"hidden"});
loadVoices();loadEngines();refresh();scheduleRefresh();
