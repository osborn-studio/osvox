import type { FastifyInstance } from "fastify";
import { agentAnswerSchema, agentRecentContextSchema } from "@voxlog/contracts";

import { pythonBackendClient, type BackendClient } from "../lib/backend-client.js";

export async function registerAgentQueryRoutes(
  app: FastifyInstance,
  client: BackendClient = pythonBackendClient
) {
  app.post("/v1/agents/query", async (request) => {
    const json = await client.postJsonToPython("/v1/agents/query", request.body);
    return agentAnswerSchema.parse(json);
  });

  app.get("/v1/agents/context/recent", async (request) => {
    const query = request.query as Record<string, string | undefined>;
    const days = query.days || "7";
    const limit = query.limit || "20";
    const json = await client.getJsonFromPython(
      `/v1/agents/context/recent?days=${encodeURIComponent(days)}&limit=${encodeURIComponent(limit)}`
    );
    return agentRecentContextSchema.parse(json);
  });
}
