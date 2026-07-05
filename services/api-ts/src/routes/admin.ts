import type { FastifyInstance } from "fastify";
import { auditEventListSchema } from "@voxlog/contracts";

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
}
