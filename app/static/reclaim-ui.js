document.addEventListener('DOMContentLoaded', () => {
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const el = (tag, cls) => Object.assign(document.createElement(tag), { className: cls || '' });
  const path = location.pathname;

  // Avatar circle in the top bar (the element showing your initials)
  const badge = $$('nav *, header *').find(e => !e.children.length && /^[A-Z]{1,3}$/.test(e.textContent.trim()) && e.textContent.trim() !== 'AI');
  const key = 'reclaim-avatar-' + (badge ? badge.textContent.trim() : 'me');

  const faces = [['🦊','#ffd8a8'],['🐼','#c3fae8'],['🦉','#d0bfff'],['🐯','#ffec99'],['🐨','#a5d8ff'],['🐸','#b2f2bb'],
                 ['🦁','#ffc9c9'],['🐧','#bac8ff'],['🐙','#fcc2d7'],['🦄','#eebefa'],['🚀','#99e9f2'],['🎧','#ffd43b']];
  const src = ([face, bg]) => 'data:image/svg+xml,' + encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><circle cx="50" cy="50" r="50" fill="${bg}"/><text x="50" y="69" font-size="54" text-anchor="middle">${face}</text></svg>`);

  let chosen = null;
  try { chosen = localStorage.getItem(key); } catch {}
  const initials = badge ? badge.textContent.trim() : '';
  // value: null (initials), a number (built-in avatar) or an uploaded photo
  const showAvatar = v => {
    if (!badge) return;
    const url = v && v.startsWith('data:image/') ? v : v !== null && faces[v] ? src(faces[v]) : null;
    if (!url) { badge.classList.remove('rc-pfp'); badge.textContent = initials; return; }
    const img = el('img'); img.src = url; img.alt = 'Your avatar';
    badge.classList.add('rc-pfp');
    badge.replaceChildren(img);
  };
  showAvatar(chosen);

  // Login and verify pages: fill the screen and show messages at the bottom
  const tagline = $$('body *').find(e => !e.children.length && e.textContent.includes('Connecting what is lost'));
  if (tagline) {
    document.body.classList.add('rc-auth');
    $$('body *').filter(e => !e.children.length && !e.closest('script') && /logged out|mail server|your code/i.test(e.textContent)).forEach(note => {
      const loggedOut = /logged out/i.test(note.textContent);
      if (loggedOut) note.textContent = 'You have been logged out successfully.';
      const box = note.parentElement;
      note.className = 'rc-toast';
      note.removeAttribute('style');
      document.body.append(note);
      if (box !== document.body && !box.children.length && !box.textContent.trim()) box.remove();
      // The verification code stays on screen so you can type it
      if (loggedOut) setTimeout(() => note.remove(), 4000);
    });
    let screen = tagline;
    while (screen !== document.body && !screen.querySelector('input:not([type=hidden])')) screen = screen.parentElement;
    if (screen !== document.body) screen.classList.add('rc-full');
  }

  // Turn the box around each heading into a card
  const cardOf = h => h.closest('a, section, article, [class*=card]') || h.parentElement;

  if (path === '/dashboard') $$('h3').forEach(h => cardOf(h).classList.add('rc-card', 'rc-tile'));

  if (path === '/profile') {
    $$('h2, h3').forEach(h => cardOf(h).classList.add('rc-card'));
    // Stack each label above its input
    $$('label').forEach(label => {
      const next = label.nextElementSibling;
      const wrap = el('div', 'rc-field');
      if (label.querySelector('input')) label.classList.add('rc-field');
      else if (next && next.matches('input')) { label.before(wrap); wrap.append(label, next); }
    });

    const picker = el('div', 'rc-card rc-picker');
    picker.innerHTML = '<h2>Choose your avatar</h2><div class="rc-avatars"></div>';
    const choose = (value, button) => {
      try {
        if (value === null) localStorage.removeItem(key);
        else localStorage.setItem(key, value);
      } catch { alert('This browser could not save your picture.'); }
      $$('.rc-avatars button', picker).forEach(x => x.setAttribute('aria-pressed', x === button));
      showAvatar(value);
    };
    faces.forEach((f, i) => {
      const b = el('button'); b.type = 'button';
      b.setAttribute('aria-label', 'Avatar ' + f[0]);
      b.setAttribute('aria-pressed', String(i) === chosen);
      const img = el('img'); img.src = src(f); img.alt = ''; b.append(img);
      b.onclick = () => choose(String(i), b);
      picker.lastElementChild.append(b);
    });
    const actions = el('div', 'rc-chips');
    const upload = el('button'); upload.type = 'button'; upload.textContent = 'Upload photo';
    const remove = el('button'); remove.type = 'button'; remove.textContent = 'Remove picture';
    const file = el('input'); file.type = 'file'; file.accept = 'image/*'; file.hidden = true;
    upload.onclick = () => file.click();
    remove.onclick = () => choose(null);
    file.onchange = () => {
      if (!file.files[0]) return;
      const url = URL.createObjectURL(file.files[0]);
      const photo = new Image();
      photo.onload = () => {
        // Crop to a centred square and shrink, so it fits in browser storage
        const side = Math.min(photo.width, photo.height);
        const c = el('canvas'); c.width = c.height = 200;
        c.getContext('2d').drawImage(photo, (photo.width - side) / 2, (photo.height - side) / 2, side, side, 0, 0, 200, 200);
        URL.revokeObjectURL(url);
        choose(c.toDataURL('image/jpeg', 0.85));
        file.value = '';
      };
      photo.onerror = () => { URL.revokeObjectURL(url); alert('Please choose a JPG or PNG image.'); };
      photo.src = url;
    };
    actions.append(upload, remove, file);
    picker.append(actions);
    const details = $$('h2, h3').find(h => h.textContent.trim() === 'Your details');
    if (details) cardOf(details).before(picker);
  }

  // Report form: tappable category chips instead of a dropdown
  if (path === '/classify') {
    $$('h2, h3').forEach(h => cardOf(h).classList.add('rc-card'));
    const select = document.querySelector('select');
    if (!select) return;
    const chips = el('div', 'rc-chips');
    [...select.options].filter(o => o.value).forEach(o => {
      const b = el('button'); b.type = 'button'; b.textContent = o.text;
      b.setAttribute('aria-pressed', o.selected);
      b.onclick = () => {
        select.value = o.value;
        select.dispatchEvent(new Event('change', { bubbles: true }));
        $$('button', chips).forEach(x => x.setAttribute('aria-pressed', x === b));
      };
      chips.append(b);
    });
    if (chips.children.length) {
      select.after(chips);
      // Keep the select for form validation, but out of sight
      select.style.cssText = 'position:absolute;opacity:0;pointer-events:none;width:1px;height:1px';
    }
  }
});

document.addEventListener('DOMContentLoaded', () => {
  const make = (tag, text) => Object.assign(document.createElement(tag), { type: 'button', className: 'rc-link', textContent: text });

  // Login: no role question for normal users (the default "Owner / Finder" is still sent)
  document.querySelectorAll('form').forEach(form => {
    const role = [...form.querySelectorAll('select')].find(s => [...s.options].some(o => /owner/i.test(o.text)));
    if (!role || role.options.length < 2 || !/forgot password/i.test(form.textContent)) return;
    const label = (role.labels && role.labels[0]) || role.previousElementSibling;
    const parts = [role, label].filter(Boolean);
    parts.forEach(e => e.style.display = 'none');
    const staff = make('button', 'Staff login');
    staff.onclick = () => { parts.forEach(e => e.style.display = ''); staff.remove(); };
    role.after(staff);
  });

  // Found-item form: suggest a category from the description (keyword matching)
  const box = document.querySelector('textarea'), select = document.querySelector('select');
  if (location.pathname !== '/classify' || !box || !select) return;
  const groups = [
    [/electronic|phone|gadget|device/i, /phone|mobile|laptop|charger|earphone|earbud|headphone|calculator|watch|usb|pendrive|tablet/i],
    [/document|card|\bid\b/i, /\bid\b|card|licen[cs]e|passport|certificate|citizenship/i],
    [/bag|luggage/i, /bag|backpack|pouch|suitcase/i],
    [/wallet|purse|money/i, /wallet|purse|cash|money/i],
    [/key/i, /\bkeys?\b|keychain/i],
    [/cloth|apparel/i, /jacket|hoodie|sweater|shirt|cap|scarf|shoe/i],
    [/book|station/i, /book|notebook|\bpen\b|diary/i],
    [/access|jewel/i, /ring|necklace|glasses|spectacles|bracelet|umbrella/i]
  ];
  const hint = make('button', '');
  hint.hidden = true;
  box.after(hint);
  box.addEventListener('input', () => {
    let match;
    for (const [category, words] of groups) {
      if (!words.test(box.value)) continue;
      match = [...select.options].find(o => o.value && category.test(o.text));
      if (match) break;
    }
    hint.hidden = !match;
    if (!match) return;
    hint.textContent = 'Suggested category: ' + match.text + ' (tap to use)';
    hint.onclick = () => {
      const chip = [...document.querySelectorAll('.rc-chips button')].find(b => b.textContent === match.text);
      if (chip) chip.click(); else select.value = match.value;
    };
  });
});