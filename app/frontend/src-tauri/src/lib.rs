mod audio;
mod stt;

use std::process::Command;
use std::sync::Mutex;
use tauri::Manager;

use audio::{AudioCaptureHandle, AudioConfig};

struct ServerProcess(Mutex<Option<std::process::Child>>);
struct RecordingHandle(Mutex<Option<AudioCaptureHandle>>);
struct SttSettings(Mutex<SttConfig>);

#[derive(Clone)]
struct SttConfig {
    provider: String,     // "qwen-us", "qwen-cn", "openai", "siliconflow", "local", "auto"
    api_key: String,
    api_key_cn: String,
}

impl Default for SttConfig {
    fn default() -> Self {
        Self {
            provider: "auto".to_string(),
            api_key: String::new(),
            api_key_cn: String::new(),
        }
    }
}

/// Start recording via cpal (native audio capture, no Python needed)
#[tauri::command]
fn start_recording(recording: tauri::State<RecordingHandle>) -> Result<String, String> {
    let mut guard = recording.0.lock().map_err(|e| e.to_string())?;
    if guard.is_some() {
        return Err("Already recording".to_string());
    }

    let config = AudioConfig::default(); // 16kHz mono
    let handle = AudioCaptureHandle::start(config).map_err(|e| format!("Mic error: {}", e))?;

    *guard = Some(handle);
    Ok("recording".to_string())
}

/// Stop recording, run STT, post result to Python backend
#[tauri::command]
async fn stop_recording(
    recording: tauri::State<'_, RecordingHandle>,
    stt_settings: tauri::State<'_, SttSettings>,
) -> Result<String, String> {
    // Take the recording handle
    let pcm = {
        let mut guard = recording.0.lock().map_err(|e| e.to_string())?;
        match guard.take() {
            Some(mut handle) => handle.stop_and_take(),
            None => return Err("Not recording".to_string()),
        }
    };

    if pcm.is_empty() {
        return Err("No audio captured — microphone may not be connected".to_string());
    }

    let duration_secs = pcm.len() as f32 / 16000.0;
    let peak: i16 = pcm.iter().map(|s| s.abs()).max().unwrap_or(0);
    log::info!("Captured {:.1}s of audio ({} samples, peak={})", duration_secs, pcm.len(), peak);

    if peak == 0 {
        return Err("Microphone recorded silence — check microphone permission in System Settings > Privacy & Security > Microphone".to_string());
    }
    if peak < 100 {
        log::warn!("Very low audio level (peak={}), transcription may fail", peak);
    }

    // Build WAV and save to disk for the Python backend
    let wav = stt::build_wav(&pcm, 16000);
    let home = std::env::var("HOME").unwrap_or_default();
    let wav_path = format!("{}/.voxlog2/recording.wav", home);
    std::fs::create_dir_all(format!("{}/.voxlog2", home)).ok();
    std::fs::write(&wav_path, &wav).map_err(|e| format!("Failed to write WAV: {}", e))?;

    Ok(wav_path)
}

/// Send WAV to Python backend API for transcription + archival
#[tauri::command]
async fn send_recording_to_api(wav_path: String, agent: String) -> Result<String, String> {
    // Use reqwest directly from Rust instead of shelling out to Python
    let wav_data = std::fs::read(&wav_path).map_err(|e| format!("Read WAV: {}", e))?;

    let client = reqwest::Client::new();
    let file_part = reqwest::multipart::Part::bytes(wav_data)
        .file_name("recording.wav")
        .mime_str("audio/wav")
        .map_err(|e| e.to_string())?;

    let form = reqwest::multipart::Form::new()
        .part("audio", file_part)
        .text("source", "desktop")
        .text("env", "auto")
        .text("agent", agent)
        .text("target_app", "VoxLog V3");

    let resp = client
        .post("http://127.0.0.1:7890/v1/voice")
        .header("Authorization", "Bearer voxlog-dev-token")
        .multipart(form)
        .timeout(std::time::Duration::from_secs(30))
        .send()
        .await
        .map_err(|e| format!("API request failed: {}", e))?;

    let status = resp.status();
    let body = resp.text().await.map_err(|e| e.to_string())?;

    if !status.is_success() {
        return Err(format!("API error ({}): {}", status, body.chars().take(200).collect::<String>()));
    }

    // Keep WAV for debugging — copy to a debug path before removing
    let debug_wav = format!("{}/.voxlog2/last_recording.wav", std::env::var("HOME").unwrap_or_default());
    let _ = std::fs::copy(&wav_path, &debug_wav);
    std::fs::remove_file(&wav_path).ok();

    Ok(body)
}

/// Switch ASR provider
#[tauri::command]
fn switch_asr(provider: String, stt_settings: tauri::State<SttSettings>) -> Result<(), String> {
    let mut guard = stt_settings.0.lock().map_err(|e| e.to_string())?;
    guard.provider = provider;
    Ok(())
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .setup(|app| {
            if cfg!(debug_assertions) {
                app.handle().plugin(
                    tauri_plugin_log::Builder::default()
                        .level(log::LevelFilter::Info)
                        .build(),
                )?;
            }

            // Manage state
            app.manage(RecordingHandle(Mutex::new(None)));
            app.manage(SttSettings(Mutex::new(load_stt_config())));

            // Auto-start Python backend
            let server_child = start_backend();
            app.manage(ServerProcess(Mutex::new(server_child)));

            if let Some(window) = app.get_webview_window("main") {
                let _ = window.set_title("VoxLog V3");
                let _ = window.set_min_size(Some(tauri::LogicalSize::new(500.0, 400.0)));
            }

            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            start_recording,
            stop_recording,
            send_recording_to_api,
            switch_asr,
        ])
        .on_window_event(|window, event| {
            if let tauri::WindowEvent::Destroyed = event {
                if let Some(state) = window.try_state::<ServerProcess>() {
                    if let Ok(mut guard) = state.0.lock() {
                        if let Some(ref mut child) = *guard {
                            let _ = child.kill();
                        }
                    }
                }
            }
        })
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}

fn load_stt_config() -> SttConfig {
    let home = std::env::var("HOME").unwrap_or_default();
    let mut config = SttConfig::default();

    // Read API keys from .env files
    for env_path in [
        format!("{}/.voxlog2/.env", home),
        format!("{}/.voxlog/.env", home),
    ] {
        if let Ok(content) = std::fs::read_to_string(&env_path) {
            for line in content.lines() {
                if let Some((k, v)) = line.split_once('=') {
                    let k = k.trim();
                    let v = v.trim().trim_matches('"');
                    match k {
                        "DASHSCOPE_API_KEY" => config.api_key = v.to_string(),
                        "DASHSCOPE_API_KEY_CN" => config.api_key_cn = v.to_string(),
                        _ => {}
                    }
                }
            }
            if !config.api_key.is_empty() { break; }
        }
    }
    config
}

fn start_backend() -> Option<std::process::Child> {
    if check_health() {
        return None;
    }

    let home = std::env::var("HOME").unwrap_or_default();
    let voxlog_dir = format!("{}/voxlog", home);
    let venv_python = format!("{}/.venv/bin/python", voxlog_dir);
    let python = if std::path::Path::new(&venv_python).exists() { venv_python } else { "python3".to_string() };

    let mut envs: Vec<(String, String)> = Vec::new();
    for env_path in [format!("{}/.voxlog2/.env", home), format!("{}/.voxlog/.env", home)] {
        if let Ok(content) = std::fs::read_to_string(&env_path) {
            for line in content.lines() {
                if let Some((k, v)) = line.split_once('=') {
                    envs.push((k.trim().to_string(), v.trim().to_string()));
                }
            }
            if !envs.is_empty() { break; }
        }
    }

    let mut cmd = Command::new(&python);
    cmd.args(["-m", "uvicorn", "apps.desktop.server:app", "--host", "127.0.0.1", "--port", "7890", "--log-level", "info"])
       .current_dir(&voxlog_dir)
       .env("PYTHONPATH", &voxlog_dir);
    for (k, v) in &envs { cmd.env(k, v); }

    match cmd.spawn() {
        Ok(child) => {
            for _ in 0..15 {
                std::thread::sleep(std::time::Duration::from_millis(500));
                if check_health() { return Some(child); }
            }
            Some(child)
        }
        Err(_) => None,
    }
}

fn check_health() -> bool {
    std::net::TcpStream::connect_timeout(
        &"127.0.0.1:7890".parse().unwrap(),
        std::time::Duration::from_millis(500),
    ).is_ok()
}
