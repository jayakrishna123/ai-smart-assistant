import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import {
  Bot,
  User,
  FileText,
  CheckCircle,
  AlertCircle,
  RefreshCw,
} from "lucide-react";

import ApprovalCard from "./ApprovalCard";
import type { Message } from "../api";
import TicketCard from "./TicketCard";

interface ChatMessageProps {
  message: Message;
  isLatest: boolean;
  loading: boolean;

  onApproval: (message: Message, approved: boolean) => void;
}

export default function ChatMessage({
  message,
  isLatest,
  loading,
  onApproval,
}: ChatMessageProps) {
  const response = message.response;

  const isUser = message.role === "user";

  return (
    <div
      className={`flex items-start gap-3
      ${isUser ? "flex-row-reverse" : ""}
    `}
    >
      {/* Avatar */}

      <div
        className={`flex h-9 w-9 shrink-0
        items-center justify-center rounded-full
        ${isUser ? "bg-indigo-600" : "bg-slate-800 text-indigo-400"}
      `}
      >
        {isUser ? <User size={18} /> : <Bot size={20} />}
      </div>

      {/* Message body */}

      <div
        className={`min-w-0 max-w-[85%]
        rounded-2xl px-5 py-4
        ${isUser ? "bg-indigo-600/20" : "border border-slate-800 bg-slate-900"}
      `}
      >
        {isUser ? (
          <p
            className="whitespace-pre-wrap
            wrap-break-word text-sm leading-7"
          >
            {message.content}
          </p>
        ) : (
          <div className="markdown-content">
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              skipHtml
              components={{
                img: () => null,
              }}
            >
              {message.content}
            </ReactMarkdown>
          </div>
        )}
        {/* Created support tickets */}

        {response?.tickets_created?.map((ticket) => (
          <TicketCard key={ticket.ticket_id} ticket={ticket} />
        ))}

        {/* Document citations */}

        {response && response.sources.length > 0 && (
          <div
            className="mt-4 border-t
            border-slate-700 pt-3"
          >
            <h3
              className="mb-3 text-xs
              font-semibold text-slate-400"
            >
              DOCUMENT SOURCES
            </h3>

            <div className="flex flex-wrap gap-2">
              {response.sources.map((source, index) => (
                <div
                  key={index}
                  className="flex items-center
                      gap-2 rounded-lg
                      bg-slate-800 px-3 py-2"
                >
                  <FileText
                    size={16}
                    className="shrink-0
                        text-indigo-400"
                  />

                  <div className="break-all text-xs">
                    <p>{source.file_name}</p>

                    <p className="text-slate-400">Page {source.page_number}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Human approval */}

        {isLatest &&
          response?.status === "approval_required" &&
          response.approval && (
            <ApprovalCard
              key={response.approval.approval_id ?? message.id}
              approval={response.approval}
              loading={loading}
              uncertain={message.approvalUncertain}
              onDecision={(approved) => onApproval(message, approved)}
            />
          )}

        {/* Validation and workflow metadata */}

        {response && (
          <div
            className="mt-4 flex flex-wrap
            items-center gap-3 border-t
            border-slate-700 pt-3 text-xs
            text-slate-400"
          >
            <span>{response.agent}</span>

            <span>{response.status}</span>

            {response.validation_passed === true && (
              <span
                className="flex items-center
                gap-1 text-emerald-400"
              >
                <CheckCircle size={14} />
                Validated
              </span>
            )}

            {response.validation_passed === false && (
              <span
                className="flex items-center
                gap-1 text-red-400"
              >
                <AlertCircle size={14} />
                Validation failed
              </span>
            )}

            {response.correction_attempts > 0 && (
              <span
                className="flex items-center
                gap-1 text-amber-400"
              >
                <RefreshCw size={14} />
                Corrections: {response.correction_attempts}
              </span>
            )}

            {response.fallback_used && (
              <span className="text-blue-400">Fallback model</span>
            )}

            {/* Response execution time */}

            {message.elapsedMs !== undefined && (
              <span className="text-slate-400">
                {(message.elapsedMs / 1000).toFixed(1)}s
              </span>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
