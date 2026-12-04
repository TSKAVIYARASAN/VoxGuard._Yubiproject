export async function request(path, options) {
  const response = await fetch(path, options);
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    const details = (body.details || []).map((d) => `${d.field}: ${d.message}`).join("; ");
    throw new Error([body.error || `Request failed (${response.status})`, details].filter(Boolean).join(". "));
  }
  return body;
}
