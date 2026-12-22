// 已下載的單一 HTML 即可選日與看圖。導航沿用每日行程的 Google Maps 連結。
(function () {
  const map = document.getElementById('geomap');
  const all = selector => Array.from(map.querySelectorAll(selector));
  const state = {day:'0', lake:'a', afternoon:'normal', lunch:'water', resort:'ski', morning:'ski', city:'b4', view:'road', back:'b'};
  const choices = all('[data-pick]');
  const layers = all('[data-when]');
  const lines = all('[data-line]');
  const panels = all('[data-card]');
  const announcement = map.querySelector('[role="status"]');
  const active = token => token.split(' ').some(value => visible.has(value));
  let visible;

  // 全程圖與真狩圖各有不同視野，同步移動地名與全島定位框。
  function zoom(figure, [x,y,w] = [0,0,460]) {
    const scale = w / 460;
    figure.querySelector('.gm-map').setAttribute('viewBox', [x,y,w,390*scale].join(' '));
    figure.querySelectorAll('[data-xy]').forEach(el => {
      const [east,south] = el.dataset.xy.split(',').map(Number);
      el.style.left = (east-x) / w * 100 + '%';
      el.style.top = (south-y) / (390*scale) * 100 + '%';
    });
    const locator = figure.querySelector('.gm-island rect');
    if (!locator) return;
    const [left, top, width, height] = locator.dataset.box.split(',').map(Number);
    locator.setAttribute('x', left + width*x/460);
    locator.setAttribute('y', top + height*y/390);
    locator.setAttribute('width', width*scale);
    locator.setAttribute('height', height*scale);
  }

  function render() {
    const day = state.day;
    const tour = ['all', 'd1', state.lake === 'a' ? state.afternoon : state.lunch,
      state.resort === 'ski' ? state.morning : state.resort, state.city, state.back === 'a' ? 'fv' : 'd5'][Number(day)];
    const focus = day === '4' && state.view === 'city';
    const frame = ['region','region',tour === 'makkari' ? 'makkari' : 'lake',
      tour === 'd3makkari' ? 'makkari' : 'resort',focus ? state.city : 'pass','region'][Number(day)];
    visible = new Set(['day'+day, 'map-'+frame, tour]);
    if (day === '2' && state.lake === 'b') visible.add('lunch');
    const routes = {all:['d1','d2','b','d5'], water:['snow'], ski:['rail','walk'],
      indoor:[], pass:['b'], b1:['drive'], b2:['drive'], b3:['drive'], b4:['walk']};
    const selected = routes[frame === 'pass' ? frame : tour] || [tour];
    if (frame === 'makkari') selected.push('makkariReturn');

    choices.forEach(el => el.setAttribute('aria-pressed', String(state[el.dataset.pick] === el.value)));
    layers.forEach(el => el.toggleAttribute('hidden', !active(el.dataset.when)));
    lines.forEach(el => el.toggleAttribute('hidden', !selected.includes(el.dataset.line)));
    panels.forEach(el => { el.hidden = el.dataset.card !== tour; });
    const card = panels.find(el => el.dataset.card === tour);
    const heading = card.querySelector('h3').textContent;
    const figure = map.querySelector('.gm-frame:not([hidden])');
    if (frame === 'region') zoom(figure, {1:[57,104,335],5:[218,48,210]}[day]);
    if (frame === 'makkari') zoom(figure, tour === 'd3makkari' ? [101,4,265] : undefined);
    const places = Array.from(figure.querySelectorAll('.gm-label:not([hidden])'), el => el.innerText.replace(/\n/g, '，'));
    figure.setAttribute('aria-label', heading + '。' + places.join('、'));
    announcement.textContent = heading + (focus ? (tour === 'b4' ? '，札幌步行圖' : '，景點到飯店') : '');
  }

  choices.forEach(button => button.addEventListener('click', () => {
    const pick = button.dataset.pick;
    state[pick] = button.value;
    if (pick === 'city') state.view = 'city';
    render();
  }));
  // 每日行程的導航連結在頁尾設定完成後才能取用。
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
