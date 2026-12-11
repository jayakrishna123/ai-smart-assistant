import { useEffect, useRef, useState } from "react";

import {
  approveAction,
  uploadDocument,
  getConversationHistory,
  streamMessage,
} from "../api";

import type { Conversation, Message } from "../api";

function createConversation(): Conversation {
  return {
    id: crypto.randomUUID(),
    title: "New conversation",
    messages: [],
  };
}

function getErrorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "Something went wrong.";
}
const STORAGE_KEY = "ai-assistant-thread-ids";

function getSavedThreadIds(): string[] {
  try {
    const stored = localStorage.getItem(STORAGE_KEY);

    const data: unknown = JSON.parse(stored ?? "[]");

    if (!Array.isArray(data)) {
      return [];
    }

    return [
      ...new Set(
        data.filter(
          (id): id is string =>
            typeof id === "string" && id.length > 0 && id.length <= 100,
        ),
      ),
    ];
  } catch {
    return [];
  }
}

async function restoreConversation(threadId: string): Promise<Conversation> {
  const result = await getConversationHistory(threadId);

  const messages: Message[] = result.history.map((item, index) => ({
    id: `${threadId}-${index}`,
    role: item.role === "human" ? "user" : "assistant",
    content: item.content,
  }));

  const latest = result.latest_response;

  if (latest) {
    const last = messages[messages.length - 1];

    if (latest.status !== "approval_required" && last?.role === "assistant") {
      last.response = latest;

      last.content = latest.answer ?? last.content;
    } else {
      messages.push({
        id: crypto.randomUUID(),
        role: "assistant",
        content: latest.answer ?? latest.approval?.message ?? "",
        response: latest,
      });
    }
  }

  const firstQuestion = messages.find((message) => message.role === "user");

  return {
    id: threadId,
    title: firstQuestion?.content.slice(0, 40) ?? "New conversation",
    messages,
    blockedReason: result.workflow_blocked
      ? "This workflow requires recovery."
      : result.pending_approval && !latest?.approval
        ? "Unable to restore pending approval."
        : undefined,
  };
}

export function useChat() {
  const [savedIds] = useState(getSavedThreadIds);

  const [conversations, setConversations] = useState<Conversation[]>(() =>
    savedIds.length > 0
      ? savedIds.map((id) => ({
          id,
          title: "Loading conversation...",
          messages: [],
        }))
      : [createConversation()],
  );

  const [restoring, setRestoring] = useState(savedIds.length > 0);

  const [activeId, setActiveId] = useState(conversations[0].id);

  const [question, setQuestion] = useState("");

  const [loading, setLoading] = useState(false);

  const [error, setError] = useState("");

  const [uploading, setUploading] = useState(false);

  const [uploadStatus, setUploadStatus] = useState("");

  // Prevent simultaneous requests
  const requestLock = useRef(false);

  const busy = loading || uploading || restoring;

  const activeConversation = conversations.find(
    (conversation) => conversation.id === activeId,
  );

  const messages = activeConversation?.messages ?? [];

  const lastMessage = messages[messages.length - 1];

  const approvalPending = lastMessage?.response?.status === "approval_required";
  const blockedReason = activeConversation?.blockedReason;

  const cannotSend = approvalPending || Boolean(blockedReason);
  const [progress, setProgress] = useState("");
  // Create conversation
  useEffect(() => {
    let cancelled = false;

    async function restoreHistory() {
      if (savedIds.length === 0) return;

      const restored = await Promise.all(
        savedIds.map(async (id) => {
          try {
            return await restoreConversation(id);
          } catch {
            return {
              id,
              title: "History unavailable",
              messages: [],
              blockedReason:
                "Unable to restore conversation. Refresh to retry.",
            } satisfies Conversation;
          }
        }),
      );

      if (!cancelled) {
        setConversations(restored);
        setRestoring(false);
      }
    }

    void restoreHistory();

    return () => {
      cancelled = true;
    };
  }, [savedIds]);

  useEffect(() => {
    try {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify(conversations.map((conversation) => conversation.id)),
      );
    } catch {
      // Chat remains usable if browser storage is unavailable.
    }
  }, [conversations]);

  function handleNewChat() {
    if (requestLock.current) return;
    if (restoring) return;
    const conversation = createConversation();

    setConversations((previous) => [conversation, ...previous]);

    setActiveId(conversation.id);
    setQuestion("");
    setError("");
  }

  // Switch conversation

  function handleSelectChat(id: string) {
    if (requestLock.current) return;
    if (restoring) return;
    setActiveId(id);
    setQuestion("");
    setError("");
  }

  // Common message insertion

  function appendMessage(threadId: string, message: Message) {
    setConversations((previous) =>
      previous.map((conversation) => {
        if (conversation.id !== threadId) {
          return conversation;
        }

        return {
          ...conversation,

          title:
            conversation.messages.length === 0 && message.role === "user"
              ? message.content.slice(0, 40)
              : conversation.title,

          messages: [...conversation.messages, message],
        };
      }),
    );
  }

  // Common message update

  function updateMessage(
    threadId: string,
    messageId: string,
    changes: Partial<Message>,
  ) {
    setConversations((previous) =>
      previous.map((conversation) => {
        if (conversation.id !== threadId) {
          return conversation;
        }

        return {
          ...conversation,

          messages: conversation.messages.map((message) =>
            message.id === messageId ? { ...message, ...changes } : message,
          ),
        };
      }),
    );
  }

  // Send chat message

  async function handleSend() {
    const text = question.trim();

    if (!text || restoring || requestLock.current || cannotSend) {
      return;
    }

    const threadId = activeId;

    requestLock.current = true;

    setLoading(true);
    setError("");
    setQuestion("");

    setProgress("Connecting to AI assistant...");

    const startTime = performance.now();

    appendMessage(threadId, {
      id: crypto.randomUUID(),
      role: "user",
      content: text,
    });

    try {
      const response = await streamMessage(threadId, text, setProgress);

      const elapsedMs = Math.round(performance.now() - startTime);

      appendMessage(threadId, {
        id: crypto.randomUUID(),
        role: "assistant",

        content:
          response.answer ??
          response.approval?.message ??
          "No answer received.",

        response,
        elapsedMs,
      });
    } catch (error) {
      setError(getErrorMessage(error));

      // Do not automatically repeat an interrupted request.

      setConversations((previous) =>
        previous.map((conversation) =>
          conversation.id === threadId
            ? {
                ...conversation,
                blockedReason:
                  "Request status is uncertain. Refresh to restore conversation state.",
              }
            : conversation,
        ),
      );
    } finally {
      requestLock.current = false;

      setLoading(false);
      setProgress("");
    }
  }
  // Human approval

  async function handleApproval(message: Message, approved: boolean) {
    const approval = message.response?.approval;
    if (restoring) return;
    if (
      requestLock.current ||
      !approval ||
      message.approvalUncertain ||
      message.id !== lastMessage?.id ||
      message.response?.status !== "approval_required"
    ) {
      return;
    }

    const expiresAt = Date.parse(approval.expires_at ?? "");

    if (approved && (!Number.isFinite(expiresAt) || Date.now() >= expiresAt)) {
      setError("Approval has expired.");

      return;
    }

    const threadId = activeId;

    requestLock.current = true;

    setLoading(true);
    setError("");

    try {
      const response = await approveAction(threadId, approved);

      updateMessage(threadId, message.id, {
        content:
          response.answer ??
          response.approval?.message ??
          "Operation finished.",

        response,

        approvalUncertain: false,
      });
    } catch (error) {
      updateMessage(threadId, message.id, {
        approvalUncertain: true,
      });

      setError(
        `${getErrorMessage(error)}. ` +
          "Verify workflow status before retrying.",
      );
    } finally {
      requestLock.current = false;
      setLoading(false);
    }
  }

  // Upload PDF

  async function handleUpload(file: File) {
    if (requestLock.current) return;
    if (restoring) return;
    setError("");
    setUploadStatus("");

    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setError("Only PDF files are supported.");

      return;
    }

    if (file.size === 0) {
      setError("The selected file is empty.");

      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      setError("Maximum file size is 10 MB.");

      return;
    }

    requestLock.current = true;

    setUploading(true);

    try {
      await uploadDocument(file);

      setUploadStatus(`${file.name} uploaded successfully.`);
    } catch (error) {
      setError(getErrorMessage(error));
    } finally {
      requestLock.current = false;
      setUploading(false);
    }
  }

  return {
    conversations,
    activeId,
    activeConversation,
    messages,
    lastMessage,

    question,
    setQuestion,

    loading,
    uploading,
    busy,
    error,
    uploadStatus,
    approvalPending,

    handleNewChat,
    handleSelectChat,
    handleSend,
    handleApproval,
    handleUpload,

    restoring,
    blockedReason,
    cannotSend,
    progress,
  };
}
