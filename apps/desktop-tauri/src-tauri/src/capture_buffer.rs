//! Fixed upper bound for raw microphone samples, independent of device format.

pub const MAX_CAPTURE_BYTES: usize = 64 * 1024 * 1024;
const MAX_CAPTURE_SECONDS: usize = 60 * 60;

pub fn sample_limit(sample_rate: u32, channels: u16) -> Result<usize, &'static str> {
    if sample_rate == 0 || channels == 0 {
        return Err("microphone reported an invalid audio format");
    }
    let duration_samples = (sample_rate as usize)
        .checked_mul(channels as usize)
        .and_then(|value| value.checked_mul(MAX_CAPTURE_SECONDS))
        .ok_or("microphone format exceeds capture budget")?;
    Ok(duration_samples.min(MAX_CAPTURE_BYTES / std::mem::size_of::<f32>()))
}

/// Preserve the bounded prefix, but return an error if any samples were lost.
/// Exact reservation avoids Vec's geometric growth beyond the configured cap.
pub fn append_bounded<T>(
    output: &mut Vec<f32>,
    data: &[T],
    limit: usize,
    convert: impl Fn(&T) -> f32,
) -> Result<(), ()> {
    let remaining = limit.saturating_sub(output.len());
    let count = remaining.min(data.len());
    if output.capacity() < output.len() + count {
        // Grow in chunks, rather than reallocating on every device callback.
        let desired = (output.len() + count)
            .max(output.capacity().saturating_mul(2).max(16_384))
            .min(limit);
        output
            .try_reserve_exact(desired - output.len())
            .map_err(|_| ())?;
    }
    output.extend(data.iter().take(count).map(convert));
    if data.len() > remaining {
        Err(())
    } else {
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn high_rate_capture_is_bounded_in_bytes() {
        assert!(
            sample_limit(192_000, 8).unwrap() * std::mem::size_of::<f32>() <= MAX_CAPTURE_BYTES
        );
        assert!(sample_limit(0, 2).is_err());
        assert!(sample_limit(48_000, 0).is_err());
    }
    #[test]
    fn long_callbacks_never_allocate_or_append_past_limit() {
        let mut output = Vec::new();
        assert!(append_bounded(&mut output, &[1.0; 8], 10, |x| *x).is_ok());
        assert!(append_bounded(&mut output, &[2.0; 8], 10, |x| *x).is_err());
        assert_eq!(output.len(), 10);
        assert!(output.capacity() <= 10);
        assert_eq!(&output[8..], &[2.0, 2.0]);
        assert!(append_bounded(&mut output, &[3.0], 10, |x| *x).is_err());
        assert_eq!(output.len(), 10);
    }
    #[test]
    fn exact_limit_preserves_short_capture_and_reports_next_callback() {
        let mut output = Vec::new();
        assert!(append_bounded(&mut output, &[0.25, -0.5], 2, |x| *x).is_ok());
        assert_eq!(output, [0.25, -0.5]);
        assert!(append_bounded(&mut output, &[0.0], 2, |x| *x).is_err());
    }
}
