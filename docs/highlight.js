// Colours the commands and code in every <pre data-lang>. Never red or teal: those are for what the fonts mark.
const SYNTAX = {
  sh: [['note', /(?<=^|\s)#.*/], ['text', /"[^"\n]*"|'[^'\n]*'/], ['tool', /(?<=^|\n)(?:\.\/bloodtype|git|cd|cp)\b/], ['verb', /(?<=bloodtype )(?:setup|patch|lint|eval)\b/],
    ['flag', /(?<=\s)-{1,2}[a-z][\w-]*/], ['path', /(?<=\s)(?:https?:\/\/|~\/)?[\w.-]*(?:\/[\w.-]*)+|(?<=\s)[\w-]+\.(?:ttf|txt|md)\b/], ['note', /\\(?=\n)/]],
  json: [['flag', /"[^"\n]*"(?=\s*:)/], ['text', /"[^"\n]*"/]],
  python: [['note', /#.*/], ['text', /"[^"\n]*"/], ['verb', /\b(?:def|return)\b/], ['tool', /\b(?:Style|Pattern|Word|Symbol|Preset|tuple)\b/], ['flag', /\b\w+(?==)/], ['path', /\b[A-Z]{4,}\b/]],
  css: [['flag', /[\w-]+(?=:)/], ['text', /"[^"\n]*"/], ['verb', /![a-z]+/]],
  list: [['note', /^#.*/m]],
}
for (const block of document.querySelectorAll('[data-lang]')) {
  const rules = SYNTAX[block.dataset.lang], code = block.textContent, parts = []
  let at = 0
  for (const match of code.matchAll(new RegExp(rules.map(([, rule]) => `(${rule.source})`).join('|'), 'gm'))) {
    const kind = rules[match.slice(1).findIndex(group => group !== undefined)][0]
    parts.push(code.slice(at, match.index), Object.assign(document.createElement('span'), {className: 'hl-' + kind, textContent: match[0]}))
    at = match.index + match[0].length
  }
  block.replaceChildren(...parts, code.slice(at))
}
