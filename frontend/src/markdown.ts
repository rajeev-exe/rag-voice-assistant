// Small safe Markdown renderer. Every untrusted fragment becomes a text node.
export function markdown(target: HTMLElement, text: string) {
  target.replaceChildren();
  const inline = (parent: HTMLElement, body: string) => {
    body.split(/(\*\*[^*]+\*\*|`[^`]+`|\[S\d+\])/g).forEach(part => {
      if (/^\[S\d+\]$/.test(part)) {
        const b = document.createElement('button'); b.className = 'chip'; b.textContent = part;
        b.setAttribute('aria-label', `Inspect source ${part}`);
        b.onclick = () => window.dispatchEvent(new CustomEvent('rag:source', { detail: Number(part.match(/\d+/)![0]) - 1 })); parent.append(b);
      } else if (part.startsWith('**') && part.endsWith('**')) { const b = document.createElement('strong'); b.textContent = part.slice(2, -2); parent.append(b); }
      else if (part.startsWith('`') && part.endsWith('`')) { const c = document.createElement('code'); c.textContent = part.slice(1, -1); parent.append(c); }
      else parent.append(document.createTextNode(part));
    });
  };
  const lines = text.split('\n');
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i]; if (!line.trim()) continue;
    if (line.startsWith('```')) {
      const pre = document.createElement('pre'), code = document.createElement('code'); const body = [];
      while (++i < lines.length && !lines[i].startsWith('```')) body.push(lines[i]); code.textContent = body.join('\n'); pre.append(code); target.append(pre); continue;
    }
    if (line.includes('|') && i + 1 < lines.length && /^\s*\|?\s*:?-{3}/.test(lines[i + 1])) {
      const wrap = document.createElement('div'); wrap.className = 'table-scroll'; const table = document.createElement('table');
      let head = true;
      for (; i < lines.length && lines[i].includes('|'); i++) {
        if (/^[\s|:-]+$/.test(lines[i])) continue;
        const row = document.createElement('tr'); lines[i].replace(/^\s*\||\|\s*$/g, '').split('|').forEach(cell => { const el = document.createElement(head ? 'th' : 'td'); inline(el, cell.trim()); row.append(el); }); table.append(row); head = false;
      }
      i--; wrap.append(table); target.append(wrap); continue;
    }
    const bullet = /^\s*(?:[-*]|\d+[.)])\s+/.test(line), heading = /^(#{1,4})\s/.test(line);
    const row = document.createElement(heading ? 'h3' : 'p');
    if (bullet) row.className = 'answer-bullet'; inline(row, line.replace(/^\s*(?:[-*]|\d+[.)]|#{1,4})\s+/, '')); target.append(row);
  }
}
