const input = document.querySelector('#hero-query');
const motion = matchMedia('(prefers-reduced-motion: reduce)');
const words = ['quiet', 'peaceful', 'simple', 'playful', 'familiar', 'unexpected', 'timeless', 'beautiful', 'serene', 'meaningful', 'curious', 'beautifully imperfect'];
let stopped = false, timer, fade, word = 0;
function stop() { stopped = true; clearInterval(timer); clearTimeout(fade); input.classList.remove('invitation-fade'); }
if (input) {
  input.addEventListener('focus', stop, { once: true });
  input.addEventListener('input', stop, { once: true });
  motion.addEventListener('change', stop);
  if (!motion.matches) timer = setInterval(() => {
    if (stopped || input.value) return stop();
    input.classList.add('invitation-fade');
    fade = setTimeout(() => { input.placeholder = `Find something ${words[++word % words.length]}...`; input.classList.remove('invitation-fade'); }, 220);
  }, 4000);
}

input?.closest('form')?.addEventListener('submit', event => { event.preventDefault(); location.href = '/gallery/#q=' + encodeURIComponent(input.value.slice(0,160)); });
