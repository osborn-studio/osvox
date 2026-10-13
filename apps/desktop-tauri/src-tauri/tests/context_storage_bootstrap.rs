use vox_agent_desktop_tauri_lib::{
    context_journal::FileAnchorStore, context_keys::fake::FakeKeyProvider, context_storage,
};
fn open(
    root: &std::path::Path,
    anchor: &std::path::Path,
    seed: u8,
) -> Result<
    (
        vox_agent_desktop_tauri_lib::context_journal::Journal,
        vox_agent_desktop_tauri_lib::context_private::SealedPrivateStore,
    ),
    vox_agent_desktop_tauri_lib::context_journal::JournalError,
> {
    context_storage::open(
        root,
        FakeKeyProvider::new([seed; 32]),
        Box::new(FileAnchorStore::new(anchor)),
    )
}
#[test]
fn restart_reuses_key_and_missing_or_wrong_key_never_replaces_original() {
    let temp = tempfile::tempdir().unwrap();
    let base = temp.path().canonicalize().unwrap();
    let root = base.join("storage");
    let anchors = base.join("anchors");
    let (team, private) = open(&root, &anchors, 1).unwrap();
    let id = team.key_id().as_str().to_string();
    drop(private);
    drop(team);
    let (team, private) = open(&root, &anchors, 1).unwrap();
    assert_eq!(id, team.key_id().as_str());
    drop(private);
    drop(team);
    let key = root.join("keys").join(format!("{id}.fake-test-only"));
    let before = std::fs::read(&key).unwrap();
    assert!(open(&root, &anchors, 2).is_err());
    assert_eq!(before, std::fs::read(&key).unwrap());
    std::fs::rename(&key, base.join("held-key")).unwrap();
    assert!(open(&root, &anchors, 1).is_err());
    assert!(!key.exists());
    assert_eq!(std::fs::read_dir(root.join("keys")).unwrap().count(), 0);
    assert_eq!(
        std::fs::read(root.join("private/key-id")).unwrap(),
        id.as_bytes()
    );
}
#[test]
fn foreign_private_data_is_not_adopted_and_second_process_is_busy() {
    let temp = tempfile::tempdir().unwrap();
    let base = temp.path().canonicalize().unwrap();
    let root = base.join("storage");
    let anchors = base.join("anchors");
    let (team, private) = open(&root, &anchors, 1).unwrap();
    assert!(open(&root, &anchors, 1).is_err());
    drop(private);
    drop(team);
    let binding = root.join("private/key-id");
    std::fs::rename(&binding, base.join("held-binding")).unwrap();
    let before = std::fs::read(root.join("private/mutations.sqlite")).unwrap();
    assert!(open(&root, &anchors, 1).is_err());
    assert!(!binding.exists());
    assert_eq!(
        before,
        std::fs::read(root.join("private/mutations.sqlite")).unwrap()
    );
}

#[test]
fn queued_plaintext_is_encrypted_and_same_event_survives_restart() {
    use vox_agent_desktop_tauri_lib::context_delivery::BackupPayload;
    let temp = tempfile::tempdir().unwrap();
    let base = temp.path().canonicalize().unwrap();
    let root = base.join("storage");
    let anchors = base.join("anchors");
    let (mut team, private) = open(&root, &anchors, 1).unwrap();
    let payload = BackupPayload::new(
        "event-1".into(),
        "team".into(),
        "synthetic-queue-marker".into(),
        None,
    )
    .unwrap();
    team.reserve("owner", &payload).unwrap();
    drop(private);
    drop(team);
    let (team, private) = open(&root, &anchors, 1).unwrap();
    assert_eq!(
        team.load("owner", "event-1")
            .unwrap()
            .unwrap()
            .payload
            .text(),
        "synthetic-queue-marker"
    );
    assert!(team.load("different-owner", "event-1").unwrap().is_none());
    drop(private);
    drop(team);
    let data = std::fs::read(root.join("team/db/journal.sqlite")).unwrap();
    assert!(!data
        .windows(b"synthetic-queue-marker".len())
        .any(|w| w == b"synthetic-queue-marker"));
}
