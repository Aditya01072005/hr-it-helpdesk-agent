const base = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");
const errors = {
  401: "Enter a valid API token to connect.",
  403: "Access denied. Check your account with the helpdesk.",
  404: "Ticket not found. Check the ID and try again.",
  422: "Check the field lengths and remove sensitive information or unsafe instructions.",
  429: "Too many requests. Please wait a moment.",
};

export async function request(token, path, body) {
  let response;
  try {
    response = await fetch(base + path, {
      method: body ? "POST" : "GET",
      headers: {
        Authorization: "Bearer " + token,
        ...(body && { "Content-Type": "application/json" }),
      },
      body: body ? JSON.stringify(body) : undefined,
      redirect: "error",
      cache: "no-store",
      signal: AbortSignal.timeout(path === "/api/chat" ? 180000 : 20000),
    });
  } catch (error) {
    throw new Error(
      error.name === "TimeoutError"
        ? "The request timed out. Check before resubmitting a ticket."
        : "Cannot reach NovaDesk. Check your connection and the local server.",
    );
  }
  if (!response.ok)
    throw Object.assign(
      new Error(
        errors[response.status] ||
          "Helpdesk service unavailable. Please try later.",
      ),
      { status: response.status },
    );
  try {
    return await response.json();
  } catch {
    throw new Error("Unexpected server response.");
  }
}
