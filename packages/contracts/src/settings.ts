import { z } from "zod";

export const providerStatusSchema = z.object({
  configured: z.boolean()
});

export const profileSummarySchema = z.object({
  name: z.string(),
  stt_main: z.string(),
  stt_fallback: z.string(),
  llm_main: z.string(),
  llm_fallback: z.string()
});

export const providerSettingsSchema = z.object({
  providers: z.object({
    dashscope_us: providerStatusSchema,
    dashscope_cn: providerStatusSchema,
    openai: providerStatusSchema,
    siliconflow: providerStatusSchema
  }),
  active_profile: z.string(),
  digest_enhancement_enabled: z.boolean(),
  digest_enhancement_provider: z.string(),
  profiles: z.array(profileSummarySchema),
  backend_auth_required: z.boolean()
});

export const providerConnectivityCheckSchema = z.object({
  key: z.string(),
  label: z.string(),
  status: z.enum(["ok", "warn", "fail"]),
  message: z.string()
});

export const providerConnectivitySchema = z.object({
  ready: z.boolean(),
  active_profile: z.string(),
  recommended_stt_provider: z.string(),
  backend_url_reachable: z.boolean(),
  configured_provider_count: z.number().int().nonnegative(),
  checks: z.array(providerConnectivityCheckSchema)
});

export const providerQualificationEntrySchema = z.object({
  id: z.string().min(1).max(120),
  label: z.string().min(1).max(160),
  kind: z.enum(["stt", "llm"]),
  transport: z.enum(["cloud", "local"]),
  capabilities: z.array(z.string().min(1).max(80)).max(20),
  support: z.enum(["supported", "install_required", "deferred", "platform_unavailable"]),
  readiness: z.enum([
    "ready",
    "configured_unverified",
    "missing_credential",
    "missing_runtime",
    "not_implemented",
    "platform_unavailable"
  ]),
  configured: z.boolean(),
  runtime_available: z.boolean().nullable(),
  probe_status: z.enum(["not_run", "passed", "failed", "not_applicable"]),
  active_roles: z
    .array(z.enum(["stt_main", "stt_fallback", "llm_main", "llm_fallback"]))
    .max(4),
  action: z.string().min(1).max(500)
});

export const providerQualificationSchema = z.object({
  contract_version: z.literal("2026-07-19.1"),
  platform: z.enum(["windows", "macos", "linux", "unknown"]),
  active_profile: z.string().min(1).max(120),
  summary: z.object({
    qualified_count: z.number().int().nonnegative(),
    configured_count: z.number().int().nonnegative(),
    action_required_count: z.number().int().nonnegative(),
    active_routes_configured: z.boolean()
  }),
  providers: z.array(providerQualificationEntrySchema).max(100)
});

export const providerSettingsUpdateSchema = z.object({
  dashscope_key_us: z.string().optional(),
  dashscope_key_cn: z.string().optional(),
  openai_key: z.string().optional(),
  siliconflow_key: z.string().optional(),
  active_profile: z.string().optional(),
  digest_enhancement_enabled: z.boolean().optional(),
  digest_enhancement_provider: z.string().optional()
});

export type ProviderSettings = z.infer<typeof providerSettingsSchema>;
export type ProviderConnectivity = z.infer<typeof providerConnectivitySchema>;
export type ProviderQualification = z.infer<typeof providerQualificationSchema>;
export type ProviderSettingsUpdate = z.infer<typeof providerSettingsUpdateSchema>;
