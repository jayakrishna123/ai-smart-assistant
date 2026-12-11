import { CheckCircle, Copy } from 'lucide-react'
import { useState } from 'react'

import type { TicketResult } from '../api'


export default function TicketCard({
  ticket
}: {
  ticket: TicketResult
}) {

  const [copyStatus, setCopyStatus] =
    useState('Copy')

  async function copyReference() {

    try {

      await navigator.clipboard.writeText(
        String(ticket.ticket_id)
      )

      setCopyStatus('Copied')

    } catch {

      setCopyStatus('Copy manually')

    }
  }

  return (

    <div className="mt-4 rounded-xl border
      border-emerald-500/30
      bg-emerald-500/5 p-4">

      <div className="flex items-center gap-2
        text-emerald-400">

        <CheckCircle size={20} />

        <h3 className="text-sm font-semibold">
          Ticket created successfully
        </h3>

      </div>

      <div className="mt-4 rounded-lg
        bg-slate-950 p-4">

        <p className="text-xs text-slate-400">
          Ticket reference number
        </p>

        <div className="mt-2 flex flex-wrap
          items-center justify-between gap-3">

          <h2 className="text-2xl font-bold
            text-indigo-400">

            #{ticket.ticket_id}

          </h2>

          <button
            type="button"
            onClick={copyReference}
            className="flex items-center gap-2
              rounded-lg border border-slate-700
              px-3 py-2 text-xs
              hover:bg-slate-800"
          >

            <Copy size={14} />

            {copyStatus}

          </button>

        </div>

        <div className="mt-4 space-y-2
          border-t border-slate-800
          pt-3 text-sm">

          <p>
            <span className="text-slate-400">
              Employee:
            </span>{' '}
            {ticket.employee_id}
          </p>

          <p>
            <span className="text-slate-400">
              Subject:
            </span>{' '}
            {ticket.subject}
          </p>

          <p className="capitalize">
            <span className="text-slate-400">
              Priority:
            </span>{' '}
            {ticket.priority}
          </p>

        </div>

      </div>

    </div>

  )
}