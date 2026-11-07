// Two languages, no framework. Add a language by adding a dictionary below.
import { store } from './dom.js';

const DICT = {
  tr: {
    'app.title': 'Oturum Arşivi',
    'search.ph': 'Başlık ve mesajlarda ara…  ( / )',
    'folder.all': 'Tüm klasörler ({n})',
    'count': '{a} / {b} oturum',
    'searching': ' · mesajlar aranıyor…',
    'noresult': 'Sonuç yok',
    'bucket.today': 'Bugün', 'bucket.yesterday': 'Dün', 'bucket.week': 'Son 7 gün',
    'bucket.month': 'Son 30 gün', 'bucket.older': 'Daha eski',
    'pick.title': 'Oturum seç',
    'empty.pick': 'Soldan bir oturum seç.',
    'empty.session': 'Bu oturumda gösterilecek mesaj yok.',
    'loading': 'Yükleniyor…',
    'untitled': '(başlıksız)',
    'messages': '{n} mesaj',
    'matches': '({n} eşleşme)',
    'active': 'aktif {d}',
    'dur.d': 'g', 'dur.h': 'sa', 'dur.m': 'dk', 'dur.lt1': '<1dk',
    'copy': 'Kopyala', 'copied': 'Kopyalandı',
    'more': 'Devamını göster', 'less': 'Daralt',
    'interrupted': '— yarıda kesildi —',
    'note.size': '{c} karakter, sen yazmadın',
    'comp.ph': 'Salt okunur arşiv. Devam etmek için terminalde:',
    'tip.toggle': 'Paneli gizle/göster (Ctrl/⌘+B)',
    'tip.resize': 'Sürükle: genişlik · Çift tık: sıfırla · Ctrl/⌘+B: gizle',
    'tip.lang': 'Language: English',
    'tip.refresh': 'Yenile',
    'tip.theme': 'Tema', 'theme.auto': 'sistemi izle', 'theme.light': 'açık', 'theme.dark': 'koyu',
    'src.all': 'Tüm kaynaklar',
    'set.title': 'Ayarlar', 'set.save': 'Kaydet', 'set.close': 'Kapat',
    'set.file': 'Dosya:', 'set.saved': 'Kaydedildi, hemen uygulandı.', 'set.saved.restart': 'Kaydedildi. Port ve tarayıcı ayarı bir sonraki açılışta geçerli olur.',
    'set.nochange': 'Değişiklik yok.', 'set.env': 'Ortam değişkeni bu ayarı eziyor; buradan değişmez.', 'set.default': 'Varsayılan: {d}',
    'set.group.folders': 'Klasörler', 'set.group.icons': 'Kaynak simgeleri', 'set.group.time': 'Süre', 'set.group.browser': 'Tarayıcı sürümü',
    'set.CLAUDE_FOLDERS': 'Konuşma klasörleri', 'set.CLAUDE_FOLDERS.h': 'Claude Code konuşmalarının yeri. Birden fazlaysa virgülle ayır (örn. yedek klasörü).',
    'set.BACKUP_FOLDER': 'Yedek klasörü', 'set.BACKUP_FOLDER.h': '`session-archive backup` kopyaları buraya koyar.',
    'set.APP_INDEX_FOLDER': 'Uygulama oturum listesi', 'set.APP_INDEX_FOLDER.h': 'Claude masaüstü uygulamasının oturum listesi (macOS yolu hazır).',
    'set.SHOW_APP': 'Claude Code uygulaması', 'set.SHOW_APP.h': 'Kapalıysa bu oturumlar bir sonraki eşleşen kaynak olarak görünür.',
    'set.SHOW_OBSIDIAN': 'Obsidian', 'set.SHOW_OBSIDIAN.h': 'Obsidian kasası içinde başlayan terminal oturumları.',
    'set.SHOW_TERMINAL': 'Terminal', 'set.SHOW_TERMINAL.h': 'Normal terminal oturumları.',
    'set.SHOW_VSCODE': 'VS Code', 'set.SHOW_VSCODE.h': 'VS Code eklentisi.',
    'set.SHOW_SDK': 'SDK / betikler', 'set.SHOW_SDK.h': 'Betik ve SDK oturumları.',
    'set.FOLDER_ICONS': 'Klasöre özel simge', 'set.FOLDER_ICONS.h': 'klasör=simge, virgülle ayır. Örn: ~/work=server. Simge: server, folder, globe, cloud, code, bolt ya da kendi .svg/.png dosyan.',
    'set.REFRESH_SECONDS': 'Açık sohbeti yenileme (sn)', 'set.REFRESH_SECONDS.h': 'Açık sohbet bu kadar saniyede bir kendiliğinden yenilenir (0 = kapalı). Sohbet listesi yenilenmez.',
    'set.IDLE_MINUTES': 'Boşta sayılan süre (dk)', 'set.IDLE_MINUTES.h': 'Bundan uzun aralıklar "aktif süre"ye sayılmaz.',
    'set.START_IN': 'Başlayınca nerede açılsın', 'set.START_IN.h': '`session-archive` komutu görüntüleyiciyi nerede göstersin. Uygulama penceresi için `pywebview` gerekir.',
    'set.START_IN.browser': 'Tarayıcıda', 'set.START_IN.app': 'Uygulama penceresinde',
    'set.PORT': 'Port', 'set.PORT.h': 'Tarayıcıda açılan adres: http://127.0.0.1:PORT (masaüstü uygulamasında kullanılmaz).',
    'set.OPEN_BROWSER': 'Başlayınca tarayıcıyı aç', 'set.OPEN_BROWSER.h': 'Yalnızca tarayıcı modunda geçerli.',
    'label.task_notification': 'Görev bildirimi',
    'label.peer_message': 'Başka oturum / alt ajan mesajı',
    'label.auto_continue': 'Otomatik devam',
    'label.session_summary': 'Önceki konuşmanın özeti',
    'label.shell_output': 'Kabuk çıktısı (!)',
    'label.local_command_output': 'Yerel komut çıktısı',
    'label.image_info': 'Görsel bilgisi',
    'label.skill_context': 'Skill / ek bağlam (harness ekledi)',
    'label.system_context': 'Sistem / IDE bağlamı',
  },
  en: {
    'app.title': 'Session Archive',
    'search.ph': 'Search titles and messages…  ( / )',
    'folder.all': 'All folders ({n})',
    'count': '{a} / {b} sessions',
    'searching': ' · searching messages…',
    'noresult': 'No results',
    'bucket.today': 'Today', 'bucket.yesterday': 'Yesterday', 'bucket.week': 'Last 7 days',
    'bucket.month': 'Last 30 days', 'bucket.older': 'Older',
    'pick.title': 'Select a session',
    'empty.pick': 'Pick a session on the left.',
    'empty.session': 'No messages to show in this session.',
    'loading': 'Loading…',
    'untitled': '(untitled)',
    'messages': '{n} messages',
    'matches': '({n} matches)',
    'active': 'active {d}',
    'dur.d': 'd', 'dur.h': 'h', 'dur.m': 'm', 'dur.lt1': '<1m',
    'copy': 'Copy', 'copied': 'Copied',
    'more': 'Show more', 'less': 'Show less',
    'interrupted': '— interrupted —',
    'note.size': '{c} characters, not written by you',
    'comp.ph': 'Read-only archive. To continue, run in a terminal:',
    'tip.toggle': 'Hide/show panel (Ctrl/⌘+B)',
    'tip.resize': 'Drag: width · Double-click: reset · Ctrl/⌘+B: hide',
    'tip.lang': 'Dil: Türkçe',
    'tip.refresh': 'Refresh',
    'tip.theme': 'Theme', 'theme.auto': 'follow system', 'theme.light': 'light', 'theme.dark': 'dark',
    'src.all': 'All sources',
    'set.title': 'Settings', 'set.save': 'Save', 'set.close': 'Close',
    'set.file': 'File:', 'set.saved': 'Saved and applied.', 'set.saved.restart': 'Saved. Port and browser settings apply at the next start.',
    'set.nochange': 'Nothing changed.', 'set.env': 'An environment variable overrides this setting; it cannot be changed here.', 'set.default': 'Default: {d}',
    'set.group.folders': 'Folders', 'set.group.icons': 'Source icons', 'set.group.time': 'Time', 'set.group.browser': 'Browser version',
    'set.CLAUDE_FOLDERS': 'Conversation folders', 'set.CLAUDE_FOLDERS.h': 'Where Claude Code keeps your conversations. Separate several with commas (e.g. a backup folder).',
    'set.BACKUP_FOLDER': 'Backup folder', 'set.BACKUP_FOLDER.h': '`session-archive backup` puts its copies here.',
    'set.APP_INDEX_FOLDER': 'App session list', 'set.APP_INDEX_FOLDER.h': "The Claude desktop app's session list (the macOS location is built in).",
    'set.SHOW_APP': 'Claude Code app', 'set.SHOW_APP.h': 'When off, these sessions show as the next matching source.',
    'set.SHOW_OBSIDIAN': 'Obsidian', 'set.SHOW_OBSIDIAN.h': 'Terminal sessions started inside an Obsidian vault.',
    'set.SHOW_TERMINAL': 'Terminal', 'set.SHOW_TERMINAL.h': 'Normal terminal sessions.',
    'set.SHOW_VSCODE': 'VS Code', 'set.SHOW_VSCODE.h': 'The VS Code extension.',
    'set.SHOW_SDK': 'SDK / scripts', 'set.SHOW_SDK.h': 'Script and SDK sessions.',
    'set.FOLDER_ICONS': 'Icon per folder', 'set.FOLDER_ICONS.h': 'folder=icon, separated by commas. Example: ~/work=server. Icon: server, folder, globe, cloud, code, bolt or your own .svg/.png file.',
    'set.REFRESH_SECONDS': 'Refresh open chat (seconds)', 'set.REFRESH_SECONDS.h': 'The open conversation reloads itself this often (0 = off). The session list is not refreshed.',
    'set.IDLE_MINUTES': 'Idle gap (minutes)', 'set.IDLE_MINUTES.h': 'Gaps longer than this do not count as "active time".',
    'set.START_IN': 'Where to open on start', 'set.START_IN.h': 'Where the `session-archive` command shows the viewer. The app window needs `pywebview`.',
    'set.START_IN.browser': 'In the browser', 'set.START_IN.app': 'In an app window',
    'set.PORT': 'Port', 'set.PORT.h': 'The browser address: http://127.0.0.1:PORT (not used by the desktop app).',
    'set.OPEN_BROWSER': 'Open the browser on start', 'set.OPEN_BROWSER.h': 'Browser mode only.',
    'label.task_notification': 'Task notification',
    'label.peer_message': 'Message from another session / sub-agent',
    'label.auto_continue': 'Auto-continue',
    'label.session_summary': 'Summary of the previous conversation',
    'label.shell_output': 'Shell output (!)',
    'label.local_command_output': 'Local command output',
    'label.image_info': 'Image info',
    'label.skill_context': 'Skill / extra context (added by the harness)',
    'label.system_context': 'System / IDE context',
  },
};

// ?lang=en|tr overrides for this page load only (handy for screenshots and sharing a link).
export const lang = (() => {
  const asked = new URLSearchParams(location.search).get('lang');
  if (asked && DICT[asked]) return asked;
  const saved = store.get('lang');
  if (saved && DICT[saved]) return saved;
  return (navigator.language || 'en').toLowerCase().startsWith('tr') ? 'tr' : 'en';
})();

export const locale = lang === 'tr' ? 'tr-TR' : 'en-US'; // explicit, so the date format matches the UI language

export function t(key, vars) {
  let s = (DICT[lang] && DICT[lang][key]) || DICT.en[key] || key;
  for (const k in vars || {}) s = s.split('{' + k + '}').join(vars[k]);
  return s;
}

export function toggleLang() {
  store.set('lang', lang === 'tr' ? 'en' : 'tr');
  location.reload();
}

// Translate static markup: data-i18n (text), data-i18n-ph (placeholder), data-i18n-title (tooltip).
export function applyStatic() {
  document.documentElement.lang = lang;
  document.title = t('app.title');
  for (const el of document.querySelectorAll('[data-i18n]')) el.textContent = t(el.dataset.i18n);
  for (const el of document.querySelectorAll('[data-i18n-ph]')) el.placeholder = t(el.dataset.i18nPh);
  for (const el of document.querySelectorAll('[data-i18n-title]')) el.title = t(el.dataset.i18nTitle);
}
