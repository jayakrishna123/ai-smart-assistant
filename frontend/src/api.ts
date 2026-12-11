export interface AuthUser {
  employee_id: string
  name: string
  department: string | null
  designation: string | null
  email: string
  role: 'admin' | 'employee'
}

export interface LoginResponse {
  access_token: string
  token_type: string
  expires_in: number
  user: AuthUser
}

// Keep the access token in memory

let accessToken: string | null = null

export function setAccessToken(
  token: string | null
) {
  accessToken = token
}

// Common authenticated fetch

async function authenticatedFetch(
  url: string,
  options?: RequestInit
): Promise<Response> {

  const headers = new Headers(
    options?.headers
  )

  const token = accessToken

  if (token) {

    headers.set(
      'Authorization',
      `Bearer ${token}`
    )
  }

  const response = await fetch(url, {
    ...options,
    headers,
    cache: 'no-store'
  })

  if (
    response.status === 401 &&
    token &&
    accessToken === token
  ) {

    setAccessToken(null)

    window.dispatchEvent(
      new Event('auth-expired')
    )
  }

  return response
}
export interface Source {
  file_name: string
  page_number: number
}
export interface Conversation {
  id: string
  title: string
  messages: Message[]
  blockedReason?: string
}

export interface ToolCall {
  name: string
  args: Record<string, unknown>
  id: string
}

export interface Approval {
  type: string
  message: string
  tool_calls: ToolCall[]
  approval_id?: string
  created_at?: string
  expires_at?: string
}

export interface ChatResponse {
  thread_id: string
  question: string
  intent: string
  agent: string

  status:
    | 'completed'
    | 'approval_required'
    | 'rejected'

  answer: string | null
  approval: Approval | null
  sources: Source[]
  tools_used: string[]
  search_question: string | null
  validation_passed: boolean | null
  validation_feedback: string
  correction_attempts: number
  fallback_used: boolean
  tickets_created?: TicketResult[]
}

export interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  response?: ChatResponse
  approvalUncertain?: boolean
  elapsedMs?: number
}

export interface Conversation {
  id: string
  title: string
  messages: Message[]
}

// Common HTTP request handler

async function apiRequest<T>(
  endpoint: string,
  options?: RequestInit
): Promise<T> {

  const response = await authenticatedFetch(
  `/api${endpoint}`,
  options
  )

  if (!response.ok) {

    const error = await response
      .json()
      .catch(() => null)

    throw new Error(
      typeof error?.detail === 'string'
        ? error.detail
        : `Request failed (${response.status})`
    )
  }

  return response.json() as Promise<T>
}


// Chat API

export function sendMessage(
  threadId: string,
  question: string
): Promise<ChatResponse> {

  return apiRequest<ChatResponse>('/chat', {
    method: 'POST',

    headers: {
      'Content-Type': 'application/json'
    },

    body: JSON.stringify({
      thread_id: threadId,
      question
    })
  })
}


// Human approval API

export function approveAction(
  threadId: string,
  approved: boolean
): Promise<ChatResponse> {

  return apiRequest<ChatResponse>(
    '/chat/approve',
    {
      method: 'POST',

      headers: {
        'Content-Type': 'application/json'
      },

      body: JSON.stringify({
        thread_id: threadId,
        approved
      })
    }
  )
}


// Document upload API

export function uploadDocument(
  file: File
): Promise<unknown> {

  const formData = new FormData()

  formData.append('file', file)

  return apiRequest('/documents/upload', {
    method: 'POST',
    body: formData
  })
}

export interface HistoryMessage {
  role: 'human' | 'ai'
  content: string
}

export interface HistoryResponse {
  thread_id: string
  agent: string | null
  total_messages: number
  pending_approval: boolean
  workflow_blocked: boolean
  latest_response: ChatResponse | null
  history: HistoryMessage[]
}

export function getConversationHistory(
  threadId: string
): Promise<HistoryResponse> {

  return apiRequest<HistoryResponse>(
    `/history/${encodeURIComponent(threadId)}`
  )
}
export interface TicketResult {
  ticket_id: number
  employee_id: string
  subject: string
  priority: string
}

type StreamEvent =
  | {
      type: 'progress'
      message: string
    }
  | {
      type: 'final'
      data: ChatResponse
    }
  | {
      type: 'error'
      message: string
      status: number
    }


export async function streamMessage(
  threadId: string,
  question: string,
  onProgress: (message: string) => void
): Promise<ChatResponse> {

  const response = await authenticatedFetch('/api/chat/stream', {
    method: 'POST',

    headers: {
      'Content-Type': 'application/json'
    },

    body: JSON.stringify({
      thread_id: threadId,
      question
    })
  })

  if (!response.ok || !response.body) {

    throw new Error(
      `Streaming request failed (${response.status})`
    )
  }

  const reader = response.body.getReader()

  const decoder = new TextDecoder()

  let buffer = ''

  let finalResponse: ChatResponse | undefined


  function processEvent(line: string) {

    if (!line.trim()) return

    const event = JSON.parse(line) as StreamEvent

    switch (event.type) {

      case 'progress':

        onProgress(event.message)

        break

      case 'final':

        finalResponse = event.data

        break

      case 'error':

        throw new Error(event.message)

      default:

        throw new Error('Unknown streaming event.')
    }
  }


  try {

    while (true) {

      const { done, value } = await reader.read()

      if (done) break

      buffer += decoder.decode(value, {
        stream: true
      })

      const lines = buffer.split('\n')

      buffer = lines.pop() ?? ''

      for (const line of lines) {

        processEvent(line)
      }
    }

    buffer += decoder.decode()

    if (buffer.trim()) {

      processEvent(buffer)
    }

    if (!finalResponse) {

      throw new Error(
        'Stream ended before the final response.'
      )
    }

    return finalResponse

  } finally {

    await reader.cancel().catch(() => undefined)

    reader.releaseLock()
  }
}

export function login(
  username: string,
  password: string
): Promise<LoginResponse> {

  return apiRequest<LoginResponse>(
    '/auth/login',
    {
      method: 'POST',

      headers: {
        'Content-Type': 'application/json'
      },

      body: JSON.stringify({
        username,
        password
      })
    }
  )
}