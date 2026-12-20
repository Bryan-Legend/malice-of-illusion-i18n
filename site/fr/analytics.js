(() => {
  'use strict';
  const script = document.currentScript;
  const measurementId = 'G-QWF58G29BF';
  const site = script?.dataset.analyticsSite || 'homepage';
  const group = script?.dataset.contentGroup || 'Main site';
  const allowedHosts = new Set((script?.dataset.productionHosts || '').split(','));
  const sharedDomain = 'ibarayugi.com';
  const preferenceKey = 'ibarayugi-homepage-analytics-disabled';
  const preferenceCookie = 'ibarayugi_analytics_disabled';
  const disableKey = `ga-disable-${measurementId}`;
  const browserOptOut = navigator.globalPrivacyControl === true || navigator.doNotTrack === '1';
  const isSharedDomain = location.hostname === sharedDomain || location.hostname.endsWith(`.${sharedDomain}`);
  const cookiePreference = () => document.cookie.split(';').map(value => value.trim())
    .find(value => value.startsWith(`${preferenceCookie}=`))?.split('=')[1];
  const isDisabled = () => {
    if (browserOptOut) return true;
    const shared = cookiePreference();
    if (shared === '1' || shared === '0') return shared === '1';
    try { return localStorage.getItem(preferenceKey) === '1'; }
    catch { return true; }
  };
  const syncPreference = () => { window[disableKey] = isDisabled(); };
  syncPreference();
  window.addEventListener('storage', syncPreference);
  window.addEventListener('focus', syncPreference);
  document.addEventListener('visibilitychange', syncPreference);

  // Settings are readable without sending any analytics from the settings page.
  if (script?.dataset.analyticsMode === 'settings') {
    const status = document.querySelector('#analytics-status');
    const updateStatus = () => {
      status.textContent = isDisabled()
        ? 'La mesure d’audience est désactivée dans ce navigateur.'
        : 'La mesure d’audience est activée dans ce navigateur.';
    };
    document.querySelectorAll('[data-analytics-preference]').forEach(button => {
      button.addEventListener('click', () => {
        const value = button.dataset.analyticsPreference;
        if (!['0', '1'].includes(value)) return;
        try {
          localStorage.setItem(preferenceKey, value);
          document.cookie = `${preferenceCookie}=${value}; Max-Age=31536000; Path=/; SameSite=Lax${location.protocol === 'https:' ? '; Secure' : ''}${isSharedDomain ? `; Domain=${sharedDomain}` : ''}`;
          syncPreference();
          updateStatus();
          if (browserOptOut && value === '0') {
            status.textContent = 'La mesure d’audience reste désactivée, car l’option « Ne pas me pister » est activée dans ce navigateur.';
          }
        } catch {
          status.textContent = 'Impossible d’enregistrer le réglage. Vérifiez les paramètres de cookies et de données de site de ce navigateur.';
        }
      });
    });
    updateStatus();
    return;
  }

  // Local previews, review documents and opt-out browsers never load the Google tag.
  if (!allowedHosts.has(location.hostname) || window[disableKey]) return;
  if (window.__ibarayugiAnalyticsInstalled) return;
  window.__ibarayugiAnalyticsInstalled = true;

  window.dataLayer = window.dataLayer || [];
  window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
  window.gtag('js', new Date());
  window.gtag('config', measurementId, {
    content_group: group,
    allow_google_signals: false,
    allow_ad_personalization_signals: false,
    cookie_domain: isSharedDomain ? sharedDomain : location.hostname,
    cookie_prefix: 'ibarayugi',
    cookie_flags: 'SameSite=Lax;Secure',
  });

  const tag = document.createElement('script');
  tag.async = true;
  tag.src = `https://www.googletagmanager.com/gtag/js?id=${measurementId}`;
  tag.addEventListener('load', () => { tag.dataset.loadStatus = 'loaded'; });
  tag.addEventListener('error', () => { tag.dataset.loadStatus = 'error'; });
  document.head.append(tag);

  const track = (name, values) => {
    syncPreference();
    if (!window[disableKey]) window.gtag('event', name, { content_group: group, ...values });
  };
  const safeLocation = url => `${url.origin}${url.pathname}`;

  document.addEventListener('click', event => {
    if (!(event.target instanceof Element)) return;
    const opener = event.target.closest('[data-open]');
    if (opener) {
      const note = document.getElementById(`${opener.dataset.open}-window`);
      if (note && !note.hidden) track('note_open', { note_name: opener.dataset.open });
      return;
    }
    const work = event.target.closest('[data-work]');
    if (work?.dataset.work) {
      track('select_content', { content_type: 'portfolio_work', item_id: work.dataset.work });
    }
    const link = event.target.closest('a[href]');
    if (!link) return;
    const url = new URL(link.href, location.href);
    if (!['https:', 'http:'].includes(url.protocol)) return;
    if (url.origin !== location.origin) {
      track('site_link_click', {
        link_domain: url.hostname,
        link_url: safeLocation(url),
        link_text: link.textContent.trim().replace(/\s+/g, ' ').slice(0, 100),
        note_name: link.closest('[data-window]')?.dataset.window || 'navigation',
      });
    }
    // A launch records the work, never a player's inputs, votes or chosen answers.
    if (site === 'free-index' && link.matches('.work-start')) {
      track('game_start', { content_type: 'free_mystery', item_id: link.closest('[data-work-id]')?.dataset.workId || url.hostname });
    } else if (site.startsWith('game-') && url.origin === location.origin && /Commencer la partie/.test(link.textContent)) {
      track('game_start', { content_type: 'free_mystery', item_id: site });
    }
  });

  // Hash-based readers change documents without a page load. Use a distinct
  // event instead of a second page_view, which would duplicate GA history views.
  const readerScreen = () => {
    if (site === 'game-ayatsuri') {
      const screen = location.hash.match(/^#\/(prologue|rules|investigation|finale|truth|ending|commentary|character)(?:\/|$)/)?.[1];
      return screen || null;
    }
    if (site === 'game-hajiowa') {
      return location.hash.match(/^#(story|rules|characters|mascots|shared|ending|solution)(?:\/|$)/)?.[1] || null;
    }
    if (site === 'game-malice' && /^#\/read\/[a-z0-9_-]+(?:\/\d+)?$/i.test(location.hash)) return 'play_material';
    return null;
  };
  const trackReader = () => {
    const screen = readerScreen();
    if (screen) track('story_screen_view', { screen_name: screen, item_id: site });
  };
  if (site.startsWith('game-')) {
    window.addEventListener('hashchange', trackReader);
    trackReader();
  }
})();
