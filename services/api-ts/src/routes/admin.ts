import type { FastifyInstance } from "fastify";
import { auditEventListSchema, modelPolicySchema, retentionPolicySchema } from "@voxlog/contracts";

import { pythonBackendClient, type BackendClient } from "../lib/backend-client.js";

export async function registerAdminRoutes(
  app: FastifyInstance,
  client: BackendClient = pythonBackendClient
) {
  app.get("/v1/admin/audit-events", async (request) => {
    const query = request.query as Record<string, string | undefined>;
    const limit = query.limit || "50";
    const json = await client.getJsonFromPython(
      `/v1/admin/audit-events?limit=${encodeURIComponent(limit)}`
    );
    return auditEventListSchema.parse(json);
  });

  app.get("/v1/admin/model-policy", async () => {
    const json = await client.getJsonFromPython("/v1/admin/model-policy");
    return modelPolicySchema.parse(json);
  });

  app.patch("/v1/admin/model-policy", async (request) => {
    const json = await client.patchJsonToPython("/v1/admin/model-policy", request.body);
    return modelPolicySchema.parse(json);
  });

  app.get("/v1/admin/retention-policy", async () => {
    const json = await client.getJsonFromPython("/v1/admin/retention-policy");
    return retentionPolicySchema.parse(json);
  });

  app.patch("/v1/admin/retention-policy", async (request) => {
    const json = await client.patchJsonToPython("/v1/admin/retention-policy", request.body);
    return retentionPolicySchema.parse(json);
  });
}
