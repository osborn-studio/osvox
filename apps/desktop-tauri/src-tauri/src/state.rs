use serde::{Deserialize, Serialize};
use std::fs;
use std::path::PathBuf;
use std::sync::Mutex;

#[derive(Debug, Clone)]
pub struct AppConfig {
    pub backend_base_url: String,
    pub api_token: Option<String>,
    pub engine_api_token: Option<String>,
    pub local_stt_model: String,
}

impl Default for AppConfig {
    fn default() -> Self {
        Self {
            backend_base_url: "http://127.0.0.1:7901".to_string(),
            api_token: None,
            engine_api_token: None,
            local_stt_model: "base.en-q5_1".to_string(),
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(default)]
pub struct StoredSettings {
    pub backend_base_url: String,
    pub active_profile: String,
    pub digest_enhancement_enabled: bool,
    pub digest_enhancement_provider: String,
    pub obsidian_vault_dir: String,
    pub ai_mate_memory_dir: String,
    pub onboarding_completed: bool,
    pub hotkey_accelerator: String,
    pub hotkey_behavior: String,
    pub hotkey_enabled: bool,
    pub never_archive_apps: Vec<String>,
    pub fast_path_only_apps: Vec<String>,
    pub disable_direct_typing_apps: Vec<String>,
}

impl Default for StoredSettings {
    fn default() -> Self {
        Self {
            backend_base_url: "http://127.0.0.1:7901".to_string(),
            active_profile: "home".to_string(),
            digest_enhancement_enabled: true,
            digest_enhancement_provider: "auto".to_string(),
            obsidian_vault_dir: String::new(),
            ai_mate_memory_dir: String::new(),
            onboarding_completed: false,
            hotkey_accelerator: "CommandOrControl+Shift+Space".to_string(),
            hotkey_behavior: "hold".to_string(),
            hotkey_enabled: false,
            never_archive_apps: vec!["1password".to_string(), "keychain access".to_string()],
            fast_path_only_apps: vec!["cursor".to_string(), "claude".to_string()],
            disable_direct_typing_apps: vec![
                "terminal".to_string(),
                "iterm".to_string(),
                "warp".to_string(),
            ],
        }
    }
}

pub fn normalize_hotkey_behavior(value: &str) -> Result<String, String> {
    match value.trim().to_ascii_lowercase().as_str() {
        "" | "hold" => Ok("hold".to_string()),
        "toggle" => Ok("toggle".to_string()),
        _ => Err("hotkey behavior must be hold or toggle".to_string()),
    }
}

#[derive(Debug, Clone)]
pub struct HotkeyState {
    pub accelerator: String,
    pub enabled: bool,
    pub registered: bool,
}

impl Default for HotkeyState {
    fn default() -> Self {
        Self {
            accelerator: "CommandOrControl+Shift+Space".to_string(),
            enabled: false,
            registered: false,
        }
    }
}

pub struct AppState {
    pub audio: crate::audio::AudioCaptureState,
    pub config: Mutex<AppConfig>,
    pub engine: crate::engine_supervisor::EngineSupervisor,
    pub engine_events: crate::engine_operations::EngineEventStream,
    pub hotkey: Mutex<HotkeyState>,
    pub stored_settings: Mutex<StoredSettings>,
}

impl Default for AppState {
    fn default() -> Self {
        if let Err(error) = crate::secrets::migrate_default_legacy_env_files() {
            eprintln!("Vox Agent legacy secret migration skipped: {error}");
        }
        let stored_settings = load_stored_settings().unwrap_or_default();
        Self {
            audio: crate::audio::AudioCaptureState::default(),
            config: Mutex::new(AppConfig {
                backend_base_url: stored_settings.backend_base_url.clone(),
                api_token: crate::secrets::get_secret("backend_api_token"),
                engine_api_token: crate::secrets::get_secret("engine_admin_token"),
                local_stt_model: "base.en-q5_1".to_string(),
            }),
            engine: crate::engine_supervisor::EngineSupervisor::default(),
            engine_events: crate::engine_operations::EngineEventStream::default(),
            hotkey: Mutex::new(HotkeyState {
                accelerator: stored_settings.hotkey_accelerator.clone(),
                enabled: stored_settings.hotkey_enabled,
                registered: false,
            }),
            stored_settings: Mutex::new(stored_settings),
        }
    }
}

pub fn settings_file_path() -> PathBuf {
    let home = std::env::var_os("HOME")
        .or_else(|| std::env::var_os("USERPROFILE"))
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("."));
    home.join(".voxagent").join("desktop-settings.json")
}

fn legacy_settings_file_path() -> PathBuf {
    let home = std::env::var_os("HOME")
        .or_else(|| std::env::var_os("USERPROFILE"))
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("."));
    home.join(".voxlog2").join("desktop-settings.json")
}

pub fn load_stored_settings() -> Result<StoredSettings, String> {
    load_stored_settings_from(&settings_file_path(), &legacy_settings_file_path())
}

fn load_stored_settings_from(
    current_path: &std::path::Path,
    legacy_path: &std::path::Path,
) -> Result<StoredSettings, String> {
    if current_path.exists() {
        return load_settings_at(current_path);
    }
    if legacy_path.exists() {
        let settings = load_settings_at(legacy_path)?;
        save_settings_at(current_path, &settings)?;
        return Ok(settings);
    }
    Ok(StoredSettings::default())
}

pub fn save_stored_settings(settings: &StoredSettings) -> Result<(), String> {
    save_settings_at(&settings_file_path(), settings)
}

fn load_settings_at(path: &std::path::Path) -> Result<StoredSettings, String> {
    let text = fs::read_to_string(path).map_err(|err| err.to_string())?;
    serde_json::from_str(&text).map_err(|err| err.to_string())
}

fn save_settings_at(path: &std::path::Path, settings: &StoredSettings) -> Result<(), String> {
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent).map_err(|err| err.to_string())?;
    }
    let text = serde_json::to_string_pretty(settings).map_err(|err| err.to_string())?;
    fs::write(path, text).map_err(|err| err.to_string())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn legacy_settings_are_copied_to_the_vox_agent_location() {
        let root = tempfile::tempdir().expect("tempdir");
        let legacy = root.path().join(".voxlog2/desktop-settings.json");
        let current = root.path().join(".voxagent/desktop-settings.json");
        let settings = StoredSettings {
            active_profile: "office".to_string(),
            ..StoredSettings::default()
        };
        save_settings_at(&legacy, &settings).expect("legacy settings");

        let migrated = load_stored_settings_from(&current, &legacy).expect("migrate settings");

        assert_eq!(migrated.active_profile, "office");
        assert!(legacy.exists(), "migration must remain recoverable");
        assert!(current.exists());
    }

    #[test]
    fn hotkey_behavior_accepts_only_hold_or_toggle() {
        assert_eq!(normalize_hotkey_behavior(" HOLD ").unwrap(), "hold");
        assert_eq!(normalize_hotkey_behavior("").unwrap(), "hold");
        assert_eq!(normalize_hotkey_behavior("toggle").unwrap(), "toggle");
        assert!(normalize_hotkey_behavior("repeat").is_err());
    }
}
