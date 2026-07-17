import formbody from "@fastify/formbody";
import multipart from "@fastify/multipart";
import Fastify, { type FastifyInstance } from "fastify";
import { healthResponseSchema } from "@voxlog/contracts";

import { config } from "./config.js";
import { pythonBackendClient, type BackendClient } from "./lib/backend-client.js";
import { registerAdminRoutes } from "./routes/admin.js";
import { registerAgentQueryRoutes } from "./routes/agents-query.js";
import { registerCaptureRoutes } from "./routes/capture.js";
import { registerDeviceRoutes } from "./routes/devices.js";
import { registerDictionaryRoutes } from "./routes/dictionary.js";
import { registerDigestRoutes } from "./routes/digest.js";
import { registerHistoryRoutes } from "./routes/history.js";
import { registerMemoryRoutes } from "./routes/memory.js";
import { registerRecentRoutes } from "./routes/recent.js";
import { registerSettingsRoutes } from "./routes/settings.js";
import { registerTokenRoutes } from "./routes/tokens.js";
import { registerVoiceRoutes } from "./routes/voice.js";

export async function createApp(client: BackendClient = pythonBackendClient): Promise<FastifyInstance> {
  const app = Fastify({
    logger: true
  });

  await app.register(multipart);
  await app.register(formbody);

  app.get("/health", async () => {
    return healthResponseSchema.parse({
      status: "ok",
      service: "api-ts",
      python_backend_base_url: config.pythonBackendBaseUrl
    });
  });

  await registerRecentRoutes(app, client);
  await registerSettingsRoutes(app, client);
  await registerDictionaryRoutes(app, client);
  await registerDigestRoutes(app, client);
  await registerHistoryRoutes(app, client);
  await registerVoiceRoutes(app, client);
  await registerCaptureRoutes(app, client);
  await registerMemoryRoutes(app, client);
  await registerDeviceRoutes(app, client);
  await registerTokenRoutes(app, client);
  await registerAgentQueryRoutes(app, client);
  await registerAdminRoutes(app, client);

  return app;
}
