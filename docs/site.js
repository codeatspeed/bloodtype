const $ = id => document.getElementById(id)

function fit(editor) {
  editor.style.height = 'auto'
  editor.style.height = editor.scrollHeight + editor.offsetHeight - editor.clientHeight + 'px'
}

// The font does the marking. This finds the same phrases only to count them; tests/test_site.py checks it against HarfBuzz.
const LETTER = 'A-Za-z0-9À-ÖØ-öø-ÿ'
const WORD = new RegExp(`[${LETTER}]+(?:['’\\-‑._][${LETTER}]+)*`, 'g')
function count(text, kinds) {
  const words = [...text.matchAll(WORD)].map(m => [m.index, m.index + m[0].length]), found = {red: 0, anchors: 0}
  for (let i = 0; i < words.length; i++) {
    let best = null
    for (let n = 0; n < 8 && i + n < words.length; n++) {
      if (n && !/^[ \u00a0]$/.test(text.slice(words[i + n - 1][1], words[i + n][0]))) break
      const phrase = text.slice(words[i][0], words[i + n][1]).toLowerCase().replace(/’/g, "'").replace(/‑/g, '-').replace(/\u00a0/g, ' ')
      if (kinds.has(phrase)) best = [kinds.get(phrase), n]
    }
    if (best) { found[best[0]]++; i += best[1] }
  }
  return found
}
const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`
const SHORT = 50  // words below which there is no verdict

// A text in the author's font, with the score of the whole passage above it.
let voice
function sheet(kind) {
  const box = Object.assign(document.createElement('div'), {className: 'sheet', id: 'sheet-' + kind})
  box.innerHTML = `<div class="cap"><span class="from"></span></div><div class="verdict"><span class="badge"></span></div>
    <div class="meter"><div class="track"><i></i><i></i><i></i><b></b></div><div class="zones"><span>Too Generic</span><span>In the Pocket</span><span>Overdoing It</span></div></div>
    <p class="counts"></p><textarea spellcheck="false" autocomplete="off"></textarea>`
  box.querySelector('textarea').oninput = () => judge(box)
  return box
}
function judge(box) {
  const q = s => box.querySelector(s), text = q('textarea').value
  const words = text.split(/\s+/).filter(w => /[\p{L}\p{N}]/u.test(w)).length, found = count(text, voice.kinds)
  const {low, high} = voice.usual, rate = 100 * found.anchors / Math.max(words, 1), long = words >= SHORT
  const zone = rate < low ? 0 : rate > high ? 2 : 1
  const within = [rate / low, (rate - low) / (high - low), Math.min(1, (rate - high) / high)][zone]
  q('.track b').hidden = !long
  q('.track b').style.left = Math.min(99, Math.max(1, 100 * (zone + within) / 3)) + '%'
  ;[...q('.zones').children].forEach((el, i) => { el.className = long && i === zone ? 'on' : '' })
  const match = long && zone === 1 && !found.red
  box.dataset.match = match
  q('.badge').textContent = !words ? 'Type or paste a text' : !long ? `Too short to tell: give it ${SHORT} words` : match ? `Matches ${voice.full}`
    : zone === 1 ? `In ${voice.name}’s range, with ${plural(found.red, 'AI phrase', 'AI phrases')} to rewrite` : zone === 2 ? `More ${voice.name} than ${voice.name}`
    : found.red > 2 ? 'Reads like AI' : `Doesn’t sound much like ${voice.name}`
  q('.counts').textContent = [plural(found.red, 'AI phrase', 'AI phrases'), plural(found.anchors, 'tinted phrase', 'tinted phrases'), plural(words, 'word', 'words')].join(', ')
  fit(q('textarea'))
}

// The author buttons in #names, and a sheet for every kind that a page shows: {kind: id of its place}.
function voices(places, onchoose) {
  for (const [kind, place] of Object.entries(places)) $(place).append(sheet(kind))
  const label = {message: () => 'The AI draft', skilled: () => `The same message, after the ${voice.name} skill`, excerpt: () => `${voice.full}, ${voice.work}`}
  const all = () => document.querySelectorAll('textarea').forEach(fit)
  function choose(slug) {
    voice = DATA.voices.find(v => v.slug === slug)
    voice.kinds ??= new Map([...voice.red.map(p => [p.toLowerCase(), 'red']), ...voice.anchors.map(p => [p, 'anchors'])])
    for (const button of $('names').children) button.setAttribute('aria-pressed', button.dataset.slug === slug)
    for (const kind in places) {
      const box = $('sheet-' + kind), editor = box.querySelector('textarea')
      box.querySelector('.from').textContent = label[kind]()
      editor.style.fontFamily = `${voice.name}, sans-serif`
      editor.setAttribute('aria-label', `${label[kind]()}, set in Inter ${voice.name}`)
      editor.value = kind === 'message' ? DATA.message : voice[kind]
      judge(box)
    }
    onchoose(voice)
    document.fonts.load(`20px ${voice.name}`).then(all)
  }
  for (const v of DATA.voices) {
    const button = Object.assign(document.createElement('button'), {textContent: v.full, onclick: () => { choose(v.slug); history.replaceState(null, '', '#' + v.slug) }})
    button.dataset.slug = v.slug
    $('names').append(button)
  }
  const wanted = DATA.voices.find(v => '#' + v.slug === location.hash)
  choose(wanted?.slug ?? 'twain')
  all()
  document.fonts.ready.then(() => { all(); if (location.hash) (wanted ? $('voice') : document.querySelector(location.hash))?.scrollIntoView() })
  addEventListener('resize', all)
}
