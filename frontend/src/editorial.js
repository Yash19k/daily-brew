import {hills,postcard} from './print'
import './editorial.css'

const arrow = `<svg aria-hidden="true" viewBox="0 0 32 32" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.7">
  <path d="M3 16h25m-11-11 11 11-11 11" />
</svg>`
const repeat = (n, draw) => Array.from({ length: n }, (_, i) => draw(i)).join('')

// Reuse an engraved leaf, cherry and flower as movable printing blocks.
function branch() {
  const leaves = [
    [172, 308, -146, 0.94], [258, 237, -110, 1.05], [375, 151, -80, 0.74],
    [387, 151, -4, 0.91], [449, 104, -35, 0.66], [264, 236, 17, 1.17],
    [152, 324, 19, 1.01], [94, 363, -125, 0.61],
  ]
  const cherries = [
    [128, 331, -20], [142, 297, -42], [168, 291, 2], [197, 313, 31],
    [167, 328, 28], [183, 360, -32], [259, 227, -26], [286, 213, 9],
    [249, 260, -11], [280, 253, 19], [309, 239, -6], [297, 273, 27],
    [366, 162, 24], [388, 135, 25], [398, 171, -41],
  ]
  const blossoms = [[212, 260, 0.82], [332, 179, 1], [364, 123, 0.55], [420, 110, 0.6], [113, 357, 0.7]]
  return `<svg class="ed-branch" viewBox="0 0 590 414" aria-hidden="true"
      stroke-linejoin="round" stroke-linecap="round" stroke="currentColor" fill="none">
    <defs>
      <path id="ed-leaf-outline" d="M0 0C30-2 33-24 57-31Q70-42 91-41C114-49 125-36 142-37Q166-33 176-18Q187-5 211-1C189 0 177 25 153 27Q127 42 112 40Q88 46 71 35Q47 32 37 18Q20 4 0 0Z"/>
      <clipPath id="ed-leaf-clip"><use href="#ed-leaf-outline"/></clipPath>
      <g id="ed-leaf">
        <use href="#ed-leaf-outline" fill="var(--ed-dark)" stroke-width="2"/>
        <g clip-path="url(#ed-leaf-clip)">
          ${repeat(2, side => `<g transform="scale(1 ${side === 1 ? -1 : 1})">
            ${repeat(10, i => {
              const x = i * 18 + 17 + side * 9
              const y = (i * 0.48).toFixed(1)
              return `<g transform="translate(${x} -${y})">
                <path d="M0 0Q17-6 24-21T50-45" stroke-width="1.6"/>
                ${repeat(5, j => `<path d="M${j * 3 + 1} -2q13-8 18-18t26-29" opacity="${0.8 - j * .105}" stroke-width=".75"/>`)}
              </g>`
            })}
          </g>`)}
          <path d="M0 0Q87-1 130-5T211-1" stroke="var(--ed-dark)" stroke-width="7"/>
          <path d="M0 0Q87-1 130-5T211-1Q95 0 0 0" fill="currentColor" stroke-width="1.4"/>
        </g>
      </g>
      <g id="ed-cherry">
        <path d="M-16 2C-16-11-9-20 1-20C22-20 21 17 2 19C-10 20-16 14-16 2Z" fill="var(--ed-cherry)" stroke="var(--ed-dark)" stroke-width="2"/>
        <g stroke="var(--ed-dark)">
          ${repeat(6, i => `<path d="M${4 + i * 2} -11q6 19-${12 - i} ${23 + i}" stroke-width=".9" transform="rotate(${i * 5})"/>`)}
          <path d="M-3-16q4-5 8 0l-5 2Z" fill="var(--ed-dark)"/>
        </g>
        <path stroke-width="2" d="M-11 0q0-7 6-11m-6 16v1"/>
      </g>
      <g id="ed-flower">
        ${repeat(5, i => `<g transform="rotate(${i * 72})">
          <path d="M0 2C-5-8-21-25-6-29C-5-37 10-35 11-26Q12-13 0 2Z" fill="currentColor" stroke="var(--ed-dark)" stroke-width="1.4"/>
          <path stroke="var(--ed-dark)" d="M0 0Q-2-17 6-28M0 0Q-4-12-6-21M0 0Q3-12 7-17"/>
        </g>`)}
        <circle r="6" fill="var(--ed-cherry)" stroke="var(--ed-dark)"/>
        ${repeat(8, i => `<circle transform="rotate(${i * 45})" cy="-8" r="1.7" fill="var(--ed-dark)"/>`)}
      </g>
    </defs>
    <path d="M-11 426C148 388 274 197 475 85M-11 436C164 386 272 201 476 85" stroke-width="2.7"/>
    ${leaves.map(([x, y, r, s]) => `<use href="#ed-leaf" transform="translate(${x} ${y}) rotate(${r}) scale(${s})"/>`).join('')}
    <g class="ed-fruit">${cherries.map(([x, y, r]) => `<use href="#ed-cherry" transform="translate(${x} ${y}) rotate(${r})"/>`).join('')}</g>
    ${blossoms.map(([x, y, s]) => `<use href="#ed-flower" transform="translate(${x} ${y}) scale(${s})"/>`).join('')}
  </svg>`
}

function footerMarkup() {
  return `${hills(true)}<nav aria-label="Footer">
    <a href="#product">The six-pack</a>
    <a href="#ingredients">Ingredients</a>
    <a href="#pour">How to serve</a>
    <a href="#reviews">Reviews</a>
    <a href="#faq">FAQs</a>
    <a href="#top">Back to top ${arrow}</a>
  </nav>
  <svg class="ed-sign" viewBox="0 0 1200 242" role="img" aria-label="Daily Brew">
    <text x="0" y="225" textLength="500" lengthAdjust="spacingAndGlyphs">DAILY</text>
    <text x="675" y="225" textLength="525" lengthAdjust="spacingAndGlyphs">BREW</text>
    <g transform="translate(585 121)">
      <g class="ed-rays">
        ${repeat(28, i => `<path d="M0-51V-${i % 2 === 0 ? 80 : 67}" transform="rotate(${i * 360 / 28})" stroke="currentColor" stroke-width="4"/>`)}
      </g>
      <g transform="rotate(36)">
        <path d="M0-42C-40-38-43 39-5 42Q8 27-3 2T0-42ZM6-42C40-36 43 39 1 42Q13 21 3-1T6-42Z"/>
      </g>
    </g>
  </svg>`
}

export function mountEditorial(product) {
  const benefits = document.querySelector('#benefits')
  const reviews = document.querySelector('#reviews')
  const faq = document.querySelector('#faq')
  const footer = document.querySelector('#footer')
  const events = new AbortController()
  const options = { signal: events.signal }
  let index = 0
  benefits.innerHTML = `<div class="ed-intro">
      <h2>Worth the<br>wait.</h2>
      ${branch()}
    </div>
    <ol class="ed-list"></ol>`
  reviews.innerHTML = `<div class="ed-post" aria-hidden="true"></div><div class="ed-message"><h2 class="ed-kicker"></h2><div class="ed-carousel" role="group" aria-roledescription="carousel" aria-label="Sample reviews"><div class="ed-quotes" aria-live="polite" aria-atomic="true"></div><div class="controls"><button data-delta="-1" aria-label="Previous review">${arrow}</button><span></span><button data-delta="1" aria-label="Next review">${arrow}</button></div></div></div>`
  faq.innerHTML = `<div><p class="ed-kicker"></p><h2>FAQs<span>?</span></h2><a class="ed-return" href="#product">Back to the six-pack ${arrow}</a></div><div class="ed-questions"></div>`
  footer.innerHTML = footerMarkup()

  function showReview(next) {
    const figures = reviews.querySelectorAll('figure')
    index = (next + figures.length) % figures.length
    reviews.querySelector('.controls span').textContent = '0'+(index+1)+' / 0'+figures.length
    reviews.querySelectorAll('.print').forEach((card,i)=>card.dataset.order=(i-index+figures.length)%figures.length)
    figures.forEach((figure, i) => {
      figure.setAttribute('aria-hidden', String(i !== index))
    })
  }

  function update(next) {
    benefits.querySelector('ol').innerHTML = next.benefits.map(({ title, text }, i) => `
      <li><span class="ed-kicker" aria-hidden="true">0${i + 1}</span>
        <div><h3>${title}</h3><p>${text}</p></div>
      </li>`).join('')
    reviews.querySelector('.ed-post').innerHTML=next.reviews.map(({city},i)=>postcard(city,i)).join('')
    reviews.querySelector('h2').textContent = `${next.flavour}  /  Fictional sample reviews`
    reviews.querySelector('.ed-quotes').innerHTML = next.reviews.map(({ quote, name, city }) => `
      <figure aria-hidden="true">
        <blockquote>“${quote}”</blockquote>
        <figcaption>${name}<span>${city}</span></figcaption>
      </figure>`).join('')
    showReview(0)
    faq.querySelector('.ed-kicker').textContent = `${next.flavour} cold brew`
    faq.querySelector('.ed-questions').innerHTML = next.faqs.map(({ question, answer }, i) => `
      <h3><button type="button" aria-expanded="false" aria-controls="ed-answer-${i}">
        <b aria-hidden="true">0${i+1}</b>${question}<span aria-hidden="true"></span>
      </button></h3>
      <div class="ed-answer" id="ed-answer-${i}" inert>
        <div><p>${answer}</p></div>
      </div>`).join('')
  }

  reviews.addEventListener('click', event => {
    const button = event.target.closest('button[data-delta]')
    if (button) showReview(index + Number(button.dataset.delta))
  }, options)
  let start
  reviews.addEventListener('touchstart',e=>{start=e.touches[0]},options)
  reviews.addEventListener('touchend',e=>{
    if(!start)return
    const dx=e.changedTouches[0].clientX-start.clientX
    if(Math.abs(dx)>48 && Math.abs(dx)>Math.abs(e.changedTouches[0].clientY-start.clientY))showReview(index-Math.sign(dx))
    start=null
  }, options)
  faq.addEventListener('click', event => {
    const button = event.target.closest('button[aria-controls]')
    if (!button) return
    const expanded = button.getAttribute('aria-expanded') === 'true'
    button.setAttribute('aria-expanded', String(!expanded))
    document.getElementById(button.getAttribute('aria-controls')).inert = expanded
  }, options)
  update(product)

  function dispose() {
    events.abort()
    for (const element of [benefits, reviews, faq, footer]) element.replaceChildren()
  }
  return { update, dispose }
}
