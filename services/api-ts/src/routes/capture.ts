import type { FastifyInstance } from "fastify";
import {
  captureSessionSchema,
  captureSummarySchema,
  transcriptSegmentSchema,
  transcriptSegmentListSchema
} from "@voxlog/contracts";

import { pythonBackendClient, type BackendClient } from "../lib/backend-client.js";

export async function registerCaptureRoutes(
  app: FastifyInstance,
  client: BackendClient = pythonBackendClient
) {
  app.post("/v1/capture/sessions", async (request) => {
    const json = await client.postJsonToPython("/v1/capture/sessions", request.body);
    return captureSessionSchema.parse(json);
  });

  app.get("/v1/capture/sessions/:id", async (request) => {
    const { id } = request.params as { id: string };
    const json = await client.getJsonFromPython(
      `/v1/capture/sessions/${encodeURIComponent(id)}`
    );
    return captureSessionSchema.parse(json);
  });

  app.patch("/v1/capture/sessions/:id", async (request) => {
    const { id } = request.params as { id: string };
    const json = await client.patchJsonToPython(
      `/v1/capture/sessions/${encodeURIComponent(id)}`,
      request.body
    );
    return captureSessionSchema.parse(json);
  });

  app.post("/v1/capture/sessions/:id/transcript-segments", async (request) => {
    const { id } = request.params as { id: string };
    const json = await client.postJsonToPython(
      `/v1/capture/sessions/${encodeURIComponent(id)}/transcript-segments`,
      request.body
    );
    return transcriptSegmentSchema.parse(json);
  });

  app.get("/v1/capture/sessions/:id/transcript-segments", async (request) => {
    const { id } = request.params as { id: string };
    const json = await client.getJsonFromPython(
      `/v1/capture/sessions/${encodeURIComponent(id)}/transcript-segments`
    );
    return transcriptSegmentListSchema.parse(json);
  });

  app.post("/v1/capture/sessions/:id/process", async (request) => {
    const { id } = request.params as { id: string };
    const json = await client.postJsonToPython(
      `/v1/capture/sessions/${encodeURIComponent(id)}/process`,
      request.body ?? {}
    );
    return captureSessionSchema.parse(json);
  });

  app.get("/v1/capture/sessions/:id/summary", async (request) => {
    const { id } = request.params as { id: string };
    const json = await client.getJsonFromPython(
      `/v1/capture/sessions/${encodeURIComponent(id)}/summary`
    );
    return captureSummarySchema.parse(json);
  });
}
