// Generic Whisper-compatible STT provider (OpenAI / Groq / SiliconFlow)
// Adapted from OpenTypeless (MIT)

use anyhow::Result;

/// Send WAV audio to any Whisper-compatible transcription API.
pub async fn transcribe_whisper(
    wav_data: &[u8],
    api_key: &str,
    endpoint: &str,
    model: &str,
) -> Result<String> {
    let client = reqwest::Client::new();

    let file_part = reqwest::multipart::Part::bytes(wav_data.to_vec())
        .file_name("audio.wav")
        .mime_str("audio/wav")?;

    let form = reqwest::multipart::Form::new()
        .text("model", model.to_string())
        .part("file", file_part);

    let resp = client
        .post(endpoint)
        .header("Authorization", format!("Bearer {}", api_key))
        .multipart(form)
        .timeout(std::time::Duration::from_secs(30))
        .send()
        .await?;

    let status = resp.status();
    let body = resp.text().await?;

    if !status.is_success() {
        let truncated: String = body.chars().take(200).collect();
        anyhow::bail!("STT error ({}): {}", status, truncated);
    }

    let v: serde_json::Value = serde_json::from_str(&body)?;
    let text = v["text"].as_str().unwrap_or("").trim().to_string();

    if text.is_empty() {
        anyhow::bail!("No speech detected");
    }

    Ok(text)
}
