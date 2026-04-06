// Qwen ASR via DashScope multimodal-generation API.
// Three regions: US, CN, Intl — each with its own endpoint + model.

use anyhow::Result;
use base64::Engine;

struct RegionConfig {
    base_url: &'static str,
    model: &'static str,
}

fn region_config(region: &str) -> RegionConfig {
    match region {
        "cn" => RegionConfig {
            base_url: "https://dashscope.aliyuncs.com/api/v1",
            model: "qwen3-asr-flash",
        },
        "intl" => RegionConfig {
            base_url: "https://dashscope-intl.aliyuncs.com/api/v1",
            model: "qwen3-asr-flash",
        },
        _ => RegionConfig {
            base_url: "https://dashscope-us.aliyuncs.com/api/v1",
            model: "qwen3-asr-flash-us",
        },
    }
}

/// Transcribe WAV audio via Qwen ASR (DashScope).
pub async fn transcribe_qwen(
    wav_data: &[u8],
    api_key: &str,
    region: &str,
) -> Result<String> {
    let cfg = region_config(region);
    let client = reqwest::Client::new();

    let audio_b64 = base64::engine::general_purpose::STANDARD.encode(wav_data);
    let data_uri = format!("data:audio/wav;base64,{}", audio_b64);

    let body = serde_json::json!({
        "model": cfg.model,
        "input": {
            "messages": [
                {
                    "content": [{"audio": data_uri}],
                    "role": "user"
                }
            ]
        },
        "parameters": {
            "asr_options": {"enable_itn": true}
        }
    });

    let resp = client
        .post(format!("{}/services/aigc/multimodal-generation/generation", cfg.base_url))
        .header("Authorization", format!("Bearer {}", api_key))
        .header("Content-Type", "application/json")
        .json(&body)
        .timeout(std::time::Duration::from_secs(30))
        .send()
        .await?;

    let status = resp.status();
    let resp_body = resp.text().await?;

    if !status.is_success() {
        let truncated: String = resp_body.chars().take(200).collect();
        anyhow::bail!("Qwen ASR error ({}): {}", status, truncated);
    }

    let v: serde_json::Value = serde_json::from_str(&resp_body)?;

    // Extract text from multimodal response:
    // output.choices[0].message.content[].text
    let content = &v["output"]["choices"][0]["message"]["content"];
    let text = if let Some(arr) = content.as_array() {
        arr.iter()
            .filter_map(|c| c["text"].as_str())
            .collect::<Vec<_>>()
            .join("")
            .trim()
            .to_string()
    } else if let Some(s) = content.as_str() {
        s.trim().to_string()
    } else {
        anyhow::bail!("Unexpected Qwen ASR response: {}", resp_body.chars().take(300).collect::<String>());
    };

    if text.is_empty() {
        anyhow::bail!("No speech detected");
    }

    Ok(text)
}
