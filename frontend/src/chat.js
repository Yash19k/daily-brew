// Optional Brew Buddy chat widget (DECISIONS.md ADR-056, ADR-057). Flask renders the markup and loads this file
// only when CHAT_ENABLED=yes. The browser sends only the question to /api/chat; brew.answer() and the
// API key stay on the server. Replies are never parsed as HTML: plain text goes in with textContent, and
// the assistant's Markdown is rebuilt node by node from text nodes (chat-markdown.js).
import {renderMarkdown} from './chat-markdown'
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

  function element(tag, className, text) {
    const node = document.createElement(tag)
    if (className) node.className = className
    if (text !== undefined) node.textContent = text
    return node
  }

  // One message: a hidden speaker name for screen readers, the body, and an optional route label.
  // Only the assistant's replies are read as Markdown; the visitor's own words stay plain text.
  function add(kind, text, {markdown = false, label = null} = {}) {
    const item = element('li', 'bc-msg bc-' + kind)
    const body = element('div', 'bc-text')
    body.append(element('span', 'bc-sr', kind === 'you' ? 'You: ' : 'Brew Buddy: '))
    if (markdown) renderMarkdown(text, body)
    else body.append(element('p', null, text))
    item.append(body)
    if (label) item.append(element('p', 'bc-meta bc-meta-' + label.kind, label.text))
    log.append(item)
    return item
  }

  function typing() {
    const item = element('li', 'bc-msg bc-bot bc-typing')
    const body = element('div', 'bc-text')
    const dots = element('span', 'bc-dots')
    dots.setAttribute('aria-hidden', 'true')
    dots.append(element('i'), element('i'), element('i'))
    body.append(element('span', 'bc-sr', 'Brew Buddy: '), dots, element('span', 'bc-typing-text', 'typing…'))
    item.append(body)
    log.append(item)
    return item
  }

  const toBottom = () => { log.scrollTop = log.scrollHeight }
  // After a reply, show the question at the top with the start of the reply under it, so a long answer
  // reads from its first line. A short exchange just ends at the bottom (scrollTop is capped).
  const toStart = item => { log.scrollTop += item.getBoundingClientRect().top - log.getBoundingClientRect().top - 12 }

  // The route label, like the terminal chat: local routes never call a model.
  function routeLabel(data) {
    if (LOCAL_ROUTES.includes(data.route)) return {kind: 'local', text: 'Answered locally, no AI call'}
    const tokens = data.input_tokens
    return {kind: 'ai', text: 'AI answer · ' + (typeof tokens === 'number'
      ? tokens.toLocaleString('en-IN') + ' input tokens' : 'input tokens not reported')}
  }

  async function ask(question) {
    try {
      const response = await fetch('/api/chat', {
        method: 'POST', credentials: 'same-origin', signal: AbortSignal.timeout(TIMEOUT_MS),
        headers: {'Content-Type': 'application/json'}, body: JSON.stringify({question}),
      })
      const data = await response.json().catch(() => ({}))
      if (response.ok && typeof data.answer === 'string') return ['bot', data.answer, routeLabel(data)]
      if (typeof data.answer === 'string') return ['bot', data.answer, {kind: 'off', text: 'Not answered by AI this time'}]
      return ['status', typeof data.error === 'string' ? data.error : OFFLINE, null] // 400, 403, 413, 415, 429
    } catch {
      return ['status', OFFLINE, null]
    }
  }

  async function submit(question) {
    question = question.trim()
    if (!question || busy) return
    busy = true
    send.disabled = true
    form.setAttribute('aria-busy', 'true')
    find('.bc-suggest')?.remove() // suggestions are only for the first question
    const asked = add('you', question)
    input.value = ''
    const waiting = typing()
    toBottom()
    const [kind, text, label] = await ask(question)
    waiting.remove()
    add(kind, text, {markdown: kind === 'bot', label})
    toStart(asked)
    busy = false
    send.disabled = false
    form.removeAttribute('aria-busy')
    if (!panel.hidden) input.focus()
  }

  form.addEventListener('submit', event => { event.preventDefault(); submit(input.value) })
  for (const chip of root.querySelectorAll('.bc-chip')) chip.addEventListener('click', () => submit(chip.textContent))
  toggle.addEventListener('click', open)
  close.addEventListener('click', shut)
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && !panel.hidden) shut()
  })
  root.hidden = false // the widget appears only once this script is running
}
