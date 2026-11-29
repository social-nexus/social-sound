from pathlib import Path

APP_JS = Path(__file__).resolve().parents[1] / "server" / "ai_web" / "app.js"


def test_local_model_catalog_renders_download_actions_without_license_gate():
    source = APP_JS.read_text(encoding="utf-8")
    render = source.split("function renderModels(){", 1)[1].split("async function runJob(", 1)[0]
    # Models that do not require acceptance (e.g. Apache-2.0 Qwen) must still
    # receive the download button; license acceptance is only conditional UI.
    assert 'if(!m.installed){' in render
    assert 'button.textContent=T("Baixar modelo")' in render
    assert 'button.onclick=()=>downloadModel(m)' in render
    assert 'if(m.requires_license_acceptance){' in render
    assert 'button.disabled=!!m.requires_license_acceptance' in render
    assert 'button.disabled=!check.checked' in render
    assert 'activate.textContent=active?T("Modelo ativo"):T("Ativar modelo")' in render and 'activate.onclick=()=>activateModel(m)' in render


def test_script_generation_instructions_follow_selected_duration():
    source = APP_JS.read_text(encoding="utf-8")
    assert 'durationLabel=$("duration").selectedOptions[0]?.textContent||duration' in source
    assert 'const durationSeconds=duration==="60-70"?65' in source
    assert 'const characterLimit=Math.max(100,Math.round(durationSeconds*20))' in source
    assert 'approximately "+durationLabel' in source
    assert 'no máximo "+characterLimit.toLocaleString("pt-BR")+" caracteres' in source


def test_local_model_removal_preserves_runtime_and_other_models():
    source = APP_JS.read_text(encoding="utf-8")
    assert 'remove.textContent=T("Desinstalar e excluir")' in source
    assert 'Os pesos deste modelo serão removidos' in source
    assert 'O llama.cpp instalado, os outros modelos' in source
    assert 'm.size_bytes' in source
    assert 'result.removed_bytes' in source
    assert 'Espaço liberado:' in source


def test_cloud_provider_key_is_managed_only_in_ai_settings():
    app = APP_JS.read_text(encoding="utf-8")
    pages = APP_JS.parents[1]
    config = (pages / "ia-config" / "index.html").read_text(encoding="utf-8")
    assert 'async function removeProviderKey()' in app
    assert 'on("remove-key",' in app
    assert 'providersApi+"/key/"+encodeURIComponent(provider)' in app
    assert 'id="remove-key"' in config and 'data-workspace="config"' in config
    for name in ("ia-roteiros", "ia-prompts"):
        page = (pages / name / "index.html").read_text(encoding="utf-8")
        # As abas de geração só escolhem a IA; nada de chave, runtime ou download.
        assert 'id="ai-choice"' in page and 'id="open-config"' in page
        assert 'id="remove-key"' not in page and 'id="api-key"' not in page and 'id="models"' not in page


def test_generation_pages_bind_only_existing_elements():
    """A aba Prompts não tem 'Enviar para Narração'; um $("x").onclick em elemento ausente parava o script todo."""
    import re
    app = APP_JS.read_text(encoding="utf-8")
    assert not re.search(r'\$\("[\w-]+"\)\.(onclick|oninput|addEventListener)', app)
    assert not re.search(r'\$\("send-narration"\)\.classList', app)
    pages = APP_JS.parents[1]
    ids_used = set(re.findall(r'on\("([\w-]+)"', app))
    prompts = (pages / "ia-prompts" / "index.html").read_text(encoding="utf-8")
    for required in ("generate", "copy-output", "download-output", "ai-choice", "refresh-choices", "open-config"):
        assert required in ids_used and f'id="{required}"' in prompts


def test_choosing_another_local_model_activates_it_before_generating():
    app = APP_JS.read_text(encoding="utf-8")
    generate = app.split("async function generate(){", 1)[1].split("async function copyOutput(", 1)[0]
    assert 'if(p==="local")await ensureLocalModel(model)' in generate
    assert 'api+"/models/activate"' in app.split("async function ensureLocalModel(", 1)[1].split("function openConfig(", 1)[0]


def test_studio_opens_ai_settings_as_its_own_page():
    studio = (APP_JS.parents[1] / "estudio" / "index.html").read_text(encoding="utf-8")
    assert '"ia-config":{url:"/ia-config/"}' in studio
    assert 'e.data.tipo==="ir-para-aba"' in studio
    assert '</svg>Roteiros<' in studio and "Roteiros e Prompts" not in studio


def test_model_delete_confirmation_matches_generation_conflict_behavior():
    source = APP_JS.read_text(encoding="utf-8")
    assert "a exclusão será bloqueada" in source
    assert "você precisará tentar novamente quando terminar" in source


def test_ai_workspace_supports_english_static_and_dynamic_ui():
    source = APP_JS.read_text(encoding="utf-8")
    assert 'get("lang")==="en"' in source
    assert source.index("const UI_LANG=") < source.index("const providerNames=")
    assert '"AI — Scripts & Narration"' in source
    assert 'applyAIEnglish();' in source
    assert 'T("Baixar modelo")' in source
    assert 'T("Desinstalar e excluir")' in source
    assert 'T("Gerando…")' in source
    assert 'T("Geração concluída usando ")' in source
    assert 'T("Texto copiado para a área de transferência.")' in source
    assert 'T("Roteiro enviado para a área de Narração. Abra a aba Narração no menu lateral.")' in source
    assert 'T("Local AI (llama.cpp)")' in source or 'UI_LANG==="en"?"Local AI (llama.cpp)"' in source


def test_ai_workspaces_have_visible_language_selector():
    source = APP_JS.read_text(encoding="utf-8")
    assert "function addAILanguageSelector()" in source
    assert 'select.id="ai-ui-language"' in source
    assert 'url.searchParams.set("lang","en")' in source


def test_narration_react_page_has_visible_language_selector():
    app = (Path(__file__).resolve().parents[1] / "web" / "src" / "App.tsx").read_text(encoding="utf-8")
    assert 'id="ui-language"' in app
    assert 'value={UI_LANG}' in app
    assert 'url.searchParams.set("lang","en")' in app
    assert 'option value="pt-BR">Português' in app
    assert 'option value="en">English' in app


def test_narration_queue_static_ui_localizes_to_english():
    source = (Path(__file__).resolve().parents[1] / "server" / "narracoes" / "app.js").read_text(encoding="utf-8")
    assert 'get("lang")==="en"' in source
    assert "function applyStaticEnglish()" in source
    assert '"Divisão Inteligente de Narrações":"Smart Narration Splitter"' in source
    assert "applyStaticEnglish();" in source
    assert 'T("Fila ativa")' in source
    assert 'T("Pausar após a atual")' in source
    assert 'T("Adicionada à fila.")' in source
    assert "non-commercial" in source
    # Catálogo, licenças e desinstalação ficam só na aba Motores de Voz.
    html = (Path(__file__).resolve().parents[1] / "server" / "narracoes" / "index.html").read_text(encoding="utf-8")
    assert "Motores de voz e licenças" not in html and 'id="engines"' not in html
    assert ".filter(e=>e.installed)" in source and 'T("Para usar outros motores, instale-os na aba Motores de Voz.")' in source


def test_narration_queue_standalone_language_selector_is_not_duplicated_in_shell():
    source = (Path(__file__).resolve().parents[1] / "server" / "narracoes" / "app.js").read_text(encoding="utf-8")
    assert "function addQueueLanguageSelector()" in source
    assert 'select.id="queue-ui-language"' in source
    assert "if(window.self!==window.top)return;" in source
