//! Social Sound em janela própria: liga o servidor local sem janela preta, mostra as abas e,
//! ao fechar, encerra tudo o que ligou. A IA continua em Python, na pasta `server`.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::fs::{self, File};
use std::io::{Read, Write};
use std::net::{SocketAddr, TcpStream};
use std::os::windows::process::CommandExt;
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::time::{Duration, Instant};

use tauri::webview::{NewWindowResponse, WebviewWindowBuilder};
use tauri::{Url, WebviewUrl, WebviewWindow, WindowEvent};
use windows_sys::Win32::Foundation::{GetLastError, ERROR_ALREADY_EXISTS};
use windows_sys::Win32::System::JobObjects::*;
use windows_sys::Win32::System::Threading::{CreateMutexW, GetCurrentProcess};
use windows_sys::Win32::UI::WindowsAndMessaging::*;

const TITULO: &str = "Social Sound";
const ENTRADA: &str = "http://localhost:8000/estudio/";
const SEM_JANELA: u32 = 0x0800_0000; // CREATE_NO_WINDOW
const ESPERA: Duration = Duration::from_secs(300);

fn wide(s: &str) -> Vec<u16> {
    s.encode_utf16().chain(std::iter::once(0)).collect()
}

/// Pasta do Social Sound: a que contém `server\server.py`, a partir de onde o .exe está.
fn pasta_do_programa() -> Option<PathBuf> {
    let exe = std::env::current_exe().ok()?;
    let achada = exe
        .ancestors()
        .skip(1)
        .take(5)
        .find(|p| p.join("server").join("server.py").is_file())?;
    Some(achada.to_path_buf())
}

/// GET simples no servidor local; devolve o corpo se a resposta for 200.
fn consultar(caminho: &str, limite: Duration) -> Option<String> {
    let destino: SocketAddr = "127.0.0.1:8000".parse().ok()?;
    let mut s = TcpStream::connect_timeout(&destino, Duration::from_millis(800)).ok()?;
    s.set_read_timeout(Some(limite)).ok()?;
    s.set_write_timeout(Some(limite)).ok()?;
    write!(s, "GET {caminho} HTTP/1.0\r\nHost: localhost:8000\r\nConnection: close\r\n\r\n").ok()?;
    let mut bruto = Vec::new();
    s.read_to_end(&mut bruto).ok()?;
    let texto = String::from_utf8_lossy(&bruto).into_owned();
    let (cabecalho, corpo) = texto.split_once("\r\n\r\n")?;
    cabecalho.lines().next()?.contains(" 200").then(|| corpo.to_string())
}

fn servidor_pronto() -> bool {
    consultar("/voices", Duration::from_secs(4)).is_some_and(|c| c.contains("\"presets\""))
}

/// Todo processo aberto daqui em diante morre junto com o programa, mesmo se ele travar.
fn amarrar_processos() {
    unsafe {
        let job = CreateJobObjectW(std::ptr::null(), std::ptr::null());
        if job.is_null() {
            return;
        }
        let mut info: JOBOBJECT_EXTENDED_LIMIT_INFORMATION = std::mem::zeroed();
        info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE | JOB_OBJECT_LIMIT_BREAKAWAY_OK;
        SetInformationJobObject(
            job,
            JobObjectExtendedLimitInformation,
            &info as *const _ as *const _,
            std::mem::size_of_val(&info) as u32,
        );
        AssignProcessToJobObject(job, GetCurrentProcess());
        // O identificador fica aberto de propósito até o programa terminar.
    }
}

/// False quando já há um Social Sound aberto (e traz a janela dele para a frente).
fn primeira_janela() -> bool {
    unsafe {
        CreateMutexW(std::ptr::null(), 0, wide("SocialSound.JanelaPropria").as_ptr());
        if GetLastError() != ERROR_ALREADY_EXISTS {
            return true;
        }
        let janela = FindWindowW(std::ptr::null(), wide(TITULO).as_ptr());
        if !janela.is_null() {
            if IsIconic(janela) != 0 {
                ShowWindow(janela, SW_RESTORE);
            }
            SetForegroundWindow(janela);
        }
        false
    }
}

fn confirmar(texto: &str) -> bool {
    unsafe {
        let janela = FindWindowW(std::ptr::null(), wide(TITULO).as_ptr());
        MessageBoxW(
            janela,
            wide(texto).as_ptr(),
            wide(TITULO).as_ptr(),
            MB_YESNO | MB_ICONWARNING | MB_DEFBUTTON2,
        ) == IDYES
    }
}

fn abrir_no_navegador(url: &Url) {
    if matches!(url.scheme(), "http" | "https" | "mailto") {
        let _ = Command::new("rundll32.exe")
            .arg("url.dll,FileProtocolHandler")
            .arg(url.as_str())
            .creation_flags(SEM_JANELA | 0x0100_0000) // CREATE_BREAKAWAY_FROM_JOB: o navegador continua aberto
            .spawn();
    }
}

fn ligar_servidor(raiz: &Path, log: &Path) -> std::io::Result<Child> {
    if let Some(pasta) = log.parent() {
        fs::create_dir_all(pasta)?;
    }
    let saida = File::create(log)?;
    let bat = raiz.join("helper").join("servidor_oculto.bat");
    Command::new("cmd.exe")
        .raw_arg(format!("/d /s /c \"\"{}\"\"", bat.display()))
        .current_dir(raiz)
        .env("PYTHONUTF8", "1")
        .stdin(Stdio::null())
        .stdout(saida.try_clone()?)
        .stderr(saida)
        .creation_flags(SEM_JANELA)
        .spawn()
}

fn fim_do_log(log: &Path) -> String {
    let texto = String::from_utf8_lossy(&fs::read(log).unwrap_or_default()).into_owned();
    let linhas: Vec<&str> = texto.lines().filter(|l| !l.trim().is_empty()).collect();
    linhas[linhas.len().saturating_sub(15)..].join("\n")
}

fn mostrar_erro(janela: &WebviewWindow, titulo: &str, texto: &str, log: &str) {
    let args = serde_json::to_string(&[titulo, texto, log]).unwrap_or_default();
    // A tela pode ainda estar carregando: tenta até a função existir.
    let _ = janela.eval(format!(
        "(function t(n){{if(window.falhou)window.falhou(...{args});else if(n)setTimeout(()=>t(n-1),100)}})(50)"
    ));
}

/// Roda em segundo plano: liga o servidor (se preciso) e abre as abas quando ele responder.
fn preparar(janela: WebviewWindow) {
    let abrir = |j: &WebviewWindow| {
        let _ = j.navigate(Url::parse(ENTRADA).expect("endereço fixo"));
    };
    if servidor_pronto() {
        return abrir(&janela); // já estava ligado (iniciar.bat): usa esse e não o encerra ao fechar
    }
    let Some(raiz) = pasta_do_programa() else {
        return mostrar_erro(
            &janela,
            "Não encontrei o Social Sound",
            "Coloque o \"Social Sound.exe\" dentro da pasta do Social Sound, junto do instalar.bat.",
            "",
        );
    };
    if !raiz.join("server").join(".venv").join("Scripts").join("python.exe").is_file() {
        return mostrar_erro(
            &janela,
            "O Social Sound ainda não foi instalado",
            "Feche esta janela, execute o instalar.bat desta pasta e abra o programa de novo.",
            "",
        );
    }
    let log = raiz.join("logs").join("servidor.log");
    let mut filho = match ligar_servidor(&raiz, &log) {
        Ok(f) => f,
        Err(e) => return mostrar_erro(&janela, "Não consegui ligar o Social Sound", &e.to_string(), ""),
    };
    let inicio = Instant::now();
    loop {
        if servidor_pronto() {
            return abrir(&janela);
        }
        if matches!(filho.try_wait(), Ok(Some(_))) {
            return mostrar_erro(
                &janela,
                "O Social Sound não conseguiu ligar",
                "Estas foram as últimas mensagens. Se o problema continuar, execute o instalar.bat de novo.",
                &fim_do_log(&log),
            );
        }
        if inicio.elapsed() > ESPERA {
            return mostrar_erro(
                &janela,
                "O Social Sound está demorando demais para ligar",
                "Feche esta janela e abra o programa de novo.",
                &fim_do_log(&log),
            );
        }
        std::thread::sleep(Duration::from_millis(500));
    }
}

fn endereco_do_programa(url: &Url) -> bool {
    matches!(url.scheme(), "tauri" | "about" | "blob" | "data")
        || matches!(url.host_str(), Some("tauri.localhost"))
        || (matches!(url.host_str(), Some("localhost" | "127.0.0.1")) && url.port() == Some(8000))
}

fn main() {
    if !primeira_janela() {
        return;
    }
    amarrar_processos();
    tauri::Builder::default()
        .setup(|app| {
            let janela = WebviewWindowBuilder::new(app, "main", WebviewUrl::App("index.html".into()))
                .title(TITULO)
                .inner_size(1400.0, 900.0)
                .min_inner_size(900.0, 600.0)
                .center()
                .on_navigation(|url| {
                    let dentro = endereco_do_programa(url);
                    if !dentro {
                        abrir_no_navegador(url);
                    }
                    dentro
                })
                .on_new_window(|url, _| {
                    abrir_no_navegador(&url);
                    NewWindowResponse::Deny
                })
                .build()?;
            std::thread::spawn(move || preparar(janela));
            Ok(())
        })
        .on_window_event(|_, evento| {
            if let WindowEvent::CloseRequested { api, .. } = evento {
                let gerando = consultar("/api/memoria", Duration::from_secs(2))
                    .is_some_and(|c| c.contains("\"gerando\":true"));
                if gerando
                    && !confirmar("Há uma narração sendo gerada.\n\nSe fechar agora, ela será interrompida. Fechar mesmo assim?")
                {
                    api.prevent_close();
                }
            }
        })
        .run(tauri::generate_context!())
        .expect("erro ao abrir o Social Sound");
}
