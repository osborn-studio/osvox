mod audio;
mod bridge;
mod commands;
mod contracts;
mod engine_supervisor;
mod secrets;
mod state;
mod text_input;

use contracts::GlobalHotkeyEvent;
use state::AppState;
use tauri::Emitter;
use tauri_plugin_global_shortcut::{Builder as GlobalShortcutBuilder, ShortcutState};

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .manage(AppState::default())
        .plugin(
            GlobalShortcutBuilder::new()
                .with_handler(|app, shortcut, event| {
                    let phase = match event.state() {
                        ShortcutState::Pressed => "pressed",
                        ShortcutState::Released => "released",
                    };
                    let payload = GlobalHotkeyEvent {
                        accelerator: shortcut.to_string(),
                        phase: phase.to_string(),
                    };
                    let _ = app.emit("vox-agent://global-hotkey", payload.clone());
                    // Keep one compatibility release for an already-running legacy WebView.
                    let _ = app.emit("voxlog2://global-hotkey", payload);
                })
                .build(),
        )
        .invoke_handler(tauri::generate_handler![
            commands::list_audio_input_devices,
            commands::get_native_capture_status,
            commands::start_native_capture,
            commands::stop_native_capture,
            commands::inject_text,
            commands::start_agent_engine,
            commands::get_agent_engine_process,
            commands::get_agent_engine_health,
            commands::stop_agent_engine,
            commands::get_backend_base_url,
            commands::set_backend_base_url,
            commands::get_hotkey_config,
            commands::set_hotkey_config,
            commands::get_app_settings,
            commands::save_app_settings,
            commands::test_provider_settings,
            commands::preview_local_transcript,
            commands::preview_output_policy,
            commands::get_session_digest,
            commands::get_daily_digest,
            commands::get_project_digest,
            commands::rebuild_digest,
            commands::export_digest_to_obsidian,
            commands::export_digest_to_ai_mate_memory,
            commands::get_backend_health,
            commands::get_desktop_contract,
            commands::query_agent,
            commands::get_history,
            commands::get_agent_history,
            commands::get_agents,
            commands::get_recent_utterance,
            commands::dismiss_recent_utterance,
            commands::retry_recent_utterance,
            commands::set_recent_mode,
            commands::add_recent_dictionary_term,
            commands::undo_output,
            commands::upload_voice,
        ])
        .run(tauri::generate_context!())
        .expect("failed to run Vox Agent Desktop Tauri shell");
}
