import { z } from "zod";

export const auditEventSchema = z.object({
  id: z.string().min(1),
  action: z.string().min(1),
  actorId: z.string().nullable(),
  workspaceId: z.string().nullable(),
  targetId: z.string().nullable(),
  metadata: z.record(z.string(), z.unknown()),
  createdAt: z.string().min(1)
});

export const auditEventListSchema = z.array(auditEventSchema);

export type AuditEvent = z.infer<typeof auditEventSchema>;

export const modelPolicySchema = z.object({
  answerer: z.string().min(1),
  asrAdapter: z.string().min(1),
  answererOverride: z.string().nullable(),
  asrAdapterOverride: z.string().nullable(),
  availableAnswerers: z.array(z.string()),
  availableAsrAdapters: z.array(z.string()),
  llmConfigured: z.boolean(),
  llmModel: z.string().nullable()
});

export type ModelPolicy = z.infer<typeof modelPolicySchema>;
