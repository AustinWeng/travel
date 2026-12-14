// 已下載的單一 HTML 即可選日與看圖。導航沿用每日行程的 Google Maps 連結。
(function () {
  const map = document.getElementById('geomap');
  const all = selector => Array.from(map.querySelectorAll(selector));
  const state = {day:'0', lake:'a', lunch:'water', resort:'ski', pass:'a', city:'b4', view:'road', back:'b'};
  const choices = all('[data-pick]');
  const layers = all('[data-when]');
  const lines = all('[data-line]');
  const labels = all('[data-point]');
  const panels = all('[data-card]');
  const announcement = map.querySelector('[role="status"]');
  const active = token => token.split(' ').some(value => visible.has(value));
  let visible;

  // 三個視野共用同一份區域圖；同步平移地名與北海道小圖的方框。
  const region = map.querySelector('.gm-map-region');
  const locator = region.querySelector('rect');
  const [left, top, width, height] = locator.dataset.box.split(',').map(Number);
  function zoom(day) {
    const [x,y,w] = {1:[57,104,335],5:[218,48,210]}[day] || [0,0,460];
    const scale = w / 460;
    region.querySelector('.gm-map').setAttribute('viewBox', [x,y,w,390*scale].join(' '));
    region.querySelectorAll('[data-xy]').forEach(el => {
      const [east,south] = el.dataset.xy.split(',').map(Number);
      el.style.left = (east-x) / w * 100 + '%';
      el.style.top = (south-y) / (390*scale) * 100 + '%';
    });
    locator.setAttribute('x', left + width*x/460);
    locator.setAttribute('y', top + height*y/390);
    locator.setAttribute('width', width*scale);
    locator.setAttribute('height', height*scale);
  }

  function render() {
    const day = state.day;
    const tour = ['all', 'd1', state.lake === 'a' ? 'normal' : state.lunch,
      state.resort, state.pass === 'a' ? 'a' : state.city, state.back === 'a' ? 'fv' : 'd5'][Number(day)];
    zoom(day);
    const city = day === '4' && state.pass === 'b';
    const focus = city && state.view === 'city';
    const frame = ['region','region','lake','resort',focus ? state.city : 'pass','region'][Number(day)];
    visible = new Set(['day'+day, 'map-'+frame, tour]);
    if (day === '2' && state.lake === 'b') visible.add('lunch');
    if (city) visible.add('city');
    if (day === '4' && !focus) visible.add(city ? 'direct' : 'otaru');
    if (focus) visible.add(state.city === 'b4' ? 'pedestrian' : 'park');
    const main = {all:['d1','d2','a','d5'], water:['snow'], ski:['rail','walk'],
      indoor:[], otaru:['a'], direct:['b'], park:['drive'], pedestrian:['walk']};
    const key = day !== '4' ? tour : focus ? (state.city === 'b4' ? 'pedestrian' : 'park') : city ? 'direct' : 'otaru';
    const selected = main[key] || [key];
    const other = {all:'b',otaru:'b',direct:'a'}[key];

    choices.forEach(el => el.setAttribute('aria-pressed', String(state[el.dataset.pick] === el.value)));
    layers.forEach(el => el.toggleAttribute('hidden', !active(el.dataset.when)));
    lines.forEach(el => {
      const route = el.dataset.line;
      const dim = route === other;
      el.toggleAttribute('hidden', !dim && !selected.includes(route));
      el.classList.toggle('gm-alt', dim);
    });
    labels.forEach(el => el.classList.toggle('gm-muted', !active(el.dataset.point)));
    panels.forEach(el => { el.hidden = el.dataset.card !== tour; });
    const card = panels.find(el => el.dataset.card === tour);
    const heading = card.querySelector('h3').textContent;
    const figure = map.querySelector('.gm-frame:not([hidden])');
    const places = Array.from(figure.querySelectorAll('.gm-label:not([hidden])'), el => el.textContent.trim());
    figure.setAttribute('aria-label', heading + '。' + places.join('、'));
    announcement.textContent = heading + (focus ? (tour === 'b4' ? '，札幌步行圖' : '，景點到飯店') : '');
  }

  choices.forEach(button => button.addEventListener('click', () => {
    const pick = button.dataset.pick;
    state[pick] = button.value;
    if (pick === 'city') state.view = 'city';
    if (pick === 'pass') state.view = 'road';
    render();
  }));
  // 原頁的 13 條路線在頁尾設定完成後才能取用。
  function init() {
    all('[data-trip-link]').forEach(link => {
      const id = link.dataset.tripLink;
      const base = document.querySelector('article .maplink[data-route="' + (id === 'fv' ? 'd5' : id) + '"]');
      if (!base || base.protocol !== 'https:') return;
      const url = new URL(base.href);
      if (id === 'fv') url.searchParams.set('waypoints', '北海道ボールパークFビレッジ 北広島市');
      link.href = url.href;
      link.target = '_blank';
      link.rel = 'noopener';
    });
    render();
    map.classList.add('gm-ready');
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
