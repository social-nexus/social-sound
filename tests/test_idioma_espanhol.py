"""Interface em espanhol: um tradutor só (server/idiomas/es.js) usado por todas as telas."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ES = ROOT / "server" / "idiomas" / "es.js"
PAGES = ["estudio_voz", "narracoes", "dialogo_web", "legenda_web", "motores", "roteiro_web", "ia-config", "ia-prompts", "ia-roteiros"]


def test_every_page_loads_the_spanish_translator():
    for page in PAGES:
        assert '<script src="/idiomas/es.js"></script>' in (ROOT / "server" / page / "index.html").read_text(encoding="utf-8"), page
    for page in (ROOT / "web" / "index.html", ROOT / "server" / "web" / "index.html"):
        assert '/idiomas/es.js' in page.read_text(encoding="utf-8")
    assert 'app.mount("/idiomas"' in (ROOT / "server" / "server.py").read_text(encoding="utf-8")


def test_voice_studio_stays_in_portuguese_by_default():
    page = (ROOT / "server" / "estudio_voz" / "index.html").read_text(encoding="utf-8")
    assert 'function applyLang(){if(LANG!=="en")return;' in page


def test_main_window_offers_spanish():
    shell = (ROOT / "server" / "estudio" / "index.html").read_text(encoding="utf-8")
    assert '<option value="es">Español</option>' in shell and '"t-fila":"Cola de Narraciones"' in shell
    assert 'APP_LANG=LANG_TEXT[lang]?lang:"pt-BR"' in shell


@pytest.mark.skipif(not shutil.which("node"), reason="precisa do Node")
def test_translation_of_fixed_and_variable_texts(tmp_path):
    runner = tmp_path / "t.js"
    runner.write_text("""
      const fs=require('fs');
      const run=(search)=>{const w={};w.self=w;w.top=w;const d={body:null,addEventListener(){}};
        new Function('window','document','location','NodeFilter',fs.readFileSync(process.argv[2],'utf8'))(w,d,{search,href:'',pathname:'/'},{});return w.SocialSoundES};
      const es=run('?lang=es');
      console.log(JSON.stringify({active:es.active,off:run('?lang=en').active,pt:run('').active,
        out:JSON.parse(process.argv[3]).map(es.translate)}));
    """, encoding="utf-8")
    texts = ["Fila e histórico", "  Adicionar à fila ", "3 de 8 partes concluídas", "Comedia — Minha voz",
             "Placa de vídeo: 1,2 de 6,0 GB em uso", "OmniVoice (não comercial)", "Meu roteiro sobre vozes", "Comedia"]
    run = subprocess.run(["node", str(runner), str(ES), json.dumps(texts)], capture_output=True, text=True, encoding="utf-8")
    assert run.returncode == 0, run.stderr
    data = json.loads(run.stdout)
    assert (data["active"], data["off"], data["pt"]) == (True, False, False)
    assert data["out"] == ["Cola e historial", "  Añadir a la cola ", "3 de 8 partes terminadas", "Comedia — Mi voz",
                           "Tarjeta gráfica: 1,2 de 6,0 GB en uso", "OmniVoice (no comercial)",
                           "Meu roteiro sobre vozes", "Comedia"]  # textos da pessoa não mudam


def test_dictionary_has_no_portuguese_left_in_the_translations():
    source = ES.read_text(encoding="utf-8").split("var RULES", 1)[0]
    for value in re.findall(r'":\s*"((?:[^"\\]|\\.)*)"', source):
        if value == "Português" or "(7 →" in value:
            continue
        assert not re.search(r"[ãõç]|\b(não|você|uma voz com|são)\b", value), value
