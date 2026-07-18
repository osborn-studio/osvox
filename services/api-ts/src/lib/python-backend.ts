export async function fetchFromPython(path: string, init?: RequestInit): Promise<Response> {
  const baseUrl = process.env.VOXLOG_PY_BACKEND_URL || "http://127.0.0.1:7890";
  const token = process.env.VOXLOG_PY_BACKEND_API_TOKEN || "";
  const headers = new Headers(init?.headers || {});
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  return fetch(`${baseUrl}${path}`, {
    ...init,
    headers
  });
}

export async function parsePythonJson<T = unknown>(response: Response): Promise<T> {
  if (!response.ok) {
    const text = await response.text();
    const error = new Error(`python backend ${response.status}: ${text || response.statusText}`) as Error & {
      statusCode: number;
    };
    error.statusCode = response.status;
    throw error;
  }
  return (await response.json()) as T;
}

export async function getJsonFromPython<T = unknown>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetchFromPython(path, init);
  return parsePythonJson<T>(response);
}

export async function postFormToPython<T = unknown>(
  path: string,
  form: Record<string, string>
): Promise<T> {
  const response = await fetchFromPython(path, {
    method: "POST",
    headers: { "content-type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams(form).toString()
  });
  return parsePythonJson<T>(response);
}

export async function postJsonToPython<T = unknown>(
  path: string,
  body: unknown,
  init?: RequestInit
): Promise<T> {
  const headers = new Headers(init?.headers);
  headers.set("content-type", "application/json");
  const response = await fetchFromPython(path, {
    ...init,
    method: "POST",
    headers,
    body: JSON.stringify(body)
  });
  return parsePythonJson<T>(response);
}

export async function patchJsonToPython<T = unknown>(
  path: string,
  body: unknown,
  init?: RequestInit
): Promise<T> {
  const headers = new Headers(init?.headers);
  headers.set("content-type", "application/json");
  const response = await fetchFromPython(path, {
    ...init,
    method: "PATCH",
    headers,
    body: JSON.stringify(body)
  });
  return parsePythonJson<T>(response);
}
