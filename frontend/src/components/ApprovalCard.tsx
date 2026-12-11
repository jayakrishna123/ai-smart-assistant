import { useEffect, useState } from 'react'

import {
  ShieldCheck,
  Clock,
  Check,
  X
} from 'lucide-react'

import type { Approval } from '../api'


interface ApprovalCardProps {
  approval: Approval
  loading: boolean
  uncertain?: boolean
  onDecision: (approved: boolean) => void
}


export default function ApprovalCard({
  approval,
  loading,
  uncertain = false,
  onDecision
}: ApprovalCardProps) {

  const [now, setNow] =
    useState(() => Date.now())

  useEffect(() => {

    const timer = window.setInterval(
      () => setNow(Date.now()),
      1000
    )

    return () => window.clearInterval(timer)

  }, [])


  const expiresAt = Date.parse(
    approval.expires_at ?? ''
  )

  const remaining = Number.isFinite(expiresAt)
    ? Math.max(
        0,
        Math.ceil((expiresAt - now) / 1000)
      )
    : 0

  const expired = remaining === 0

  const minutes = Math.floor(remaining / 60)
  const seconds = remaining % 60

  const countdown =
    `${minutes}:${String(seconds).padStart(2, '0')}`


  return (

    <div className="mt-4 rounded-xl border
      border-amber-500/30 bg-amber-500/5 p-4">

      <div className="flex items-center gap-2
        text-amber-400">

        <ShieldCheck size={20} />

        <h3 className="font-semibold text-sm">
          Human approval required
        </h3>

      </div>

      <p className="mt-2 text-sm text-slate-400">
        Review the proposed operation.
      </p>

      {approval.tool_calls.map(call => (

        <div
          key={call.id}
          className="mt-3 rounded-lg
            bg-slate-950 p-3"
        >

          <p className="mb-3 break-all
            font-medium text-indigo-400">

            {call.name}

          </p>

          {Object.entries(call.args).map(
            ([key, value]) => (

              <div
                key={key}
                className="mb-2 text-xs"
              >

                <span className="text-slate-500">

                  {key.replaceAll('_', ' ')}:

                </span>

                <p className="break-all
                  text-slate-200">

                  {typeof value === 'string'
                    ? value
                    : JSON.stringify(value)}

                </p>

              </div>

            )
          )}

        </div>

      ))}


      <div className={`mt-4 flex items-center
        gap-2 text-xs ${
          expired
            ? 'text-red-400'
            : 'text-amber-400'
        }`}>

        <Clock size={16} />

        {expired
          ? 'Approval expired or unavailable'
          : `Expires in ${countdown}`
        }

      </div>


      {uncertain && (

        <p className="mt-3 text-xs text-red-400">

          Operation status is uncertain.
          Verify the backend status before retrying.

        </p>

      )}


      <div className="mt-4 flex flex-wrap gap-3">

        <button
          type="button"
          disabled={
            loading || expired || uncertain
          }
          onClick={() => onDecision(true)}
          className="flex flex-1 items-center
            justify-center gap-2 rounded-lg
            bg-emerald-600 px-4 py-2 text-sm
            hover:bg-emerald-500
            disabled:opacity-40"
        >

          <Check size={16} />

          Approve

        </button>

        <button
          type="button"
          disabled={loading || uncertain}
          onClick={() => onDecision(false)}
          className="flex flex-1 items-center
            justify-center gap-2 rounded-lg
            bg-red-600 px-4 py-2 text-sm
            hover:bg-red-500
            disabled:opacity-40"
        >

          <X size={16} />

          {expired ? 'Dismiss expired request' : 'Reject'}

        </button>

      </div>

    </div>

  )
}