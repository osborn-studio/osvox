// Audio capture via cpal — adapted from OpenTypeless (MIT)
// Records from default input device, downsamples to 16kHz mono i16 PCM.

use anyhow::Result;
use cpal::traits::{DeviceTrait, HostTrait, StreamTrait};
use std::sync::{Arc, Mutex};

/// Max buffer: ~24 MB of i16 samples = ~12.5 min at 16kHz mono
const MAX_BUFFER_SAMPLES: usize = 12 * 1024 * 1024;

#[derive(Debug, Clone)]
pub struct AudioConfig {
    pub sample_rate: u32,
    pub channels: u16,
}

impl Default for AudioConfig {
    fn default() -> Self {
        Self {
            sample_rate: 16000,
            channels: 1,
        }
    }
}

/// Handle to control audio capture on a dedicated OS thread.
pub struct AudioCaptureHandle {
    stop_tx: Option<std::sync::mpsc::Sender<()>>,
    pcm_buffer: Arc<Mutex<Vec<i16>>>,
    volume: Arc<Mutex<f32>>,
}

impl AudioCaptureHandle {
    /// Start audio capture. Returns handle that accumulates PCM in memory.
    pub fn start(config: AudioConfig) -> Result<Self> {
        let (stop_tx, stop_rx) = std::sync::mpsc::channel::<()>();
        let pcm_buffer: Arc<Mutex<Vec<i16>>> = Arc::new(Mutex::new(Vec::with_capacity(16000 * 60))); // ~1 min initial
        let volume = Arc::new(Mutex::new(0.0f32));

        let buf_clone = pcm_buffer.clone();
        let vol_clone = volume.clone();

        // cpal::Stream is !Send, must run on dedicated OS thread
        std::thread::spawn(move || {
            if let Err(e) = run_capture(config, buf_clone, stop_rx, vol_clone) {
                log::error!("Audio capture error: {}", e);
            }
        });

        Ok(Self {
            stop_tx: Some(stop_tx),
            pcm_buffer,
            volume,
        })
    }

    /// Stop capture and return accumulated PCM as i16 samples.
    pub fn stop_and_take(&mut self) -> Vec<i16> {
        // Drop sender to signal capture thread to stop
        self.stop_tx = None;
        // Small wait for thread to finish writing
        std::thread::sleep(std::time::Duration::from_millis(100));

        let mut buf = self.pcm_buffer.lock().unwrap_or_else(|e| e.into_inner());
        std::mem::take(&mut *buf)
    }

    pub fn get_volume(&self) -> f32 {
        *self.volume.lock().unwrap_or_else(|e| e.into_inner())
    }
}

fn downsample(samples: &[f32], from_rate: u32, to_rate: u32) -> Vec<f32> {
    if from_rate == to_rate {
        return samples.to_vec();
    }
    let ratio = from_rate as f64 / to_rate as f64;
    let out_len = (samples.len() as f64 / ratio) as usize;
    let mut out = Vec::with_capacity(out_len);
    for i in 0..out_len {
        let src_idx = i as f64 * ratio;
        let idx = src_idx as usize;
        let frac = src_idx - idx as f64;
        let s = if idx + 1 < samples.len() {
            samples[idx] as f64 * (1.0 - frac) + samples[idx + 1] as f64 * frac
        } else {
            samples[idx.min(samples.len() - 1)] as f64
        };
        out.push(s as f32);
    }
    out
}

fn to_mono(samples: &[f32], channels: u16) -> Vec<f32> {
    if channels <= 1 {
        return samples.to_vec();
    }
    let ch = channels as usize;
    samples
        .chunks(ch)
        .map(|frame| frame.iter().sum::<f32>() / ch as f32)
        .collect()
}

fn run_capture(
    config: AudioConfig,
    pcm_buffer: Arc<Mutex<Vec<i16>>>,
    stop_rx: std::sync::mpsc::Receiver<()>,
    volume: Arc<Mutex<f32>>,
) -> Result<()> {
    let host = cpal::default_host();
    let device = host
        .default_input_device()
        .ok_or_else(|| anyhow::anyhow!("No input device available"))?;

    log::info!("Using input device: {:?}", device.name());

    let default_config = device.default_input_config()?;
    let device_sample_rate = default_config.sample_rate().0;
    let device_channels = default_config.channels();

    log::info!(
        "Device: {}Hz {}ch, target: {}Hz {}ch",
        device_sample_rate, device_channels,
        config.sample_rate, config.channels
    );

    let stream_config = cpal::StreamConfig {
        channels: device_channels,
        sample_rate: cpal::SampleRate(device_sample_rate),
        buffer_size: cpal::BufferSize::Default,
    };

    let target_rate = config.sample_rate;
    let target_channels = config.channels;

    let stream = device.build_input_stream(
        &stream_config,
        move |data: &[f32], _: &cpal::InputCallbackInfo| {
            // RMS volume
            let rms = (data.iter().map(|s| s * s).sum::<f32>() / data.len() as f32).sqrt();
            if let Ok(mut v) = volume.lock() {
                *v = rms.min(1.0);
            }

            // Mono mix + downsample
            let mono = if device_channels > target_channels {
                to_mono(data, device_channels)
            } else {
                data.to_vec()
            };
            let resampled = if device_sample_rate != target_rate {
                downsample(&mono, device_sample_rate, target_rate)
            } else {
                mono
            };

            // Auto-gain: boost quiet mic input so ASR can recognize speech.
            // Target peak ~0.3; if input is very quiet, amplify up to 30x.
            let peak = resampled.iter().map(|s| s.abs()).fold(0.0f32, f32::max);
            let gain = if peak > 0.001 && peak < 0.3 {
                (0.3 / peak).min(30.0)
            } else {
                1.0
            };

            // Convert f32 -> i16 and accumulate
            let mut buf = pcm_buffer.lock().unwrap_or_else(|e| e.into_inner());
            for &sample in &resampled {
                if buf.len() >= MAX_BUFFER_SAMPLES {
                    break;
                }
                let s = (sample * gain * 32767.0).clamp(-32768.0, 32767.0) as i16;
                buf.push(s);
            }
        },
        |err| {
            log::error!("Audio capture error: {}", err);
        },
        None,
    )?;

    stream.play()?;
    log::info!("Audio capture started");

    // Block until stop signal (sender dropped)
    let _ = stop_rx.recv();

    drop(stream);
    log::info!("Audio capture stopped");
    Ok(())
}
