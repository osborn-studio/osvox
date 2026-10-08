//! Opt-in native OS store qualification; uses only one new synthetic credential.
//! Run explicitly on a designated Windows runner/device. Default suites skip it.
#![cfg(any(target_os = "windows", target_os = "macos"))]
use std::process::{Command, Stdio};
use std::time::{Duration, Instant};

const SERVICE: &str = "com.osborn.voxagent.qualification.synthetic";
const VALUE: &str = "synthetic-qualification-only-not-a-user-secret";

#[test]
#[ignore = "requires explicit native credential qualification"]
fn credential_child_readback() {
    let Ok(account) = std::env::var("VOX_SYNTHETIC_CREDENTIAL_PROBE_ACCOUNT") else {
        return;
    };
    let entry = keyring::Entry::new(SERVICE, &account).unwrap();
    assert_eq!(entry.get_password().unwrap(), VALUE);
}

struct ProbeCleanup<'a> {
    entry: &'a keyring::Entry,
    complete: bool,
}
impl ProbeCleanup<'_> {
    fn clean(&mut self) -> bool {
        self.complete = matches!(
            self.entry.delete_credential(),
            Ok(()) | Err(keyring::Error::NoEntry)
        );
        self.complete
    }
}
impl Drop for ProbeCleanup<'_> {
    fn drop(&mut self) {
        if !self.complete {
            let _ = self.clean();
        }
    }
}

#[test]
#[ignore = "writes one synthetic OS credential; requires explicit host qualification"]
fn credential_roundtrip_across_processes() {
    let temp = tempfile::tempdir().unwrap();
    let account = format!(
        "probe-{}-{}",
        std::process::id(),
        temp.path().file_name().unwrap().to_string_lossy()
    );
    let entry = keyring::Entry::new(SERVICE, &account).unwrap();
    assert!(matches!(entry.get_password(), Err(keyring::Error::NoEntry)));
    entry.set_password(VALUE).unwrap();
    let mut cleanup = ProbeCleanup {
        entry: &entry,
        complete: false,
    };
    // Attempt cleanup before reporting a failure and also during panic unwinding.
    let outcome: std::io::Result<bool> = (|| {
        let mut child = Command::new(std::env::current_exe()?)
            .args(["--exact", "credential_child_readback", "--ignored"])
            .env("VOX_SYNTHETIC_CREDENTIAL_PROBE_ACCOUNT", &account)
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .spawn()?;
        let start = Instant::now();
        loop {
            match child.try_wait() {
                Ok(Some(status)) => return Ok(status.success()),
                Ok(None) => {}
                Err(error) => {
                    let _ = child.kill();
                    let _ = child.wait();
                    return Err(error);
                }
            }
            if start.elapsed() > Duration::from_secs(15) {
                let _ = child.kill();
                let _ = child.wait();
                return Ok(false);
            }
            std::thread::sleep(Duration::from_millis(50));
        }
    })();
    let cleaned = cleanup.clean();
    assert!(
        outcome.unwrap_or(false) && cleaned,
        "synthetic readback or cleanup failed"
    );
}
