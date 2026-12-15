import type { ApiError } from './http'

export interface ChatMessageInput {
  role: 'user' | 'assistant'
  content: string
}

const baseURL = import.meta.env.VITE_API_BASE_URL || '/api'

/** Extrait { event, data } d'un bloc SSE ("event: x\ndata: {...}"). */
function parseBlock(block: string): { event: string; data: Record<string, unknown> } | null {
  let event = 'message'
  const dataLines: string[] = []
  for (const line of block.split('\n')) {
    if (line.startsWith('event:')) event = line.slice(6).trim()
    else if (line.startsWith('data:')) dataLines.push(line.slice(5).trimStart())
  }
  if (dataLines.length === 0) return null
  try {
    return { event, data: JSON.parse(dataLines.join('\n')) as Record<string, unknown> }
  } catch {
    return null
  }
}

/**
 * POST /chat et lit le flux SSE (fetch + ReadableStream : axios ne streame pas).
 * Appelle onDelta pour chaque morceau de texte ; rejette avec un ApiError en cas d'erreur.
 */
export async function streamChat(
  messages: ChatMessageInput[],
  onDelta: (text: string) => void,
  signal?: AbortSignal,
): Promise<void> {
  let response: Response
  try {
    response = await fetch(`${baseURL}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
      body: JSON.stringify({ messages }),
      signal,
    })
  } catch {
    throw { code: 'network_error', message: 'Serveur injoignable' } satisfies ApiError
  }

  if (!response.ok) {
    const payload = (await response.json().catch(() => null)) as {
      error?: { code?: string; message?: string }
    } | null
    throw {
      code: payload?.error?.code ?? 'http_error',
      message: payload?.error?.message ?? `Erreur HTTP ${response.status}`,
      status: response.status,
    } satisfies ApiError
  }
  if (!response.body) {
    throw { code: 'http_error', message: 'Réponse vide du serveur' } satisfies ApiError
  }

  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
  let buffer = ''
  let finished = false

  /** Traite un bloc SSE ; lève sur un événement error. */
  const handleBlock = (block: string) => {
    const parsed = parseBlock(block)
    if (!parsed) return
    if (parsed.event === 'delta') onDelta(String(parsed.data.text ?? ''))
    else if (parsed.event === 'error') {
      throw {
        code: String(parsed.data.code ?? 'unknown_error'),
        message: String(parsed.data.message ?? 'Erreur inconnue'),
      } satisfies ApiError
    } else if (parsed.event === 'done') finished = true
  }

  try {
    while (!finished) {
      const chunk = await reader.read().catch(() => {
        throw { code: 'network_error', message: 'Connexion interrompue' } satisfies ApiError
      })
      if (chunk.done) break
      // Normalisation sur le tampon cumulé : un \r\n peut être coupé entre deux chunks.
      buffer = (buffer + chunk.value).replace(/\r\n/g, '\n')
      let sep: number
      while (!finished && (sep = buffer.indexOf('\n\n')) !== -1) {
        const block = buffer.slice(0, sep)
        buffer = buffer.slice(sep + 2)
        handleBlock(block)
      }
    }
    // Reste du tampon : dernier bloc non terminé par une ligne vide.
    if (!finished && buffer.trim()) handleBlock(buffer)
    if (!finished) {
      throw { code: 'network_error', message: 'Connexion interrompue' } satisfies ApiError
    }
  } finally {
    reader.cancel().catch(() => {})
  }
}
