import { useEffect, useRef, useState } from "react";

import {
  Bot,
  Plus,
  Send,
  Menu,
  MessageSquare,
  LoaderCircle,
  Sparkles,
  AlertCircle,
  Upload,
  LogOut,
} from "lucide-react";

import { useChat } from "./hooks/useChat";

import ChatMessage from "./components/ChatMessage";
import LoginPage from "./components/LoginPage";
import { setAccessToken, type AuthUser, type LoginResponse } from "./api";

function ChatWorkspace({
  user,
  onLogout,
}: {
  user: AuthUser;
  onLogout: () => void;
}) {
  const chat = useChat();

  const [sidebarOpen, setSidebarOpen] = useState(false);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth",
    });
  }, [chat.messages, chat.loading]);

  return (
    <div
      className="flex h-dvh overflow-hidden
      bg-slate-950 text-slate-100"
    >
      {/* Mobile sidebar overlay */}

      {sidebarOpen && (
        <div
          className="fixed inset-0 z-20
            bg-black/60 md:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}

      <aside
        className={`
        fixed inset-y-0 left-0 z-30
        w-72 flex-col border-r
        border-slate-800 bg-slate-900
        md:static md:flex
        ${sidebarOpen ? "flex" : "hidden"}
      `}
      >
        <div className="p-5">
          <div
            className="mb-6 flex
            items-center gap-3"
          >
            <Bot
              className="h-8 w-8
              text-indigo-400"
            />

            <div>
              <h1 className="font-semibold">AI Smart Assistant</h1>

              <p
                className="text-xs
                text-slate-400"
              >
                Enterprise AI Workspace
              </p>
            </div>
          </div>

          {/* New chat */}

          <button
            disabled={chat.busy}
            onClick={() => {
              chat.handleNewChat();
              setSidebarOpen(false);
            }}
            className="flex w-full items-center
              justify-center gap-2 rounded-xl
              bg-indigo-600 px-4 py-3 text-sm
              hover:bg-indigo-500
              disabled:opacity-50"
          >
            <Plus size={18} />
            New chat
          </button>

          {/* PDF upload */}

          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,application/pdf"
            className="hidden"
            onChange={(event) => {
              const file = event.target.files?.[0];

              if (file) {
                void chat.handleUpload(file);
              }

              event.target.value = "";
            }}
          />

          <button
            disabled={chat.busy}
            onClick={() => fileInputRef.current?.click()}
            className="mt-3 flex w-full
              items-center justify-center gap-2
              rounded-xl border border-slate-700
              px-4 py-3 text-sm
              hover:bg-slate-800
              disabled:opacity-50"
          >
            {chat.uploading ? (
              <LoaderCircle size={18} className="animate-spin" />
            ) : (
              <Upload size={18} />
            )}

            {chat.uploading ? "Uploading document..." : "Upload PDF"}
          </button>

          {chat.uploadStatus && (
            <div
              role="status"
              className="mt-3 rounded-lg
                bg-emerald-950/40 p-3
                text-xs text-emerald-400"
            >
              {chat.uploadStatus}
            </div>
          )}
        </div>

        {/* Conversation list */}

        <div
          className="flex-1
          overflow-y-auto px-3"
        >
          <p
            className="mb-3 px-2 text-xs
            font-semibold text-slate-500"
          >
            CONVERSATIONS
          </p>

          {chat.conversations.map((conversation) => (
            <button
              key={conversation.id}
              disabled={chat.busy}
              onClick={() => {
                chat.handleSelectChat(conversation.id);

                setSidebarOpen(false);
              }}
              className={`mb-1 flex w-full
                items-center gap-3 rounded-lg
                px-3 py-3 text-left text-sm
                hover:bg-slate-800
                ${
                  chat.activeId === conversation.id
                    ? "bg-slate-800 text-white"
                    : "text-slate-400"
                }
              `}
            >
              <MessageSquare size={16} className="shrink-0" />

              <span className="truncate">{conversation.title}</span>
            </button>
          ))}
        </div>

        <div
          className="border-t
          border-slate-800 p-5 text-xs
          text-slate-500"
        >
          @jayakrishna chadalawada
        </div>
        <div
          className="mt-4 min-w-0 border-t
  border-slate-800 px-3 pt-4 pb-3"
        >
          <div className="space-y-2">
            <p
              className="text-sm font-medium
      leading-5 text-slate-200
      whitespace-normal wrap-anywhere"
            >
              {user.name}
            </p>

            <div
              className="flex flex-wrap items-center
      gap-x-2 gap-y-1 text-xs text-slate-400"
            >
              <span className="wrap-anywhere">{user.employee_id}</span>

              <span className="capitalize">· {user.role}</span>
            </div>
          </div>

          <button
            type="button"
            disabled={chat.busy}
            onClick={onLogout}
            className="mt-4 flex w-full items-center
              justify-center gap-2 rounded-lg
              border border-slate-700 px-3 py-2.5
              text-sm text-red-400
              hover:bg-slate-800
              disabled:opacity-50"
          >
            <LogOut size={16} className="shrink-0" />

            <span>Sign out</span>
          </button>
        </div>
      </aside>

      {/* Main workspace */}

      <main
        className="flex min-w-0
        flex-1 flex-col"
      >
        {/* Header */}

        <header
          className="flex items-center
          justify-between border-b
          border-slate-800 px-5 py-4"
        >
          <div
            className="flex min-w-0
            items-center gap-3"
          >
            <button
              aria-label="Open sidebar"
              className="md:hidden"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu size={22} />
            </button>

            <h2 className="truncate font-medium">
              {chat.activeConversation?.title}
            </h2>
          </div>

          <span
            className="text-xs
            text-indigo-400"
          >
            AI Assistant
          </span>
        </header>

        {/* Chat messages */}

        <section
          className="flex-1
          overflow-y-auto"
        >
          <div
            className="mx-auto max-w-4xl
            space-y-6 px-4 py-8 md:px-8"
          >
            {/* Welcome screen */}

            {chat.messages.length === 0 && (
              <div className="py-20 text-center">
                <div
                  className="mx-auto mb-5
                  flex h-20 w-20 items-center
                  justify-center rounded-2xl
                  bg-indigo-500/10"
                >
                  <Sparkles size={36} className="text-indigo-400" />
                </div>

                <h2
                  className="text-3xl
                  font-bold"
                >
                  How can I help you today?
                </h2>

                <p
                  className="mx-auto mt-3
                  max-w-md text-sm leading-6
                  text-slate-400"
                >
                  Ask questions about company policies, programming, employees
                  or enterprise operations.
                </p>

                <div
                  className="mx-auto mt-8 grid
                  max-w-xl gap-3 sm:grid-cols-2"
                >
                  {[
                    "Explain React hooks",
                    "What is the annual leave policy?",
                    "Get EMP001 leave balance",
                    "Write a professional email",
                  ].map((prompt) => (
                    <button
                      key={prompt}
                      disabled={chat.busy}
                      onClick={() => chat.setQuestion(prompt)}
                      className="rounded-xl
                        border border-slate-800
                        bg-slate-900 p-4
                        text-left text-sm
                        hover:border-indigo-500
                        disabled:opacity-50"
                    >
                      {prompt}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* Reusable message component */}

            {chat.messages.map((message) => (
              <ChatMessage
                key={message.id}
                message={message}
                isLatest={message.id === chat.lastMessage?.id}
                loading={chat.busy}
                onApproval={chat.handleApproval}
              />
            ))}

            {/* Loading */}

            {chat.loading && (
              <div
                role="status"
                className="flex items-center
                  gap-3 text-sm text-slate-400"
              >
                <LoaderCircle
                  size={20}
                  className="animate-spin
                    text-indigo-400"
                />

                {chat.progress || "Assistant is processing..."}
              </div>
            )}

            {/* Errors */}

            {chat.error && (
              <div
                role="alert"
                className="flex items-center gap-3
                  rounded-xl border border-red-900
                  bg-red-950/40 p-4 text-sm
                  text-red-300"
              >
                <AlertCircle size={20} className="shrink-0" />

                {chat.error}
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>
        </section>

        {/* Message composer */}

        <footer
          className="border-t
          border-slate-800 bg-slate-950 p-4"
        >
          <form
            onSubmit={(event) => {
              event.preventDefault();

              void chat.handleSend();
            }}
            className="mx-auto flex max-w-4xl
              items-end gap-3 rounded-2xl
              border border-slate-700
              bg-slate-900 p-3
              focus-within:border-indigo-500"
          >
            <textarea
              aria-label="Your message"
              rows={2}
              value={chat.question}
              disabled={chat.busy || chat.approvalPending}
              placeholder={
                chat.approvalPending
                  ? "Waiting for human approval..."
                  : "Ask anything..."
              }
              onChange={(event) => chat.setQuestion(event.target.value)}
              onKeyDown={(event) => {
                if (
                  event.key === "Enter" &&
                  !event.shiftKey &&
                  !event.nativeEvent.isComposing
                ) {
                  event.preventDefault();

                  event.currentTarget.form?.requestSubmit();
                }
              }}
              className="min-w-0 flex-1
                resize-none bg-transparent
                px-2 py-2 text-sm outline-none
                placeholder:text-slate-500"
            />

            <button
              type="submit"
              aria-label="Send message"
              disabled={chat.busy || !chat.question.trim() || chat.cannotSend}
              className="flex h-11 w-11 shrink-0
                items-center justify-center
                rounded-xl bg-indigo-600
                hover:bg-indigo-500
                disabled:opacity-40"
            >
              {chat.restoring && (
                <div
                  className="flex items-center gap-3
                  text-sm text-slate-400"
                >
                  <LoaderCircle size={20} className="animate-spin" />
                  Restoring conversations...
                </div>
              )}

              {chat.blockedReason && (
                <div
                  role="alert"
                  className="rounded-xl border border-amber-800
                    bg-amber-950/30 p-4 text-sm text-amber-300"
                >
                  {chat.blockedReason}
                </div>
              )}

              {chat.loading ? (
                <LoaderCircle className="animate-spin" />
              ) : (
                <Send size={19} />
              )}
            </button>
          </form>

          <p
            className="mt-2 text-center
            text-xs text-slate-500"
          >
            AI-generated answers may contain mistakes.
          </p>
        </footer>
      </main>
    </div>
  );
}

function App() {
  const [session, setSession] = useState<LoginResponse | null>(null);

  function handleLogin(response: LoginResponse) {
    setAccessToken(response.access_token);

    setSession(response);
  }

  function handleLogout() {
    setAccessToken(null);

    setSession(null);
  }

  // Handle unauthorized or expired tokens

  useEffect(() => {
    function handleExpired() {
      setAccessToken(null);

      setSession(null);
    }

    window.addEventListener("auth-expired", handleExpired);

    return () => {
      window.removeEventListener("auth-expired", handleExpired);
    };
  }, []);

  // Automatically clear expired sessions

  useEffect(() => {
    if (!session) return;

    const timer = window.setTimeout(() => {
      setAccessToken(null);

      setSession(null);
    }, session.expires_in * 1000);

    return () => window.clearTimeout(timer);
  }, [session]);

  // Login screen

  if (!session) {
    return <LoginPage onLogin={handleLogin} />;
  }

  // Regular employee workspace restriction

  if (session.user.role !== "admin") {
    return (
      <main
        className="flex min-h-screen
        items-center justify-center
        bg-slate-950 p-6 text-white"
      >
        <div
          className="max-w-md rounded-xl
          border border-slate-800
          bg-slate-900 p-8 text-center"
        >
          <h2 className="text-xl font-semibold">
            Welcome, {session.user.name}
          </h2>

          <p
            className="my-4 text-sm
            text-slate-400"
          >
            Employee authentication is active. Access to the shared AI workspace
            requires administrator permissions.
          </p>

          <button
            onClick={handleLogout}
            className="rounded-lg bg-indigo-600
              px-5 py-2"
          >
            Sign out
          </button>
        </div>
      </main>
    );
  }

  // Authenticated AI workspace

  return <ChatWorkspace user={session.user} onLogout={handleLogout} />;
}

export default App;
