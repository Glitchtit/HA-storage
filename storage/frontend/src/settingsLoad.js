// Pure settings loader — no React, no axios imports (see Settings.jsx).

export async function loadSettings(api) {
  const [healthRes, aiRes] = await Promise.all([api.getHealth(), api.getAiConfig()]);
  const d = aiRes.data ?? {};
  return {
    health: healthRes.data,
    ai: {
      provider: d.provider ?? 'gemini',
      model: d.model ?? '',
      ollamaUrl: d.ollama_url ?? '',
      ollamaModel: d.ollama_model ?? '',
      claudeModel: d.claude_model ?? '',
    },
  };
}