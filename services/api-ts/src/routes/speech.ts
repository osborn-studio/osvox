import type { FastifyInstance, FastifyReply, FastifyRequest } from "fastify";
import {
  cancelSpeechStreamRequestSchema,
  completeSpeechStreamRequestSchema,
  createSpeechStreamRequestSchema,
  speechEventSchema,
  speechReplaySchema,
  speechStreamCreatedSchema,
  speechTranscriptRequestSchema
} from "@voxlog/contracts";
import type { z } from "zod";

import { pythonBackendClient, type BackendClient } from "../lib/backend-client.js";

function streamAuth(request: FastifyRequest): RequestInit {
  const value = request.headers["x-voxagent-stream-token"];
  const token = Array.isArray(value) ? value[0] : value;
  return { headers: { "X-VoxAgent-Stream-Token": token || "" } };
}

function parseBody<Schema extends z.ZodTypeAny>(
  schema: Schema,
  body: unknown,
  reply: FastifyReply
): z.output<Schema> | undefined {
  const parsed = schema.safeParse(body);
  if (!parsed.success) {
    reply.code(400).send({
      error: "invalid_speech_stream_request",
      details: parsed.error.flatten()
    });
    return undefined;
  }
  return parsed.data as z.output<Schema>;
}

export async function registerSpeechRoutes(
  app: FastifyInstance,
  client: BackendClient = pythonBackendClient
) {
  app.post("/v1/speech/streams", async (request, reply) => {
    const body = parseBody(createSpeechStreamRequestSchema, request.body, reply);
    if (!body) return reply;
    const json = await client.postJsonToPython("/v1/speech/streams", body);
    return reply.code(201).send(speechStreamCreatedSchema.parse(json));
  });

  app.get("/v1/speech/streams/:id/events", async (request, reply) => {
    const { id } = request.params as { id: string };
    const query = request.query as Record<string, string | undefined>;
    const afterSequence = query.afterSequence || "0";
    if (!/^\d+$/.test(afterSequence)) {
      return reply.code(400).send({ error: "afterSequence must be a non-negative integer" });
    }
    const json = await client.getJsonFromPython(
      `/v1/speech/streams/${encodeURIComponent(id)}/events?afterSequence=${encodeURIComponent(afterSequence)}`,
      streamAuth(request)
    );
    return speechReplaySchema.parse(json);
  });

  for (const [suffix, schema] of [
    ["partial", speechTranscriptRequestSchema],
    ["final", speechTranscriptRequestSchema],
    ["cancel", cancelSpeechStreamRequestSchema],
    ["complete", completeSpeechStreamRequestSchema]
  ] as const) {
    app.post(`/v1/speech/streams/:id/${suffix}`, async (request, reply) => {
      const { id } = request.params as { id: string };
      const body = parseBody(schema, request.body, reply);
      if (!body) return reply;
      const json = await client.postJsonToPython(
        `/v1/speech/streams/${encodeURIComponent(id)}/${suffix}`,
        body,
        streamAuth(request)
      );
      return speechEventSchema.parse(json);
    });
  }
}
