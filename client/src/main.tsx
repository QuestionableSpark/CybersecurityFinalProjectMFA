import { FormEvent, useState, useEffect } from 'react'
import { createRoot } from 'react-dom/client'
import './style.css'

function App() {
  const [page, setPage] = useState<'home' | 'login' | 'register'>('home')
  const [message, setMessage] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [otpSecret, setOtpSecret] = useState('')
  const [loginStep, setLoginStep] = useState<'password' | 'code'>('password')
  const [challengeId, setChallengeId] = useState('')
  const [remaining, setRemaining] = useState(0)
  const [username, setUsername] = useState<string | null>(null)

  useEffect(() => {
    fetch('/api/me')
      .then((r) => (r.ok ? r.json() : null))
      .then((body) => { if (body) setUsername(body.username) })
      .catch(() => {})
  }, [])

  function goTo(next: 'home' | 'login' | 'register') {
    setPage(next)
    setMessage('')
    setOtpSecret('')
    setLoginStep('password')
    setChallengeId('')
  }

  // Added register handler
  async function register(event: FormEvent<HTMLFormElement>)  {
    event.preventDefault()
    setSubmitting(true)
    setMessage('')
    const form = event.currentTarget
    const data = new FormData(form)
    if (data.get('password') !== data.get('confirm')) {
      setMessage('Register request failed. Passwords do not match. Please try again.')
      setSubmitting(false)
      return
    } 
    try {
      const response = await fetch('/api/auth/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          username: data.get('username'),
          password: data.get('password')
        })
      })
      if (response.status === 201)  {
        const body = await response.json()
        setOtpSecret(body.otp_secret)
        setMessage('Account created, please copy the secret code below into your token. It will not be shown again.')
        form.reset()
      } else if (response.status === 409) {
        setMessage('Inputted Username already taken, please try another.')
      } else if (response.status === 422) {
        setMessage('Invalid username password. Username must be at least 5 characters and password must be between 8 and 64.')
      } else if (!response.ok)  {
        setMessage('Register attempt failed. Please try again.')
      }
    } catch {
        setMessage('Cannot reach the API. Start the development servers and try again.')
    } finally {
      setSubmitting(false)
    }
  }
  // Login Handler
  async function login(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmitting(true)

    setMessage('')
    const form = event.currentTarget
    const data = new FormData(form)

    try {
      const response = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          username: data.get('username'),
          password: data.get('password'),
        }),
      })
      if (response.ok)  {
        const body = await response.json()
        setChallengeId(body.challenge_id)
        setRemaining(body.otp_remaining)
        setLoginStep('code')
      } else  {
        setMessage('Invalid username or password')
      }
    } catch {
      setMessage('Cannot reach the API. Start the development servers and try again.')
    } finally {
      // Clear the password even when the request fails.
      form.reset()
      setSubmitting(false)
    }
  }

  // verifyCode Handler
  async function verifyCode(event: FormEvent<HTMLFormElement>)  {
    event.preventDefault()
    setSubmitting(true)
    setMessage('')
    const form = event.currentTarget
    const data = new FormData(form)
    try {
      const response = await fetch('/api/auth/verify-otp',  {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          challenge_id: challengeId,
          code: data.get('code')
        })
      })
      if (response.ok)  {
        const meResponse = await fetch('/api/me')
        if (meResponse.ok)  {
          const body = await meResponse.json()
          setUsername(body.username)
        } else  {
          setMessage('Signed in, but your account could not be loaded.')
        }
        setLoginStep('password')
        setChallengeId('')
      } else  {
        setMessage('Invalid code. Please sign in again.')
        setLoginStep('password')
        setChallengeId('')
      }
    } catch {
      setMessage('Cannot reach the API. Start the development servers and try again.')
    } finally {
      form.reset()
      setSubmitting(false)
    }
  }

  // Logout Handler
  async function logout() {
    try {
      const response = await fetch('/api/auth/logout', { method: 'POST' })
      if (!response.ok) {
        setMessage('Could not log out. Please try again.')
        return
      }
    } catch {
      setMessage('Cannot reach the API. Start the development servers and try again.')
      return
    }
    setUsername(null)
    setLoginStep('password')
    setChallengeId('')
    setMessage('')
  }

  return (
    <div className="shell">
      <header className="topbar">
        <a href="/" className="brand" onClick={(event) => { event.preventDefault(); goTo('home') }}>
          <span className="brand-mark">M</span> MFA Portal
        </a>
        <nav aria-label="Main navigation">
          <button className={page === 'home' ? 'active' : ''} onClick={() => goTo('home')}>Home</button>
          <button className={page === 'register' ? 'active' : ''} onClick={() => goTo('register')}>Register</button>
          <button className={page === 'login' ? 'active' : ''} onClick={() => goTo('login')}>Login</button>
        </nav>
      </header>
      <main>
        {page === 'home' ? (
          <section className="panel intro">
            <span className="eyebrow">Cybersecurity course project</span>
            <h1>Explore multi-factor authentication.</h1>
            <p>A small portal for building and studying a two-step sign-in process. This homepage is public.</p>
            <button className="primary" onClick={() => goTo('login')}>Go to login <span aria-hidden="true">→</span></button>
          </section>
        ) : page === 'register' ? (
          <section className="panel login-panel">
            <span className="eyebrow">Create new account</span> 
            <h1>Register</h1>
            <p>Choose a new username and password. Passwords will be stored as salted Argon2 hashes.</p>
            <form onSubmit={register}>
              <label htmlFor="reg-username">Username</label>
              <input
                id="reg-username"
                name="username"
                autoComplete="username"
                required
                minLength={5}
                maxLength={32}
                pattern="[A-Za-z0-9_.\-]+"
                title="5-32 characters: letters, numbers, underscore, dot, or hyphen"
              />
              <label htmlFor="reg-password">Password</label>
              <input
                id="reg-password"
                name="password"
                type="password"
                autoComplete="new-password"
                required
                minLength={8}
                maxLength={64}
              />
              <label htmlFor="reg-confirm">Confirm password</label>
              <input
                id="reg-confirm"
                name="confirm"
                type="password"
                autoComplete="new-password"
                required
              />
              <button className="primary" type="submit" disabled={submitting}>
                {submitting ? 'Creating...' : 'Create account'}
              </button>
            </form>
            {message && <p role="status" className="status">{message}</p>}
            {otpSecret && (
              <p className="status"><code>{otpSecret}</code></p>
            )}
          </section>
        ) : username ? (
          <section className="panel login-panel">
            <span className="eyebrow">Authenticated</span>
            <h1>Signed in as {username}</h1>
            <p>Sign in successful: Your password and one-time code from your token were verified.</p>
            <button className="primary" onClick={logout}>Log out</button>
          </section>
        ) : loginStep === 'code' ? (
          <section className="panel login-panel">
            <span className="eyebrow"> Step 2 of 2 | One-time code</span>
            <h1>Enter your code.</h1>
            <p>On your token, ask for code number <strong>{remaining}</strong> and enter the code it prints.</p>
            <form onSubmit={verifyCode}>
              <label htmlFor="code">One-time code</label>
              <input id="code" name="code" autoComplete="off" required />
              <button className="primary" type="submit" disabled={submitting}>
                {submitting ? 'Verifying...' : 'Verify'}
              </button>
            </form>
            {message && <p role="status" className="status">{message}</p>}
          </section>
        ) : (
          <section className="panel login-panel">
            <span className="eyebrow">Step 1 of 2 | Password</span>
            <h1>Sign in</h1>
            <p>Enter your username and password. You will then be asked for a one-time code.</p>
            <form onSubmit={login}>
              <label htmlFor="username">Username</label>
              <input id="username" name="username" autoComplete="username" required />
              <label htmlFor="password">Password</label>
              <input id="password" name="password" type="password" autoComplete="current-password" required />
              <button className="primary" type="submit" disabled={submitting}>{submitting ? 'Checking…' : 'Continue'}</button>
            </form>
            {message && <p role="status" className="status">{message}</p>}
          </section>
        )}
      </main>
      <footer>Educational prototype · Two-factor authentication demo</footer>
    </div>
  )
}

createRoot(document.getElementById('root')!).render(<App />)
