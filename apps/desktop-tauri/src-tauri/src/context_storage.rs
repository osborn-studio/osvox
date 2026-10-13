//! Guarded startup of the team/private journals. No lost-key replacement.
use crate::context_journal::{AnchorStore, Journal, JournalError};
use crate::context_keys::{sync_dir, KeyProvider, KeyRing};
use crate::context_private::SealedPrivateStore;
use std::io::Write;
use std::path::Path;

fn safe_path(path: &Path) -> Result<(), JournalError> {
    if !path.is_absolute() {
        return Err(JournalError::UnsafePath);
    }
    for p in path.ancestors() {
        let metadata = match std::fs::symlink_metadata(p) {
            Ok(m) => Some(m),
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => None,
            Err(_) => return Err(JournalError::Io),
        };
        if let Some(m) = metadata {
            if m.file_type().is_symlink() {
                return Err(JournalError::UnsafePath);
            }
            #[cfg(windows)]
            {
                use std::os::windows::fs::MetadataExt;
                if m.file_attributes() & 0x400 != 0 {
                    return Err(JournalError::UnsafePath);
                }
            }
        }
    }
    Ok(())
}

pub fn open<P: KeyProvider>(
    root: &Path,
    provider: P,
    anchors: Box<dyn AnchorStore>,
) -> Result<(Journal, SealedPrivateStore), JournalError> {
    safe_path(root)?;
    std::fs::create_dir_all(root).map_err(|_| JournalError::Io)?;
    let keys_dir = root.join("keys");
    safe_path(&keys_dir)?;
    std::fs::create_dir_all(&keys_dir).map_err(|_| JournalError::Io)?;
    // Refuse key-file links/reparse points and foreign oversized files before read.
    for (n, entry) in std::fs::read_dir(&keys_dir)
        .map_err(|_| JournalError::Io)?
        .enumerate()
    {
        if n >= 256 {
            return Err(JournalError::Corrupt);
        }
        let entry = entry.map_err(|_| JournalError::Io)?;
        safe_path(&entry.path())?;
        let m = entry.metadata().map_err(|_| JournalError::Io)?;
        if !m.is_file() || m.len() > 65_536 {
            return Err(JournalError::Corrupt);
        }
    }
    let ring = KeyRing::new(&keys_dir, provider);
    let journal = Journal::open_preserving(&root.join("team"), &ring, anchors)?.into_journal();
    let private_dir = root.join("private");
    safe_path(&private_dir)?;
    std::fs::create_dir_all(&private_dir).map_err(|_| JournalError::Io)?;
    let binding = private_dir.join("key-id");
    safe_path(&binding)?;
    let db = private_dir.join("mutations.sqlite");
    safe_path(&db)?;
    for suffix in ["-journal", "-wal", "-shm"] {
        safe_path(&private_dir.join(format!("mutations.sqlite{suffix}")))?;
    }
    if binding.exists() {
        let m = std::fs::metadata(&binding).map_err(|_| JournalError::Io)?;
        if !m.is_file()
            || m.len() != 32
            || std::fs::read(&binding).map_err(|_| JournalError::Io)?
                != journal.key_id().as_str().as_bytes()
        {
            return Err(JournalError::Corrupt);
        }
    } else {
        // Never attach a new key to any surviving private data or orphan.
        if std::fs::read_dir(&private_dir)
            .map_err(|_| JournalError::Io)?
            .next()
            .is_some()
        {
            return Err(JournalError::Corrupt);
        }
        let mut temp =
            tempfile::NamedTempFile::new_in(&private_dir).map_err(|_| JournalError::Io)?;
        temp.write_all(journal.key_id().as_str().as_bytes())
            .map_err(|_| JournalError::Io)?;
        temp.as_file().sync_all().map_err(|_| JournalError::Io)?;
        std::fs::hard_link(temp.path(), &binding).map_err(|_| JournalError::Io)?;
        sync_dir(&private_dir).map_err(|_| JournalError::Io)?;
    }
    let keys = ring
        .open(journal.key_id())
        .map_err(|_| JournalError::KeyUnavailable)?;
    let private = SealedPrivateStore::open(&db, keys).map_err(|_| JournalError::Corrupt)?;
    Ok((journal, private))
}
