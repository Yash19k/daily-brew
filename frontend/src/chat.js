// Optional Brew Buddy chat widget (DECISIONS.md ADR-056). Flask renders the markup and loads this file
// only when CHAT_ENABLED=yes. The browser sends only the question to /api/chat; brew.answer() and the
// API key stay on the server. Every reply is written with textContent, never parsed as HTML.
import './chat.css'

const LOCAL_ROUTES = ['health', 'tracking', 'health_tracking', 'clarify', 'unsupported'] // brew.LOCAL_ROUTES
const TIMEOUT_MS = 45000 // the server's provider timeout is 30 s
const OFFLINE = "I couldn't reach the assistant. Please check your connection and try again."

const root = document.getElementById('brew-chat')
if (root) mount(root)

function mount(root) {
  const find = selector => root.querySelector(selector)
  const toggle = find('.bc-toggle'), panel = find('.bc-panel'), close = find('.bc-close')
  const log = find('.bc-log'), form = find('.bc-form'), input = find('.bc-input'), send = find('.bc-send')
  let busy = false

  function open() {
    root.dataset.state = 'open'
    panel.hidden = false
    toggle.setAttribute('aria-expanded', 'true')
    input.focus()
  }

  function shut() {
    const hadFocus = panel.contains(document.activeElement) || document.activeElement === document.body
    delete root.dataset.state // shows the toggle again before focus returns to it
    panel.hidden = true
    toggle.setAttribute('aria-expanded', 'false')
    if (hadFocus) toggle.focus()
  }

  // One message: a hidden speaker name for screen readers, the text, and an optional route label.
  function add(kind, text, meta) {
    const item = document.createElement('li')
    item.className = 'bc-msg bc-' + kind
    const body = document.createElement('p')
    body.className = 'bc-text'
    body.textContent = text
    const speaker = document.createElement('span')
    speaker.className = 'bc-sr'
    speaker.textContent = kind === 'you' ? 'You: ' : 'Brew Buddy: '
    body.prepend(speaker)
    item.append(body)
    if (meta) {
      const label = document.createElement('p')
      label.className = 'bc-meta'
      label.textContent = meta
      item.append(label)
    }
    log.append(item)
    log.scrollTop = log.scrollHeight
    return item
  }

  // The route label, like the terminal chat: local routes never call a model.
  function routeLabel(data) {
    if (LOCAL_ROUTES.includes(data.route)) return 'Answered locally, no AI call'
    const tokens = data.input_tokens
    return 'AI answer · ' + (typeof tokens === 'number' ? tokens.toLocaleString('en-IN') + ' input tokens' : 'input tokens not reported')
  }

  async function ask(question) {
    try {
      const response = await fetch('/api/chat', {
        method: 'POST', credentials: 'same-origin', signal: AbortSignal.timeout(TIMEOUT_MS),
        headers: {'Content-Type': 'application/json'}, body: JSON.stringify({question}),
      })
      const data = await response.json().catch(() => ({}))
      if (response.ok && typeof data.answer === 'string') return ['bot', data.answer, routeLabel(data)]
      if (typeof data.answer === 'string') return ['bot', data.answer, 'Not answered by AI this time'] // 503
      return ['status', typeof data.error === 'string' ? data.error : OFFLINE] // 400, 403, 413, 415, 429
    } catch {
      return ['status', OFFLINE]
    }
  }

  form.addEventListener('submit', async event => {
    event.preventDefault()
    const question = input.value.trim()
    if (!question || busy) return
    busy = true
    send.disabled = true
    form.setAttribute('aria-busy', 'true')
    add('you', question)
    input.value = ''
    const typing = add('bot bc-typing', 'typing…')
    const [kind, text, meta] = await ask(question)
    typing.remove()
    add(kind, text, meta)
    busy = false
    send.disabled = false
    form.removeAttribute('aria-busy')
    if (!panel.hidden) input.focus()
  })

  toggle.addEventListener('click', open)
  close.addEventListener('click', shut)
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && !panel.hidden) shut()
  })
  root.hidden = false // the widget appears only once this script is running
}
