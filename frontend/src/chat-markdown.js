// A small, safe Markdown subset for Brew Buddy's replies (ADR-057): paragraphs, line breaks, numbered and
// bulleted lists, headings (shown as bold lines), **bold**, *italic* and `code`. It builds DOM nodes one by
// one, and all text goes in as text nodes, so a reply can never inject HTML, scripts or links.

const INLINE = /\*\*(.+?)\*\*|`([^`\n]+)`|\*(?=\S)([^*\n]+?)\*/g

function element(tag, className) {
  const node = document.createElement(tag)
  if (className) node.className = className
  return node
}

// **bold** (which may contain *italic*), `code` and *italic*; everything else stays plain text.
function inline(text, into) {
  let last = 0
  for (const match of text.matchAll(INLINE)) {
    into.append(text.slice(last, match.index))
    const [, bold, code, italic] = match
    if (bold !== undefined) {
      const strong = element('strong')
      inline(bold, strong)
      into.append(strong)
    } else {
      const node = element(code !== undefined ? 'code' : 'em')
      node.textContent = code ?? italic
      into.append(node)
    }
    last = match.index + match[0].length
  }
  into.append(text.slice(last))
}

export function renderMarkdown(text, into) {
  let list = null, paragraph = null
  for (const raw of String(text).replace(/\r/g, '').split('\n')) {
    const line = raw.trim()
    if (!line) { list = paragraph = null; continue }
    const bullet = raw.match(/^\s*[-*•]\s+(.*)$/)
    const numbered = raw.match(/^\s*(\d+)[.)]\s+(.*)$/)
    const heading = raw.match(/^\s*#{1,6}\s+(.*)$/)
    if (bullet || numbered) {
      const tag = bullet ? 'ul' : 'ol'
      if (list?.tagName.toLowerCase() !== tag) {
        list = element(tag)
        if (numbered) list.start = Number(numbered[1])
        into.append(list)
      }
      const item = element('li')
      inline(bullet ? bullet[1] : numbered[2], item)
      list.append(item)
      paragraph = null
    } else if (heading) {
      list = paragraph = null
      const title = element('p', 'bc-md-heading')
      inline(heading[1], title)
      into.append(title)
    } else if (list && /^\s{2,}/.test(raw)) {
      list.lastElementChild.append(' ') // an indented line continues the list item above it
      inline(line, list.lastElementChild)
    } else {
      list = null
      if (paragraph) paragraph.append(element('br'))
      else into.append(paragraph = element('p'))
      inline(line, paragraph)
    }
  }
}
