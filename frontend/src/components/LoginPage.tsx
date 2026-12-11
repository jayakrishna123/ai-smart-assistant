import { useRef, useState } from 'react'
import type { FormEvent } from 'react'

import {
  Bot,
  User,
  Lock,
  Eye,
  EyeOff,
  LoaderCircle,
  ShieldCheck
} from 'lucide-react'

import { login } from '../api'

import type { LoginResponse } from '../api'


interface LoginPageProps {
  onLogin: (response: LoginResponse) => void
}


export default function LoginPage({
  onLogin
}: LoginPageProps) {

  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')

  const [showPassword, setShowPassword] =
    useState(false)

  const [loading, setLoading] = useState(false)

  const [error, setError] = useState('')

  const requestLock = useRef(false)


  async function handleLogin(event: FormEvent) {

    event.preventDefault()

    if (requestLock.current) return

    requestLock.current = true

    setLoading(true)
    setError('')

    try {

      const response = await login(
        username.trim(),
        password
      )

      setPassword('')

      onLogin(response)

    } catch (error) {

      setError(
        error instanceof Error
          ? error.message
          : 'Unable to sign in'
      )

    } finally {

      requestLock.current = false

      setLoading(false)
    }
  }


  return (

    <main className="flex min-h-screen items-center
      justify-center bg-slate-950 p-6 text-white">

      <div className="w-full max-w-md">

        <div className="mb-8 text-center">

          <div className="mx-auto mb-4 flex
            h-20 w-20 items-center justify-center
            rounded-2xl bg-indigo-500/10">

            <Bot
              size={40}
              className="text-indigo-400"
            />

          </div>

          <h1 className="text-3xl font-bold">

            AI Smart Assistant

          </h1>

          <p className="mt-2 text-slate-400">

            Enterprise AI Workspace

          </p>

        </div>


        <form
          onSubmit={handleLogin}
          className="space-y-5 rounded-2xl border
            border-slate-800 bg-slate-900 p-8"
        >

          <div>

            <h2 className="text-xl font-semibold">
              Welcome back
            </h2>

            <p className="mt-1 text-sm text-slate-400">
              Sign in to access your workspace.
            </p>

          </div>


          <div>

            <label
              htmlFor="username"
              className="mb-2 block text-sm"
            >
              Employee ID or email
            </label>

            <div className="flex items-center gap-3
              rounded-xl border border-slate-700
              px-4 py-3 focus-within:border-indigo-500">

              <User
                size={18}
                className="text-slate-400"
              />

              <input
                id="username"
                value={username}
                onChange={event =>
                  setUsername(event.target.value)
                }
                autoComplete="username"
                maxLength={255}
                required
                placeholder="Enter employee ID or email"
                className="min-w-0 flex-1
                  bg-transparent outline-none text-sm"
              />

            </div>

          </div>


          <div>

            <label
              htmlFor="password"
              className="mb-2 block text-sm"
            >
              Password
            </label>

            <div className="flex items-center gap-3
              rounded-xl border border-slate-700
              px-4 py-3 focus-within:border-indigo-500">

              <Lock
                size={18}
                className="text-slate-400"
              />

              <input
                id="password"
                type={
                  showPassword ? 'text' : 'password'
                }
                value={password}
                onChange={event =>
                  setPassword(event.target.value)
                }
                autoComplete="current-password"
                maxLength={128}
                required
                placeholder="Enter password"
                className="min-w-0 flex-1
                  bg-transparent outline-none text-sm"
              />

              <button
                type="button"
                aria-label={
                  showPassword
                    ? 'Hide password'
                    : 'Show password'
                }
                onClick={() =>
                  setShowPassword(previous => !previous)
                }
              >

                {showPassword
                  ? <EyeOff size={18} />
                  : <Eye size={18} />
                }

              </button>

            </div>

          </div>


          {error && (

            <div
              role="alert"
              className="rounded-lg bg-red-950/40
                p-3 text-sm text-red-400"
            >

              {error}

            </div>

          )}


          <button
            type="submit"
            disabled={
              loading ||
              !username.trim() ||
              !password
            }
            className="flex w-full items-center
              justify-center gap-2 rounded-xl
              bg-indigo-600 py-3 font-medium
              hover:bg-indigo-500
              disabled:opacity-50"
          >

            {loading && (
              <LoaderCircle
                size={18}
                className="animate-spin"
              />
            )}

            {loading ? 'Signing in...' : 'Sign in'}

          </button>


          <div className="flex items-center
            justify-center gap-2 text-xs
            text-slate-400">

            <ShieldCheck
              size={16}
              className="text-emerald-400"
            />

            Secure employee authentication

          </div>

        </form>


        <p className="mt-6 text-center
          text-xs text-slate-500">

          Powered by LangGraph & Gemini

        </p>

      </div>

    </main>
  )
}