//! Current-user DPAPI. No machine-wide scope, prompts, or fake fallback.
use super::{KeyError, KeyProvider, ProviderKind};
use sha2::{Digest, Sha256};
use zeroize::Zeroizing;

const MAGIC: &[u8] = b"vox-dpapi-key-v1\0";
const MAX_BLOB: usize = 65_536;
pub struct DpapiProvider;

fn envelope(context: &[u8], key: &[u8]) -> Result<Zeroizing<Vec<u8>>, KeyError> {
    if context.is_empty() || context.len() > 4096 || key.len() != 32 {
        return Err(KeyError::InvalidInput);
    }
    let mut value = Zeroizing::new(MAGIC.to_vec());
    value.extend_from_slice(&Sha256::digest(context));
    value.extend_from_slice(key);
    let digest = Sha256::digest(&*value);
    value.extend_from_slice(&digest);
    Ok(value)
}
fn decode(context: &[u8], value: &[u8]) -> Result<Zeroizing<Vec<u8>>, KeyError> {
    if value.len() != MAGIC.len() + 96 || !value.starts_with(MAGIC) {
        return Err(KeyError::Unrecoverable);
    }
    let hash_end = MAGIC.len() + 32;
    let key_end = hash_end + 32;
    if value[MAGIC.len()..hash_end] != Sha256::digest(context)[..]
        || value[key_end..] != Sha256::digest(&value[..key_end])[..]
    {
        return Err(KeyError::Unrecoverable);
    }
    Ok(Zeroizing::new(value[hash_end..key_end].to_vec()))
}
impl KeyProvider for DpapiProvider {
    fn kind(&self) -> ProviderKind {
        ProviderKind::DpapiUser
    }
    fn wrap(&self, context: &[u8], key: &[u8]) -> Result<Vec<u8>, KeyError> {
        let input = envelope(context, key)?;
        native(&input, context, true).map(|value| value.to_vec())
    }
    fn unwrap(&self, context: &[u8], wrapped: &[u8]) -> Result<Zeroizing<Vec<u8>>, KeyError> {
        if context.is_empty()
            || context.len() > 4096
            || wrapped.is_empty()
            || wrapped.len() > MAX_BLOB
        {
            return Err(KeyError::Unrecoverable);
        }
        decode(context, &native(wrapped, context, false)?)
    }
}
#[cfg(not(windows))]
fn native(_: &[u8], _: &[u8], _: bool) -> Result<Zeroizing<Vec<u8>>, KeyError> {
    Err(KeyError::Unavailable)
}
#[cfg(windows)]
fn native(input: &[u8], entropy: &[u8], protect: bool) -> Result<Zeroizing<Vec<u8>>, KeyError> {
    use std::ptr::{null, null_mut};
    use windows_sys::Win32::Foundation::{
        GetLastError, LocalFree, ERROR_INVALID_DATA, ERROR_INVALID_PARAMETER,
    };
    use windows_sys::Win32::Security::Cryptography::{
        CryptProtectData, CryptUnprotectData, CRYPTPROTECT_UI_FORBIDDEN, CRYPT_INTEGER_BLOB,
    };
    use zeroize::Zeroize;
    let data = CRYPT_INTEGER_BLOB {
        cbData: input.len() as u32,
        pbData: input.as_ptr().cast_mut(),
    };
    let entropy = CRYPT_INTEGER_BLOB {
        cbData: entropy.len() as u32,
        pbData: entropy.as_ptr().cast_mut(),
    };
    let mut output = CRYPT_INTEGER_BLOB {
        cbData: 0,
        pbData: null_mut(),
    };
    // Inputs outlive the synchronous call. OS output is separately allocated.
    let ok = unsafe {
        if protect {
            CryptProtectData(
                &data,
                null(),
                &entropy,
                null(),
                null(),
                CRYPTPROTECT_UI_FORBIDDEN,
                &mut output,
            )
        } else {
            CryptUnprotectData(
                &data,
                null_mut(),
                &entropy,
                null(),
                null(),
                CRYPTPROTECT_UI_FORBIDDEN,
                &mut output,
            )
        }
    };
    let error = if ok == 0 {
        Some(unsafe { GetLastError() })
    } else {
        None
    };
    let result = if let Some(code) = error {
        Err(
            if !protect && (code == ERROR_INVALID_DATA || code == ERROR_INVALID_PARAMETER) {
                KeyError::Unrecoverable
            } else {
                KeyError::Unavailable
            },
        )
    } else if output.pbData.is_null() || output.cbData == 0 || output.cbData as usize > MAX_BLOB {
        Err(KeyError::Unrecoverable)
    } else {
        Ok(Zeroizing::new(
            unsafe { std::slice::from_raw_parts(output.pbData, output.cbData as usize) }.to_vec(),
        ))
    };
    if !output.pbData.is_null() {
        // DPAPI owns this buffer; zero decrypted material before LocalFree.
        if !protect && output.cbData as usize <= MAX_BLOB {
            unsafe { std::slice::from_raw_parts_mut(output.pbData, output.cbData as usize) }
                .zeroize();
        }
        unsafe {
            LocalFree(output.pbData.cast());
        }
    }
    result
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn rejects_wrong_role_and_corrupt_even_if_os_reports_success() {
        let mut value = envelope(b"data", &[7; 32]).unwrap();
        assert_eq!(&*decode(b"data", &value).unwrap(), &[7; 32]);
        assert!(decode(b"metadata", &value).is_err());
        value[MAGIC.len() + 32] ^= 1;
        assert!(decode(b"data", &value).is_err());
        assert!(decode(b"data", &value[..20]).is_err());
        assert!(envelope(b"", &[7; 32]).is_err());
    }
    #[cfg(not(windows))]
    #[test]
    fn unsupported_host_never_uses_fake() {
        assert_eq!(
            DpapiProvider.wrap(b"data", &[7; 32]),
            Err(KeyError::Unavailable)
        );
    }
    #[cfg(windows)]
    #[test]
    fn real_dpapi_roundtrip_wrong_entropy_and_tamper() {
        let p = DpapiProvider;
        let mut wrapped = p.wrap(b"data", &[7; 32]).unwrap();
        assert_eq!(&*p.unwrap(b"data", &wrapped).unwrap(), &[7; 32]);
        assert!(p.unwrap(b"metadata", &wrapped).is_err());
        wrapped[20] ^= 1;
        assert!(p.unwrap(b"data", &wrapped).is_err());
    }
}
