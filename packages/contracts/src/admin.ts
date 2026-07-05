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
