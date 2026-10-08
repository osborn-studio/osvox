use std::fs;
use std::io::Write;
use std::path::{Path, PathBuf};

const KEYRING_SERVICE: &str = "com.osborn.voxagent.desktop";
const LEGACY_KEYRING_SERVICE: &str = "com.voxlog2.desktop";
const LEGACY_SECRET_KEYS: [(&str, &str); 8] = [
    ("DASHSCOPE_API_KEY", "dashscope_key_us"),
    ("DASHSCOPE_API_KEY_CN", "dashscope_key_cn"),
    ("OPENAI_API_KEY", "openai_key"),
    ("SILICONFLOW_API_KEY", "siliconflow_key"),
    ("DOUBAO_API_KEY", "doubao_key"),
    ("ARK_API_KEY", "doubao_key"),
    ("ANTHROPIC_API_KEY", "anthropic_key"),
    ("VOXAGENT_LLM_API_KEY", "custom_llm_key"),
];

pub trait SecretStore {
    fn get(&self, name: &str) -> Result<Option<String>, String>;
    fn set(&self, name: &str, value: &str) -> Result<(), String>;
}

#[derive(Debug, Default, PartialEq, Eq)]
pub struct MigrationReport {
    pub files_scrubbed: usize,
    pub secrets_migrated: usize,
}

pub fn migrate_legacy_env_files(
    store: &dyn SecretStore,
    paths: &[PathBuf],
) -> Result<MigrationReport, String> {
    let mut report = MigrationReport::default();
    for path in paths {
        if !path.is_file() {
            continue;
        }
        let original = fs::read_to_string(path)
            .map_err(|error| format!("failed to read {}: {error}", path.display()))?;
        let mut kept_lines = Vec::new();
        let mut secrets = Vec::new();
        for line in original.lines() {
            if let Some((account, value)) = legacy_secret(line) {
                secrets.push((account, value));
            } else {
                kept_lines.push(line);
            }
        }
        if secrets.is_empty() {
            continue;
        }

        // Do not modify the source file until every credential-store write has
        // succeeded. A partially populated keyring is safe to retry because
        // existing values always win over legacy file values.
        for (account, value) in &secrets {
            if value.is_empty() || is_placeholder(value) || store.get(account)?.is_some() {
                continue;
            }
            store.set(account, value)?;
            report.secrets_migrated += 1;
        }

        let mut scrubbed = kept_lines.join("\n");
        if scrubbed.trim().is_empty() {
            scrubbed =
                "# Provider secrets migrated to the operating-system credential store.".to_string();
        }
        scrubbed.push('\n');
        atomic_replace(path, scrubbed.as_bytes())?;
        report.files_scrubbed += 1;
    }
    Ok(report)
}

// Supported production targets must have a compiled native credential backend.
#[cfg(all(
    any(target_os = "macos", target_os = "windows"),
    not(feature = "native-credentials")
))]
compile_error!("Vox Agent macOS/Windows requires native-credentials; mock storage is not allowed");

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum CredentialFailure {
    NoEntry,
    Locked,
    Backend,
}

impl CredentialFailure {
    pub fn code(self) -> &'static str {
        match self {
            Self::NoEntry => "credential_no_entry",
            Self::Locked => "credential_locked",
            Self::Backend => "credential_backend_failure",
        }
    }
}

fn classify_error(error: keyring::Error) -> CredentialFailure {
    match error {
        keyring::Error::NoEntry => CredentialFailure::NoEntry,
        keyring::Error::NoStorageAccess(_) => CredentialFailure::Locked,
        _ => CredentialFailure::Backend,
    }
}

/// Future cloud session code must use this fallible API, never get_secret().
/// Errors are bounded codes and cannot include backend data or secret bytes.
pub fn read_secret(name: &str) -> Result<Option<String>, CredentialFailure> {
    read_service_secret(KEYRING_SERVICE, name)
}

fn read_service_secret(service: &str, name: &str) -> Result<Option<String>, CredentialFailure> {
    let entry = keyring::Entry::new(service, name).map_err(classify_error)?;
    match entry.get_password() {
        Ok(value) => Ok(Some(value)),
        Err(keyring::Error::NoEntry) => Ok(None),
        Err(error) => Err(classify_error(error)),
    }
}

pub struct SystemSecretStore;

impl SecretStore for SystemSecretStore {
    fn get(&self, name: &str) -> Result<Option<String>, String> {
        if let Some(value) = read_secret(name).map_err(|error| error.code().to_string())? {
            return Ok(Some(value));
        }
        // Legacy provider compatibility migration remains explicit here; the
        // cloud-session read_secret API above has no write side effect.
        if let Some(value) = read_service_secret(LEGACY_KEYRING_SERVICE, name)
            .map_err(|error| error.code().to_string())?
        {
            self.set(name, &value)?;
            return Ok(Some(value));
        }
        Ok(None)
    }

    fn set(&self, name: &str, value: &str) -> Result<(), String> {
        let entry = keyring::Entry::new(KEYRING_SERVICE, name)
            .map_err(|error| classify_error(error).code().to_string())?;
        entry
            .set_password(value)
            .map_err(|error| classify_error(error).code().to_string())
    }
}

// Compatibility for legacy provider UI only; not a cloud session authority API.
pub fn get_secret(name: &str) -> Option<String> {
    SystemSecretStore.get(name).ok().flatten()
}

pub fn set_secret(name: &str, value: Option<String>) -> Result<(), String> {
    let entry = keyring::Entry::new(KEYRING_SERVICE, name)
        .map_err(|error| classify_error(error).code().to_string())?;
    match value {
        Some(secret) if !secret.trim().is_empty() => entry
            .set_password(secret.trim())
            .map_err(|error| classify_error(error).code().to_string()),
        Some(_) => match entry.delete_credential() {
            Ok(()) | Err(keyring::Error::NoEntry) => Ok(()),
            Err(error) => Err(classify_error(error).code().to_string()),
        },
        None => Ok(()),
    }
}

pub fn migrate_default_legacy_env_files() -> Result<MigrationReport, String> {
    let Some(home) = std::env::var_os("HOME").or_else(|| std::env::var_os("USERPROFILE")) else {
        return Ok(MigrationReport::default());
    };
    let home = PathBuf::from(home);
    migrate_legacy_env_files(
        &SystemSecretStore,
        &[
            home.join(".voxlog2").join(".env"),
            home.join(".voxlog").join(".env"),
        ],
    )
}

fn legacy_secret(line: &str) -> Option<(&'static str, String)> {
    let assignment = line
        .trim_start()
        .strip_prefix("export ")
        .unwrap_or_else(|| line.trim_start());
    let (key, raw_value) = assignment.split_once('=')?;
    let account = LEGACY_SECRET_KEYS
        .iter()
        .find_map(|(legacy_key, account)| (key.trim() == *legacy_key).then_some(*account))?;
    Some((account, unquote(raw_value.trim()).to_string()))
}

fn unquote(value: &str) -> &str {
    if value.len() >= 2 {
        let bytes = value.as_bytes();
        if (bytes[0] == b'"' && bytes[value.len() - 1] == b'"')
            || (bytes[0] == b'\'' && bytes[value.len() - 1] == b'\'')
        {
            return &value[1..value.len() - 1];
        }
    }
    value
}

fn is_placeholder(value: &str) -> bool {
    matches!(
        value,
        "sk-xxx" | "change-me" | "change-me-to-a-random-string"
    ) || value.starts_with("your-")
}

fn atomic_replace(path: &Path, contents: &[u8]) -> Result<(), String> {
    let parent = path
        .parent()
        .ok_or_else(|| format!("legacy environment path has no parent: {}", path.display()))?;
    let mut temporary = tempfile::NamedTempFile::new_in(parent)
        .map_err(|error| format!("failed to create migration file: {error}"))?;
    temporary
        .write_all(contents)
        .and_then(|()| temporary.as_file().sync_all())
        .map_err(|error| format!("failed to write migration file: {error}"))?;
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        temporary
            .as_file()
            .set_permissions(fs::Permissions::from_mode(0o600))
            .map_err(|error| format!("failed to secure migration file: {error}"))?;
    }
    temporary
        .persist(path)
        .map_err(|error| format!("failed to replace {}: {}", path.display(), error.error))?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::{Cell, RefCell};
    use std::collections::HashMap;
    use std::fs;
    use tempfile::tempdir;

    #[derive(Default)]
    struct MemoryStore {
        values: RefCell<HashMap<String, String>>,
        fail_writes: Cell<bool>,
    }

    impl SecretStore for MemoryStore {
        fn get(&self, name: &str) -> Result<Option<String>, String> {
            Ok(self.values.borrow().get(name).cloned())
        }

        fn set(&self, name: &str, value: &str) -> Result<(), String> {
            if self.fail_writes.get() {
                return Err("credential store unavailable".to_string());
            }
            self.values
                .borrow_mut()
                .insert(name.to_string(), value.to_string());
            Ok(())
        }
    }

    #[test]
    fn classifies_missing_locked_and_backend_without_details() {
        assert_eq!(
            classify_error(keyring::Error::NoEntry),
            CredentialFailure::NoEntry
        );
        assert_eq!(
            classify_error(keyring::Error::NoStorageAccess(Box::new(
                std::io::Error::other("sensitive-backend-data")
            ))),
            CredentialFailure::Locked
        );
        assert_eq!(
            classify_error(keyring::Error::BadEncoding(b"private".to_vec())),
            CredentialFailure::Backend
        );
        assert!(!CredentialFailure::Backend.code().contains("private"));
    }

    #[test]
    #[cfg(any(target_os = "macos", target_os = "windows"))]
    fn default_credential_builder_is_native_without_reading_any_secret() {
        let entry = keyring::Entry::new("voxagent-synthetic-backend-probe", "synthetic").unwrap();
        #[cfg(target_os = "macos")]
        assert!(entry.get_credential().is::<keyring::macos::MacCredential>());
        #[cfg(target_os = "windows")]
        assert!(entry
            .get_credential()
            .is::<keyring::windows::WinCredential>());
    }

    #[test]
    fn migrates_allowlisted_secrets_and_preserves_non_secret_settings() {
        let temp = tempdir().unwrap();
        let path = temp.path().join(".env");
        fs::write(
            &path,
            "# VoxLog\nDASHSCOPE_API_KEY=\"dash-secret\"\nOPENAI_API_KEY=openai-secret\nDOUBAO_API_KEY=doubao-secret\nANTHROPIC_API_KEY=anthropic-secret\nVOXLOG_ENV=home\n",
        )
        .unwrap();
        let store = MemoryStore::default();

        let report = migrate_legacy_env_files(&store, std::slice::from_ref(&path)).unwrap();
        let scrubbed = fs::read_to_string(path).unwrap();

        assert_eq!(report.files_scrubbed, 1);
        assert_eq!(report.secrets_migrated, 4);
        assert_eq!(
            store.get("dashscope_key_us").unwrap().as_deref(),
            Some("dash-secret")
        );
        assert_eq!(
            store.get("openai_key").unwrap().as_deref(),
            Some("openai-secret")
        );
        assert_eq!(
            store.get("doubao_key").unwrap().as_deref(),
            Some("doubao-secret")
        );
        assert_eq!(
            store.get("anthropic_key").unwrap().as_deref(),
            Some("anthropic-secret")
        );
        assert!(scrubbed.contains("VOXLOG_ENV=home"));
        assert!(!scrubbed.contains("API_KEY"));
        assert!(!scrubbed.contains("secret"));
    }

    #[test]
    fn never_overwrites_an_existing_credential_but_still_scrubs_the_file() {
        let temp = tempdir().unwrap();
        let path = temp.path().join(".env");
        fs::write(&path, "OPENAI_API_KEY=legacy-value\n").unwrap();
        let store = MemoryStore::default();
        store
            .values
            .borrow_mut()
            .insert("openai_key".to_string(), "current-value".to_string());

        let report = migrate_legacy_env_files(&store, std::slice::from_ref(&path)).unwrap();

        assert_eq!(report.secrets_migrated, 0);
        assert_eq!(
            store.get("openai_key").unwrap().as_deref(),
            Some("current-value")
        );
        assert!(!fs::read_to_string(path).unwrap().contains("legacy-value"));
    }

    #[test]
    fn scrubs_example_placeholders_without_saving_them_as_credentials() {
        let temp = tempdir().unwrap();
        let path = temp.path().join(".env");
        fs::write(&path, "OPENAI_API_KEY=sk-xxx\nVOXLOG_ENV=home\n").unwrap();
        let store = MemoryStore::default();

        let report = migrate_legacy_env_files(&store, std::slice::from_ref(&path)).unwrap();

        assert_eq!(report.files_scrubbed, 1);
        assert_eq!(report.secrets_migrated, 0);
        assert_eq!(store.get("openai_key").unwrap(), None);
        assert_eq!(fs::read_to_string(path).unwrap(), "VOXLOG_ENV=home\n");
    }

    #[test]
    fn leaves_the_env_file_unchanged_when_secure_storage_fails() {
        let temp = tempdir().unwrap();
        let path = temp.path().join(".env");
        let original = "OPENAI_API_KEY=must-not-be-lost\nVOXLOG_ENV=office\n";
        fs::write(&path, original).unwrap();
        let store = MemoryStore::default();
        store.fail_writes.set(true);

        let error = migrate_legacy_env_files(&store, std::slice::from_ref(&path)).unwrap_err();

        assert!(error.contains("credential store unavailable"));
        assert_eq!(fs::read_to_string(path).unwrap(), original);
    }
}
