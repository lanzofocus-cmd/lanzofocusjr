/* Home screen and routing (#game-id). */
{
  const cats = Object.keys(CATS), room = $('#room'), home = $('#home');
  let seenN = 0;
  const battery = n => {
    const col = ['think', 'react', 'memory', 'learn', 'calm'], face = n === 0 ? ['M150 176q20-14 40 0', 4] : n < 3 ? ['M150 170h40', 2] : ['M144 164q26 34 52 0z', 0];
    return `<svg viewBox="0 0 340 380" role="img" aria-label="Battery charged ${n} out of 5">
    <ellipse cx="172" cy="350" rx="166" ry="28" fill="#1a37b5"/><ellipse cx="172" cy="352" rx="112" ry="13" fill="#122a94"/>
    <path d="M128 300v44h-26M212 300v44h26" stroke="#141a3a" stroke-width="13" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
    <g class="bob"><path d="${n > 2 ? 'M86 190Q40 170 34 112M254 190Q300 170 306 112' : 'M86 200Q50 230 54 274M254 200Q290 230 286 274'}" stroke="#141a3a" stroke-width="13" fill="none" stroke-linecap="round"/>
    <rect x="134" y="26" width="72" height="34" rx="9" fill="#ffc93c"/><path d="M178 26h19a9 9 0 0 1 9 9v25h-28z" fill="#e59c00"/>
    <rect x="80" y="50" width="180" height="262" rx="30" fill="#fff8ec"/><path d="M226 50h4a30 30 0 0 1 30 30v202a30 30 0 0 1-30 30h-4z" fill="#ead9bd"/>
    <rect x="96" y="66" width="148" height="230" rx="18" fill="#141a3a"/>
    ${col.map((c, i) => `<rect x="104" y="${252 - i * 44}" width="132" height="36" rx="9" class="${i < n && i >= seenN ? 'fill' : ''}" style="animation-delay:${(i - seenN) * .18}s" fill="${i < n ? `var(--${c})` : '#28305c'}"/>`).join('')}
    <circle cx="138" cy="134" r="19" fill="#fff"/><circle cx="202" cy="134" r="19" fill="#fff"/><g class="pup"><circle cx="140" cy="${134 + face[1]}" r="9" fill="#141a3a"/><circle cx="200" cy="${134 + face[1]}" r="9" fill="#141a3a"/></g><g class="lid" fill="#28305c"><rect x="117" y="113" width="42" height="42"/><rect x="181" y="113" width="42" height="42"/></g>
    ${n === 0 ? '<path d="M117 116h42v16h-42zM181 116h42v16h-42z" fill="#28305c"/>' : ''}
    <path d="${face[0]}" fill="${n > 2 ? '#ff6a4d' : 'none'}" stroke="#fff" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/></g></svg>`;
  };
  const streak = () => { let n = 0; const d = new Date(); if (!S.days[dayKey(d)]) d.setDate(d.getDate() - 1); while (S.days[dayKey(d)]) { n++; d.setDate(d.getDate() - 1); } return n; };
  function drawHome() {
    const n = cats.filter(c => filled(c)).length, t = todays(), nx = t.find(g => !filled(g.cat)), st = streak();
    $('#bat').innerHTML = battery(n); if (n > seenN) { anim($('.bob', $('#bat')), [{ transform: 'none' }, { transform: 'translateY(-26px)' }, { transform: 'none' }, { transform: 'translateY(-9px)' }, { transform: 'none' }], 700, 'ease-out', { delay: 250 }); if (n === 5 && seenN) setTimeout(confetti, 500); } seenN = n;
    $('#status').textContent = (n === 5 ? 'Fully charged for today.' : n ? `${5 - n} more to a full charge.` : 'Play one from each shelf to charge up today.') + (st > 1 ? ` ${st} days in a row.` : '');
    $('#picks').innerHTML = t.map(g => { const d = filled(g.cat); return `<li><button data-g="${g.id}" class="${d ? 'done' : ''}" style="--c:var(--${g.cat})">${art(g.id)}<span>${g.name}</span>${d ? 'Charged' : CATS[g.cat][0]}</button></li>`; }).join('');
    $('#go').textContent = nx ? 'Play ' + nx.name : 'Keep playing'; $('#go').dataset.g = (nx || pick(GAMES)).id;
    $('#mute').textContent = S.set.mute ? 'Sound off' : 'Sound on';
    $('#shelves').innerHTML = cats.map(c => `<section class="shelf s-${c}" style="--c:var(--${c})"><div><h2>${CATS[c][0]}</h2><p>${CATS[c][1]}</p><div class="row">${GAMES.filter(g => g.cat === c).map(g => {
      const m = g.modes ? g.modes.map(m => [m, bestOf(g, m)]).filter(a => a[1] != null).pop() : [null, bestOf(g)], v = m && m[1];
      return `<button class="box" data-g="${g.id}">${art(g.id)}<b>${g.name}</b><small>${v != null ? (g.wins ? v + (v === 1 ? ' win' : ' wins') : 'Best ' + show(g, v)) + (m[0] ? ', ' + m[0].toLowerCase() : '') : g.tag}</small></button>`; }).join('')}</div></div></section>`).join('');
    const all = Object.values(S.days), plays = all.reduce((a, d) => a + Object.values(d).reduce((x, y) => x + y, 0), 0);
    $('#stats').innerHTML = [['Day streak', st], ['Days played', all.length], ['Rounds played', plays], ['Games tried', new Set(all.flatMap(d => Object.keys(d))).size + ' of ' + GAMES.length], ['Full charges', Object.keys(S.days).filter(d => cats.every(c => filled(c, d))).length]].map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join('');
  }
  /* the battery watches your finger, blinks, and answers when poked */
  const bat = $('#bat'), SAY = ['Hey, that tickles.', 'Pick a game, any game.', 'Snake? I love snake.', 'Water break?', 'You’ve got this.', 'One more round?', 'Sit up straight. Me too.']; let sayT;
  addEventListener('pointermove', e => { if (home.hidden || calmMotion) return; const r = bat.getBoundingClientRect(), dx = e.clientX - r.left - r.width / 2, dy = e.clientY - r.top - r.height * .35, d = Math.hypot(dx, dy) || 1, k = Math.min(7, d / 30); bat.querySelectorAll('.pup').forEach(p => p.style.transform = `translate(${dx / d * k}px,${dy / d * k}px)`); }, { passive: true });
  bat.onclick = () => { beep(330 + rnd(300), .12); anim($('.bob', bat), [{ transform: 'none' }, { transform: 'scale(1.06,.9) translateY(12px)' }, { transform: 'scale(.95,1.08) translateY(-30px)' }, { transform: 'none' }], 520); $('.bubble')?.remove(); const b = el('p', 'bubble'); b.textContent = pick(SAY); bat.append(b); pop(b, 260); clearTimeout(sayT); sayT = setTimeout(() => b.remove(), 2400); };
  let y = 0, from = null;
  function route() {
    const g = GAMES.find(g => g.id === location.hash.slice(1));
    if (g) { if (!home.hidden) y = scrollY; home.hidden = true; room.hidden = false; scrollTo(0, 0); run(g); }
    else { stop(); room.hidden = true; home.hidden = false; drawHome(); scrollTo(0, y); }
  }
  home.addEventListener('click', e => { const b = e.target.closest('[data-g]'); if (b) { from = $('svg', b); location.hash = b.dataset.g; } });
  $('#rand').onclick = () => location.hash = pick(GAMES).id;
  $('#mute').onclick = () => { S.set.mute = !S.set.mute; save(); drawHome(); tap(); };
  $('#back').onclick = () => location.hash = '';
  $('#again').onclick = () => { const g = live?.g || GAMES.find(g => g.id === location.hash.slice(1)); store.set('game-' + g.id, null); run(g); };
  /* the cover you tap grows into the game */
  addEventListener('hashchange', () => { const f = from; from = null; if (!f || calmMotion || !document.startViewTransition) return route(); f.style.viewTransitionName = 'cover'; const s = $('#stage'); document.startViewTransition(() => { f.style.viewTransitionName = ''; route(); s.style.viewTransitionName = 'cover'; }).finished.finally(() => s.style.viewTransitionName = ''); }); onSync = () => { if (!home.hidden) drawHome(); };
  route();
}
