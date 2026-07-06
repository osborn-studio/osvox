import { defineConfig } from "vitest/config";

// Pure-logic unit tests only (the API client). React Native / expo-audio
// screen code is verified by `tsc --noEmit`, not run here.
export default defineConfig({
  test: {
    environment: "node",
    include: ["src/**/*.test.ts"]
  }
});
