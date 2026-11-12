// Home: rolagem suave, revelação de blocos e estado da navegação.
(function () {
  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!reduce && window.Lenis) {
    var lenis = new Lenis({ lerp: 0.09, smoothWheel: true });
    (function raf(t) { lenis.raf(t); requestAnimationFrame(raf); })(performance.now());
    document.querySelectorAll('a[href^="#"]').forEach(function (a) {
      a.addEventListener('click', function (e) {
        var el = document.querySelector(a.getAttribute('href'));
        if (!el) return;
        e.preventDefault(); lenis.scrollTo(el, { offset: 0, duration: 1.4 });
      });
    });
  }

  var nav = document.getElementById('nav');
  var hud = document.querySelector('.hud');
  var reads = document.querySelector('.reads');
  function onScroll() {
    nav.classList.toggle('is-scrolled', scrollY > 20);
    if (hud && reads) hud.classList.toggle('is-off', reads.getBoundingClientRect().top < innerHeight * 0.6);
    document.body.classList.toggle('past-folds', reads && reads.getBoundingClientRect().top < innerHeight * 0.35);
  }
  addEventListener('scroll', onScroll, { passive: true }); onScroll();

  if (window.SITE && window.SITE.WHATSAPP) document.querySelectorAll('[data-wa-pending]').forEach(function (p) { p.remove(); });

  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); } });
  }, { threshold: 0.15, rootMargin: '0px 0px -8% 0px' });
  document.querySelectorAll('.rv').forEach(function (el, i) {
    el.style.setProperty('--d', (i % 6) * 70 + 'ms');
    io.observe(el);
  });
})();
