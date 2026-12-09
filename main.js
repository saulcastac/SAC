// SAC Technology Studio — progressive enhancement without dependencies.
document.documentElement.classList.add('js');
const menuToggle = document.querySelector('.menu-toggle');
const nav = document.querySelector('.nav');
if (menuToggle && nav) {
  const closeMenu = () => {
    nav.classList.remove('nav-open');
    menuToggle.setAttribute('aria-expanded', 'false');
    menuToggle.setAttribute('aria-label', 'Abrir menú');
  };
  menuToggle.addEventListener('click', () => {
    const open = nav.classList.toggle('nav-open');
    menuToggle.setAttribute('aria-expanded', String(open));
    menuToggle.setAttribute('aria-label', open ? 'Cerrar menú' : 'Abrir menú');
  });
  nav.querySelectorAll('a').forEach(link => link.addEventListener('click', closeMenu));
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && nav.classList.contains('nav-open')) {
      closeMenu();
      menuToggle.focus();
    }
  });
  window.addEventListener('resize', () => { if (window.innerWidth > 760) closeMenu(); });
}

const tabs = [...document.querySelectorAll('.process-tab')];
const panels = [...document.querySelectorAll('.process-panel')];
const progressBar = document.querySelector('.progress-bar');
if (tabs.length && tabs.length === panels.length && progressBar) {
  const activateStep = (index, focus = false) => {
    tabs.forEach((tab, i) => {
      const selected = i === index;
      tab.classList.toggle('active', selected);
      tab.setAttribute('aria-selected', String(selected));
      tab.tabIndex = selected ? 0 : -1;
      if (selected && focus) tab.focus();
    });
    panels.forEach((panel, i) => { panel.hidden = i !== index; });
    progressBar.style.width = `${((index + 1) / tabs.length) * 100}%`;
  };
  tabs.forEach((tab, index) => {
    tab.addEventListener('click', () => activateStep(index));
    tab.addEventListener('keydown', event => {
      let next;
      if (event.key === 'ArrowRight' || event.key === 'ArrowDown') next = (index + 1) % tabs.length;
      if (event.key === 'ArrowLeft' || event.key === 'ArrowUp') next = (index - 1 + tabs.length) % tabs.length;
      if (event.key === 'Home') next = 0;
      if (event.key === 'End') next = tabs.length - 1;
      if (next !== undefined) { event.preventDefault(); activateStep(next, true); }
    });
  });
}

// Read campaign data only from the current URL; no cookies or persistent attribution.
const utmKeys = ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term'];
const campaign = new URLSearchParams(window.location.search);
const form = document.getElementById('contact-form');
const status = document.getElementById('form-status');
if (form) {
  utmKeys.forEach(key => {
    const input = form.elements.namedItem(key);
    if (input) input.value = (campaign.get(key) || '').slice(0, 200);
  });
  // Forms marked data-ajax send in the background to FormSubmit's AJAX endpoint (no redirect, no
  // CAPTCHA page). FormSubmit can take 10–15 s to answer, so the thank-you shows at once and the
  // request keeps going (keepalive: it finishes even if the visitor closes the tab). If it fails while
  // the visitor is still here, the form comes back with a message and the next try uses the native POST.
  // Other forms keep the native POST, validation and CAPTCHA.
  let ajax = form.dataset.ajax;
  let sending = false;
  form.addEventListener('submit', event => {
    const service = form.dataset.service || 'inicio';
    window.SACAnalytics?.markSubmission(service);
    if (!ajax || !window.fetch || !window.FormData) {
      if (status) status.textContent = 'Continuando a la verificación segura de FormSubmit…';
      return;
    }
    event.preventDefault();
    if (sending) return;
    sending = true;
    const body = new FormData(form);
    const box = document.createElement('div');
    box.className = 'form-success';
    box.setAttribute('role', 'status');
    box.tabIndex = -1;
    box.textContent = form.dataset.success || 'Gracias. Te contactaremos muy pronto.';
    form.hidden = true;
    form.after(box);
    box.focus();
    const honey = form.elements.namedItem('_honey');
    if (honey && honey.value) return; // Bots get a fake success and nothing is sent.
    // Lead counts now (not after FormSubmit answers) so the pixel fires even if the visitor leaves.
    window.SACAnalytics?.markCompleted?.(service);
    const failed = () => {
      sending = false;
      ajax = null; // next submit goes through FormSubmit's own page
      box.remove();
      form.hidden = false;
      if (status) status.textContent = 'No pudimos enviar tus datos. Toca de nuevo «Quiero mi demo» o escríbenos por WhatsApp.';
    };
    fetch(ajax, { method: 'POST', body, headers: { Accept: 'application/json' }, keepalive: true })
      .then(response => response.ok ? response.json() : Promise.reject(response.status))
      .then(data => { if (String(data.success) !== 'true') failed(); })
      .catch(failed);
  });
  window.addEventListener('pageshow', () => {
    if (status && !ajax) status.textContent = 'Al continuar, FormSubmit verificará el envío para protegernos del spam.';
  });
}
// Preserve explicit campaign parameters when a visitor explores another service.
document.querySelectorAll('a[href]').forEach(link => {
  const url = new URL(link.href, window.location.href);
  if (url.origin !== window.location.origin || !(url.pathname.startsWith('/servicios/') || url.pathname === '/direccion-ia' || url.pathname.startsWith('/diagnostico'))) return;
  utmKeys.forEach(key => {
    if (campaign.has(key)) url.searchParams.set(key, campaign.get(key).slice(0, 200));
  });
  link.href = url.href;
});
const year = document.getElementById('year');
if (year) year.textContent = new Date().getFullYear();
// Acompañamiento en IA: barra fija de WhatsApp en el teléfono. Aparece al pasar el hero
// y se oculta cuando el contacto está en pantalla (ahí ya hay un botón).
const sticky = document.querySelector('[data-acm-sticky]');
const stickyHero = document.getElementById('acm-hero');
const stickyContact = document.getElementById('contacto');
if (sticky && stickyHero && stickyContact && 'IntersectionObserver' in window) {
  sticky.hidden = false;
  document.body.classList.add('has-sticky');
  const seen = { hero: true, contact: false };
  const stickyObserver = new IntersectionObserver(entries => {
    entries.forEach(entry => { seen[entry.target === stickyHero ? 'hero' : 'contact'] = entry.isIntersecting; });
    const show = !seen.hero && !seen.contact;
    sticky.classList.toggle('is-visible', show);
    sticky.setAttribute('aria-hidden', String(!show));
    sticky.querySelectorAll('a').forEach(link => link.setAttribute('tabindex', show ? '0' : '-1'));
  });
  stickyObserver.observe(stickyHero);
  stickyObserver.observe(stickyContact);
}
