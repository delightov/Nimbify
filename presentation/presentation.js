(() => {
  const scenes = [...document.querySelectorAll('.scene')];
  const rail = document.querySelector('.rail');
  const progress = document.querySelector('.progress span');
  const sound = document.querySelector('.sound');
  scenes.forEach((scene, index) => {
    const link = document.createElement('a');
    link.href = `#${scene.id}`;
    link.title = scene.dataset.label || `Section ${index + 1}`;
    link.setAttribute('aria-label', scene.dataset.label || `Section ${index + 1}`);
    rail.appendChild(link);
  });
  const links = [...rail.children];
  const observer = new IntersectionObserver(entries => entries.forEach(entry => {
    if (!entry.isIntersecting) return;
    const index = scenes.indexOf(entry.target);
    entry.target.classList.add('is-visible');
    links.forEach((link, i) => link.classList.toggle('active', i === index));
  }), {threshold: .42});
  scenes.forEach(scene => observer.observe(scene));
  const update = () => {
    const max = document.documentElement.scrollHeight - innerHeight;
    progress.style.width = `${max ? (scrollY / max) * 100 : 0}%`;
  };
  addEventListener('scroll', update, {passive: true}); update();
  addEventListener('keydown', event => {
    if (!['ArrowDown','ArrowRight','PageDown','ArrowUp','ArrowLeft','PageUp','Home','End'].includes(event.key)) return;
    event.preventDefault();
    let index = scenes.findIndex(scene => scene.getBoundingClientRect().top > innerHeight * .25);
    if (index < 0) index = scenes.length - 1;
    if (['ArrowUp','ArrowLeft','PageUp'].includes(event.key)) index = Math.max(0, index - 2);
    if (['Home'].includes(event.key)) index = 0;
    if (['End'].includes(event.key)) index = scenes.length - 1;
    document.getElementById(scenes[index].id).scrollIntoView({behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'});
  });
  sound.addEventListener('click', () => { sound.textContent = sound.textContent === 'sound off' ? 'sound on' : 'sound off'; });
})();
