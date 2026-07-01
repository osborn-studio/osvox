export type VoxEnvironment = 'home' | 'office' | 'auto'

export type DesktopPlatform = 'macos' | 'windows' | 'linux'

export type ASRProviderId =
  | 'auto'
  | 'qwen'
  | 'qwen-cn'
  | 'qwen-us'
  | 'local-qwen'
  | 'openai'
  | 'openai_whisper'
  | 'local_whisper'
  | 'siliconflow'
  | 'deepgram'
  | 'soniox'
  | 'assemblyai'
  | 'baidu'
  | 'volcano'
  | 'custom'

export type LLMProviderId =
  | 'openai'
  | 'openai_gpt'
  | 'openai-compatible'
  | 'doubao'
  | 'claude'
  | 'qwen_turbo'
  | 'bailian'
  | 'ollama'
  | 'custom'

export interface HealthResponse {
  status: string
  version: string
}

export interface VoiceMessage {
  id: string
  created_at: string
  raw_text: string
  display_text: string
  polished_text: string
  stt_provider: string
  asr_provider?: string
  llm_provider?: string | null
  latency_ms: number
  duration_seconds?: number
  target_app: string
  role: 'me' | 'other'
  agent: string
  polished?: boolean
  recording_mode?: string
  env?: VoxEnvironment
}

export interface AgentInfo {
  agent: string
  count: number
  last_active: string
}

export interface AgentFull {
  id: string
  name: string
  emoji: string
  agent_type: string
  parent_id: string
  external_system?: string
  external_agent_ref?: string
  binding_status?: string
  can_accept_tasks?: boolean
  is_archived?: boolean
}

export interface GroupInfo {
  id: string
  title: string
  emoji: string
  member_agent_ids: string[]
}

export interface TaskInfo {
  id: string
  title: string
  description: string
  assigned_context_id: string
  status: string
  priority: string
  source_message_id: string
  created_at: string
}

export interface ModelStatus {
  status: 'not_installed' | 'downloading' | 'loading' | 'ready' | 'error'
  detail: string
  model: string
  downloaded: boolean
}

export interface IdentityResponse {
  self_id: string
  display_name: string
  role: string
}

export interface ProviderCredentialField {
  key: string
  label: string
  secret: boolean
  required: boolean
  placeholder?: string
}

export interface ProviderSettings {
  id: ASRProviderId | LLMProviderId
  kind: 'asr' | 'llm'
  display_name: string
  enabled: boolean
  model?: string
  base_url?: string
  fields?: ProviderCredentialField[]
}

export interface DesktopPermissionState {
  microphone: 'granted' | 'denied' | 'prompt' | 'unknown'
  accessibility: 'granted' | 'denied' | 'not_applicable' | 'unknown'
  notifications: 'granted' | 'denied' | 'prompt' | 'unknown'
  startup: 'enabled' | 'disabled' | 'unknown'
}

export interface DesktopCapabilityStatus {
  platform: DesktopPlatform
  app_version: string
  engine_reachable: boolean
  engine_url: string
  permissions: DesktopPermissionState
  audio_devices: AudioDeviceInfo[]
}

export interface AudioDeviceInfo {
  id: string
  name: string
  is_default: boolean
  input_channels: number
}
