//! Run only on Windows. Native evidence still needs named device/operator.
#![cfg(windows)]
use vox_agent_desktop_tauri_lib::context_keys::{
    dpapi::DpapiProvider, Aad, KeyId, KeyRing, RecordKind,
};

#[test]
fn native_key_child() {
    let Ok(path) = std::env::var("VOX_DPAPI_TEST_KEY_DIR") else {
        return;
    };
    let id = KeyId::parse(&std::env::var("VOX_DPAPI_TEST_KEY_ID").unwrap()).unwrap();
    let ring = KeyRing::new(std::path::Path::new(&path), DpapiProvider);
    let keys = ring.open(&id).unwrap();
    let aad = Aad::new(1, [1; 32], "synthetic-event", RecordKind::TeamBackup).unwrap();
    let sealed = std::fs::read(std::path::Path::new(&path).join("synthetic-record")).unwrap();
    assert_eq!(
        &*keys.open(&aad, &sealed).unwrap(),
        b"synthetic-native-marker"
    );
}

#[test]
fn native_key_and_encrypted_record_reopen_in_second_process() {
    let dir = tempfile::tempdir().unwrap();
    let ring = KeyRing::new(dir.path(), DpapiProvider);
    let keys = ring.create().unwrap();
    let id = keys.id().as_str().to_string();
    let aad = Aad::new(1, [1; 32], "synthetic-event", RecordKind::TeamBackup).unwrap();
    std::fs::write(
        dir.path().join("synthetic-record"),
        keys.seal(&aad, b"synthetic-native-marker").unwrap(),
    )
    .unwrap();
    drop(keys);
    let child = std::process::Command::new(std::env::current_exe().unwrap())
        .args(["--exact", "native_key_child"])
        .env("VOX_DPAPI_TEST_KEY_DIR", dir.path())
        .env("VOX_DPAPI_TEST_KEY_ID", id)
        .status()
        .unwrap();
    assert!(child.success());
}

/// Explicit synthetic ciphertext export, never real App keys or account data.
#[test]
#[ignore = "requires explicit new synthetic fixture destination"]
fn export_synthetic_foreign_user_fixture() {
    let path = std::env::var("VOX_DPAPI_FOREIGN_FIXTURE")
        .expect("explicit synthetic fixture path required");
    let path = std::path::Path::new(&path);
    std::fs::create_dir(path).expect("choose a NEW shared synthetic fixture directory");
    let ring = KeyRing::new(path, DpapiProvider);
    let keys = ring.create().unwrap();
    std::fs::write(path.join("fixture-key-id"), keys.id().as_str()).unwrap();
    assert!(ring.open(keys.id()).is_ok());
    use sha2::{Digest, Sha256};
    let bytes = std::fs::read(path.join(format!("{}.dpapi", keys.id().as_str()))).unwrap();
    std::fs::write(
        path.join("fixture-key-sha256"),
        format!("{:x}", Sha256::digest(bytes)),
    )
    .unwrap();
}

/// Run as the second user, against only the above synthetic ciphertext.
#[test]
#[ignore = "must run as the named second Windows user"]
fn different_user_cannot_unwrap_fixture() {
    let path = std::env::var("VOX_DPAPI_FOREIGN_FIXTURE")
        .expect("explicit synthetic fixture path required");
    let path = std::path::Path::new(&path);
    let id = KeyId::parse(&std::fs::read_to_string(path.join("fixture-key-id")).unwrap()).unwrap();
    let key_file = path.join(format!("{}.dpapi", id.as_str()));
    // Prove file read access first: ACL denial cannot count as DPAPI rejection.
    let before = std::fs::read(&key_file).unwrap();
    assert!(!before.is_empty());
    use sha2::{Digest, Sha256};
    assert_eq!(
        format!("{:x}", Sha256::digest(&before)),
        std::fs::read_to_string(path.join("fixture-key-sha256")).unwrap()
    );
    let ring = KeyRing::new(path, DpapiProvider);
    assert!(ring.open(&id).is_err());
    assert_eq!(before, std::fs::read(&key_file).unwrap());
}
