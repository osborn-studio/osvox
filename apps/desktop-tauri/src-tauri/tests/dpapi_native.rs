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
