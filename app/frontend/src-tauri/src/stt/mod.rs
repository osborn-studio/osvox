pub mod whisper_compat;
pub mod qwen;

/// Build a WAV file from raw PCM 16-bit mono audio.
pub fn build_wav(pcm_i16: &[i16], sample_rate: u32) -> Vec<u8> {
    let pcm_bytes: Vec<u8> = pcm_i16.iter().flat_map(|s| s.to_le_bytes()).collect();
    let data_len = pcm_bytes.len() as u32;
    let channels: u16 = 1;
    let bits_per_sample: u16 = 16;
    let byte_rate = sample_rate * (channels as u32) * (bits_per_sample as u32) / 8;
    let block_align = channels * bits_per_sample / 8;
    let file_size = 36 + data_len;

    let mut wav = Vec::with_capacity(44 + pcm_bytes.len());
    wav.extend_from_slice(b"RIFF");
    wav.extend_from_slice(&file_size.to_le_bytes());
    wav.extend_from_slice(b"WAVE");
    wav.extend_from_slice(b"fmt ");
    wav.extend_from_slice(&16u32.to_le_bytes());
    wav.extend_from_slice(&1u16.to_le_bytes()); // PCM
    wav.extend_from_slice(&channels.to_le_bytes());
    wav.extend_from_slice(&sample_rate.to_le_bytes());
    wav.extend_from_slice(&byte_rate.to_le_bytes());
    wav.extend_from_slice(&block_align.to_le_bytes());
    wav.extend_from_slice(&bits_per_sample.to_le_bytes());
    wav.extend_from_slice(b"data");
    wav.extend_from_slice(&data_len.to_le_bytes());
    wav.extend_from_slice(&pcm_bytes);
    wav
}

/// Transcribe PCM audio using the specified provider.
/// Returns the transcript text.
pub async fn transcribe(
    pcm: &[i16],
    sample_rate: u32,
    provider: &str,
    api_key: &str,
) -> anyhow::Result<String> {
    let wav = build_wav(pcm, sample_rate);

    match provider {
        "qwen-us" => qwen::transcribe_qwen(&wav, api_key, "us").await,
        "qwen-cn" => qwen::transcribe_qwen(&wav, api_key, "cn").await,
        "openai" => whisper_compat::transcribe_whisper(
            &wav,
            api_key,
            "https://api.openai.com/v1/audio/transcriptions",
            "whisper-1",
        ).await,
        "siliconflow" => whisper_compat::transcribe_whisper(
            &wav,
            api_key,
            "https://api.siliconflow.cn/v1/audio/transcriptions",
            "FunAudioLLM/SenseVoiceSmall",
        ).await,
        "groq" => whisper_compat::transcribe_whisper(
            &wav,
            api_key,
            "https://api.groq.com/openai/v1/audio/transcriptions",
            "whisper-large-v3-turbo",
        ).await,
        // Default: try qwen-us
        _ => qwen::transcribe_qwen(&wav, api_key, "us").await,
    }
}
