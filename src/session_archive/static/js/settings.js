// Settings dialog: the form is built from what /api/settings returns, so a new setting needs no code here.
import { $, esc } from './dom.js';
import { t } from './i18n.js';

const GROUPS = ['folders', 'icons', 'time', 'browser'];
let form = null;   // last response of GET /api/settings
let dirty = {};    // key -> new text, only for fields the person changed

function field(f) {
  const id = 'f-' + f.key;
  const name = esc(t('set.' + f.key)), help = esc(t('set.' + f.key + '.h'));
  const note = f.env ? `<small class="env">${esc(t('set.env'))}</small>` : '';
  const dis = f.env ? ' disabled' : '';
  if (f.kind === 'switch') {
    const on = (f.value || f.default).toLowerCase() === 'on';
    return `<label class="sf row"><input type="checkbox" id="${id}" data-key="${f.key}"${on ? ' checked' : ''}${dis}>` +
      `<div><span>${name}</span><small>${help}</small>${note}</div></label>`;
  }
  if (f.kind === 'choice') {
    const cur = f.value || f.default;
    const opts = f.options.map((o) => `<option value="${esc(o)}"${o === cur ? ' selected' : ''}>${esc(t('set.' + f.key + '.' + o))}</option>`).join('');
    return `<label class="sf"><span>${name}</span><small>${help}</small>${note}<select id="${id}" data-key="${f.key}"${dis}>${opts}</select></label>`;
  }
  const type = f.kind === 'number' ? 'number' : 'text';
  const hint = esc(t('set.default', { d: f.default || '—' }));
  return `<label class="sf"><span>${name}</span><small>${help}</small>${note}` +
    `<input type="${type}" id="${id}" data-key="${f.key}" value="${esc(f.value)}" placeholder="${hint}" autocomplete="off" spellcheck="false"${dis}></label>`;
}

function render() {
  $('#sbody').innerHTML = GROUPS.map((g) => {
    const items = form.fields.filter((f) => f.group === g);
    return items.length ? `<h3>${esc(t('set.group.' + g))}</h3>` + items.map(field).join('') : '';
  }).join('');
  $('#spath').textContent = form.path;
  say('', '');
  dirty = {};
}

function say(text, kind) {
  const el = $('#smsg');
  el.textContent = text;
  el.className = kind;
}

async function open() {
  try {
    form = await (await fetch('/api/settings')).json();
  } catch (e) { return; }
  render();
  $('#settings').showModal();
}

async function save(onApplied) {
  if (!Object.keys(dirty).length) return say(t('set.nochange'), '');
  const res = await fetch('/api/settings', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(dirty),
  });
  const data = await res.json();
  if (!res.ok) return say(data.error || res.statusText, 'err');
  form = data.form;
  render();
  say(t(data.restart ? 'set.saved.restart' : 'set.saved'), 'ok');
  onApplied();
}

// onApplied: reload the session list and icons, since folders or icons may have changed.
export function initSettings(onApplied) {
  $('#cfg').hidden = false;
  $('#cfg').onclick = open;
  $('#sform').onsubmit = (e) => { e.preventDefault(); save(onApplied); };
  $('#sclose').onclick = () => $('#settings').close();
  $('#sbody').addEventListener('input', (e) => {
    const el = e.target, key = el.dataset.key;
    if (!key) return;
    dirty[key] = el.type === 'checkbox' ? (el.checked ? 'on' : 'off') : el.value;
    say('', '');
  });
}
