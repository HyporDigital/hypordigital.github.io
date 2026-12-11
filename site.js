(function () {
  var still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var fits = [].slice.call(document.querySelectorAll('[data-fit]'));
  var flows = [].slice.call(document.querySelectorAll('.flow'));
  var drift = document.querySelector('[data-drift]');

  // Sizes each [data-fit] line to the width of its container. The container stops at 1280px (see --max
  // in the CSS), so these lines stop growing there too.
  function fit() {
    fits.forEach(function (el) {
      el.style.fontSize = '100px';
      var range = document.createRange();
      range.selectNodeContents(el);
      var text = range.getBoundingClientRect().width;
      var room = el.clientWidth;
      if (text > 0 && room > 0) el.style.fontSize = (100 * room / text).toFixed(2) + 'px';
    });
  }

  // The drawn lines (.flow). Each path is written for a 1440 x 260 box. shape() redraws it in real
  // pixels at the size the line has on screen (the content container's width, never the window's),
  // then measures its true length for the dashes. Stretching the old box to the window and counting
  // the dashes in path-length units broke above 1440px: the dash stayed 1440-box long while the line
  // on screen was longer, so it stopped short and a second dash showed at the far end.
  var BOX_W = 1440, BOX_H = 260;
  function scaled(d, sx, sy) {
    return d.replace(/([MHC])([^MHC]*)/g, function (all, cmd, nums) {
      var out = nums.trim().split(/[\s,]+/).map(function (n, i) {
        return (parseFloat(n) * (cmd === 'H' || i % 2 === 0 ? sx : sy)).toFixed(2);
      });
      return cmd + out.join(' ');
    });
  }
  function shape() {
    flows.forEach(function (svg) {
      var path = svg.querySelector('path');
      if (!path) return;
      if (!svg._d) svg._d = path.getAttribute('d');
      var r = svg.getBoundingClientRect();
      if (!r.width || !r.height) return;
      svg.setAttribute('viewBox', '0 0 ' + r.width.toFixed(2) + ' ' + r.height.toFixed(2));
      path.setAttribute('d', scaled(svg._d, r.width / BOX_W, r.height / BOX_H));
      svg._len = path.getTotalLength();
      path.style.strokeDasharray = svg._len.toFixed(1) + ' ' + (svg._len + 2).toFixed(1);
    });
  }

  function onScroll() {
    var vh = window.innerHeight;
    flows.forEach(function (svg) {
      if (!svg._len) return;
      var r = svg.getBoundingClientRect();
      var p = (vh * 0.9 - r.top) / (r.height + vh * 0.3);
      p = Math.max(0, Math.min(1, p));
      svg.querySelector('path').style.strokeDashoffset = still ? 0 : (svg._len * (1 - p)).toFixed(1);
    });
    if (drift && !still) {
      var y = 84 + Math.min(16, window.scrollY / 40);
      drift.style.objectPosition = '50% ' + y.toFixed(1) + '%';
    }
  }

  // The stage (.player): one scene at a time. It moves on by itself every data-seconds while it's on
  // screen, waits while the pointer is over it or a key has focus inside it, and never moves by itself
  // on phones or when the visitor has turned motion off. Links to a scene (the "What we do" rows, the
  // step names) bring that scene up instead of scrolling to it.
  var player = document.querySelector('[data-player]');
  if (player) (function () {
    var scenes = [].slice.call(player.querySelectorAll('.scene'));
    var steps = [].slice.call(player.querySelectorAll('.loop li'));
    var pics = [].slice.call(player.querySelectorAll('.step-img'));
    var bar = player.querySelector('.stage-bar');
    var pauseBtn = bar.querySelector('.sb-pause');
    var countEl = bar.querySelector('.sb-count b');
    var stepOl = player.querySelector('.loop ol');
    var narrow = window.matchMedia('(max-width: 900px)');
    var span = (parseFloat(player.getAttribute('data-seconds')) || 10) * 1000;
    var order = steps.map(function (li) { return li.getAttribute('data-step'); });
    var cur = 0, elapsed = 0, last = 0, raf = 0;
    var held = still, hover = false, keyFocus = false, seen = false, started = false;
    if (!scenes.length) return;

    player.classList.add('on');
    bar.hidden = false;

    // Phones: each scene's picture is drawn at a set width (--art-w in the CSS: 480px, 600px for the wide
    // ones) and scaled down with zoom to the width there is, so it reads like a screenshot of the desktop
    // picture instead of squeezing. The pinned row of steps sits just under the top bar (--nav-h).
    var navBar = document.querySelector('.nav');
    var stage = player.querySelector('.scenes');
    function fitArt() {
      if (navBar) player.style.setProperty('--nav-h', Math.round(navBar.getBoundingClientRect().bottom + 6) + 'px');
      scenes.forEach(function (s) {
        var a = s.querySelector('.scene-art');
        if (!a) return;
        if (!narrow.matches) { a.style.removeProperty('--z'); return; }
        var cs = getComputedStyle(s), want = parseFloat(getComputedStyle(a).getPropertyValue('--art-w')) || 480;
        var room = stage.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
        a.style.setProperty('--z', Math.min(1, room / want).toFixed(4));
        a.classList.toggle('art-fluid', room >= want);   // tablets: room to spare, so it fills the width
      });
    }
    fitArt();
    window.addEventListener('resize', fitArt);
    if (narrow.addEventListener) narrow.addEventListener('change', fitArt);

    // How long a scene stays up: its own data-seconds, or the stage's.
    function spanOf(i) { return (parseFloat(scenes[i].getAttribute('data-seconds')) || span / 1000) * 1000; }

    // The live bits inside a scene (see the build script): [data-type] text types out, [data-count]
    // counts up, [data-tick] keeps climbing, [data-feed] brings its items in one at a time. They start
    // when their scene comes up (data-at is seconds from then) and go back to the finished picture
    // when it leaves, so the words are always whole in the page.
    var timers = [];
    function later(fn, s) { timers.push(setTimeout(fn, s * 1000)); }
    function fmt(n, dec) {
      return (+n).toLocaleString('en-US', { minimumFractionDigits: dec || 0, maximumFractionDigits: dec || 0 });
    }
    // A number's own format: data-dec decimals and a data-prefix such as "$".
    function show_(el, n) { el.textContent = (el.getAttribute('data-prefix') || '') + fmt(n, num(el, 'data-dec', 0)); }
    function each(root, sel, fn) { [].forEach.call(root.querySelectorAll(sel), fn); }
    function num(el, name, dflt) { var v = parseFloat(el.getAttribute(name)); return isNaN(v) ? dflt : v; }
    scenes.forEach(function (s) {
      each(s, '[data-type]', function (el) {
        var text = el.textContent;
        el.textContent = '';
        el._ch = [].map.call(text, function (c) {
          var x = document.createElement('span');
          x.className = 'ch';
          x.textContent = c;
          el.appendChild(x);
          return x;
        });
      });
      each(s, '[data-feed]', function (ul) { ul._items = [].slice.call(ul.children); });
      each(s, '[data-tick]', function (el) { el._base = parseInt(el.textContent.replace(/\D/g, ''), 10) || 0; });
    });
    function settle(scene) {
      timers.forEach(function (t) { clearTimeout(t); clearInterval(t); });
      timers = [];
      if (!scene) return;
      each(scene, '[data-type]', function (el) { el._ch.forEach(function (c) { c.className = 'ch'; }); });
      each(scene, '[data-count]', function (el) { show_(el, num(el, 'data-count', 0)); });
      each(scene, '[data-tick]', function (el) { show_(el, el._base); });
      each(scene, '[data-feed]', function (ul) {
        ul._items.forEach(function (li) { li.className = ''; ul.appendChild(li); });
      });
    }
    function animate(scene) {
      if (still) return;
      each(scene, '[data-type]', function (el) {
        var ch = el._ch, cps = num(el, 'data-cps', 40), at = num(el, 'data-at', 0);
        ch.forEach(function (c, i) {
          c.className = 'ch off';
          later(function () {
            if (i) ch[i - 1].className = 'ch';
            c.className = 'ch cur';
            if (i === ch.length - 1) later(function () { c.className = 'ch'; }, 0.9);
          }, at + i / cps);
        });
      });
      each(scene, '[data-count]', function (el) {
        var to = num(el, 'data-count', 0), at = num(el, 'data-at', 0), dur = num(el, 'data-dur', 1);
        var steps = Math.max(1, Math.round(dur * 24));
        show_(el, 0);
        for (var k = 1; k <= steps; k++) (function (k) {
          later(function () { show_(el, to * k / steps); }, at + dur * k / steps);
        })(k);
      });
      each(scene, '[data-tick]', function (el) {
        // Climbs by one of data-steps (picked at random) every data-every seconds.
        var n = el._base, pool = (el.getAttribute('data-steps') || '1 2 3 4 5 6 7').split(/\s+/).map(Number);
        show_(el, n);
        later(function () {
          timers.push(setInterval(function () {
            n += pool[Math.floor(Math.random() * pool.length)];
            show_(el, n);
          }, num(el, 'data-every', 0.38) * 1000));
        }, num(el, 'data-at', 0));
      });
      each(scene, '[data-feed]', function (ul) {
        var items = ul._items, k = 0;
        items.forEach(function (li) { li.className = 'off'; });
        function next() {
          var li = items[k % items.length];
          k++;
          li.className = '';
          void li.offsetWidth;
          li.className = 'new';
          ul.insertBefore(li, ul.firstChild);
        }
        later(function () { next(); timers.push(setInterval(next, num(ul, 'data-every', 1) * 1000)); }, num(ul, 'data-at', 0));
      });
    }

    function stepOf(i) { return scenes[i].getAttribute('data-step'); }
    // Where a scene sits in the row of steps. The closing scene has no step: it comes after all of
    // them, so the whole row shows done.
    function stepIndex(i) { var k = order.indexOf(stepOf(i)); return k < 0 ? order.length : k; }
    // After the last scene the stage goes back to data-loop-to's step (Strategize), the way the loop
    // does, instead of the very start.
    var loopTo = player.getAttribute('data-loop-to');
    function after(i) {
      if (i < scenes.length - 1 || !loopTo) return i + 1;
      for (var j = 0; j < scenes.length; j++) if (stepOf(j) === loopTo) return j;
      return 0;
    }
    function inStep(i) {
      var k = stepOf(i);
      var group = scenes.filter(function (s) { return s.getAttribute('data-step') === k; });
      return { at: group.indexOf(scenes[i]), of: group.length };
    }

    function paint(p) {
      var k = stepIndex(cur), g = inStep(cur);
      steps.forEach(function (li, j) {
        var fill = j < k ? 1 : j > k ? 0 : (g.at + p) / g.of;
        li.style.setProperty('--fill', fill.toFixed(4));
      });
    }

    function show(i, why) {
      settle(scenes[cur]);
      cur = (i + scenes.length) % scenes.length;
      elapsed = 0;
      var k = stepOf(cur), ki = stepIndex(cur);
      scenes.forEach(function (s, j) {
        var on = j === cur;
        s.classList.remove('on');
        if (on) { void s.offsetWidth; s.classList.add('on'); }   // restarts its rows' animations
        s.inert = !on;
        s.setAttribute('aria-hidden', on ? 'false' : 'true');
      });
      steps.forEach(function (li, j) {
        li.classList.toggle('done', j < ki);
        li.classList.toggle('now', j === ki);
        var a = li.querySelector('a');
        if (j === ki) a.setAttribute('aria-current', 'step'); else a.removeAttribute('aria-current');
      });
      pics.forEach(function (f) { f.classList.toggle('now', f.getAttribute('data-step') === k); });
      countEl.textContent = cur + 1;
      paint(0);
      var li = steps[ki];
      if (li && stepOl.scrollWidth > stepOl.clientWidth) {
        var left = stepOl.scrollLeft + li.getBoundingClientRect().left - stepOl.getBoundingClientRect().left;
        stepOl.scrollTo({ left: left, behavior: still ? 'auto' : 'smooth' });
      }
      if (why === 'go' || (why === 'tap' && narrow.matches && player.getBoundingClientRect().top < 0)) {
        player.scrollIntoView({ behavior: still ? 'auto' : 'smooth', block: 'start' });
      }
      animate(scenes[cur]);
      sync();
    }

    function running() {
      return started && seen && !held && !hover && !keyFocus && !narrow.matches && !document.hidden;
    }
    function tick(ts) {
      raf = 0;
      if (!running()) return;
      if (last) elapsed += Math.min(ts - last, 100);
      last = ts;
      if (elapsed >= spanOf(cur)) { show(after(cur)); return; }
      paint(elapsed / spanOf(cur));
      raf = requestAnimationFrame(tick);
    }
    function sync() {
      var on = running();
      pauseBtn.classList.toggle('paused', held);
      pauseBtn.setAttribute('aria-label', pauseBtn.getAttribute(held ? 'data-play' : 'data-pause'));
      if (on && !raf) { last = 0; raf = requestAnimationFrame(tick); }
      if (!on && raf) { cancelAnimationFrame(raf); raf = 0; }
    }

    // Which scene a link's target belongs to: the scene itself, or the first scene of a step.
    function sceneFor(id) {
      var el = id && document.getElementById(id);
      if (!el || !player.contains(el)) return -1;
      var s = el.closest('.scene');
      if (s) return scenes.indexOf(s);
      var k = el.getAttribute('data-step');
      for (var i = 0; i < scenes.length; i++) if (stepOf(i) === k) return i;
      return -1;
    }

    bar.querySelector('.sb-prev').addEventListener('click', function () { show(cur - 1, 'tap'); });
    bar.querySelector('.sb-next').addEventListener('click', function () { show(after(cur), 'tap'); });
    pauseBtn.addEventListener('click', function () { held = !held; elapsed = held ? elapsed : 0; sync(); });

    document.addEventListener('click', function (ev) {
      var a = ev.target.closest && ev.target.closest('a[href^="#"]');
      if (!a) return;
      var id = decodeURIComponent(a.getAttribute('href').slice(1));
      var i = sceneFor(id);
      if (i < 0) return;
      ev.preventDefault();
      var inLoop = player.querySelector('.loop').contains(a);
      show(i, inLoop ? 'tap' : 'go');
      if (history.replaceState) history.replaceState(null, '', '#' + id);
    });
    window.addEventListener('hashchange', function () {
      var i = sceneFor(decodeURIComponent(location.hash.slice(1)));
      if (i >= 0) show(i, 'go');
    });

    player.addEventListener('mouseenter', function () { hover = true; sync(); });
    player.addEventListener('mouseleave', function () { hover = false; sync(); });
    player.addEventListener('focusin', function (ev) {
      keyFocus = !!(ev.target.matches && ev.target.matches(':focus-visible')); sync();
    });
    player.addEventListener('focusout', function (ev) {
      if (!player.contains(ev.relatedTarget)) { keyFocus = false; sync(); }
    });
    player.addEventListener('keydown', function (ev) {
      if (ev.key === 'ArrowRight') { show(after(cur), 'tap'); ev.preventDefault(); }
      if (ev.key === 'ArrowLeft') { show(cur - 1, 'tap'); ev.preventDefault(); }
    });
    var x0 = null, y0 = 0;
    var stage = player.querySelector('.scenes');
    stage.addEventListener('touchstart', function (ev) { x0 = ev.touches[0].clientX; y0 = ev.touches[0].clientY; }, { passive: true });
    stage.addEventListener('touchend', function (ev) {
      if (x0 === null) return;
      var dx = ev.changedTouches[0].clientX - x0, dy = ev.changedTouches[0].clientY - y0;
      x0 = null;
      if (Math.abs(dx) > 60 && Math.abs(dx) > Math.abs(dy) * 1.5) show(dx < 0 ? after(cur) : cur - 1, 'tap');
    }, { passive: true });
    document.addEventListener('visibilitychange', sync);
    if (narrow.addEventListener) narrow.addEventListener('change', sync);

    // The first time the stage comes into view, its first scene plays from the top.
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (entries) {
        seen = entries[0].isIntersecting;
        if (seen && !started) { started = true; show(cur); } else sync();
      }, { threshold: 0.35 }).observe(stage);
    } else { seen = started = true; }

    var start = sceneFor(decodeURIComponent(location.hash.slice(1)));
    show(start >= 0 ? start : 0, start >= 0 ? 'go' : '');
  })();

  // The conversation form. It posts to the form relay (form-relay.gs, a Google Apps Script web app),
  // which answers {"ok":true} only once the message is stored and mailed; anything else is a failure,
  // and the page says so. URL-encoded with no custom headers, so there's no CORS preflight. Without an
  // endpoint, the visitor's email app opens with the message filled in instead.
  var form = document.querySelector('form.talk-form');
  if (form) form.addEventListener('submit', function (ev) {
    ev.preventDefault();
    if (form.elements.company && form.elements.company.value) return;
    var d = Object.fromEntries(new FormData(form)), btn = form.querySelector('button[type=submit]');
    var ok = form.querySelector('.talk-ok'), err = form.querySelector('.talk-err');
    err.hidden = true;
    if (!form.dataset.endpoint) {
      location.href = 'mailto:' + form.dataset.to + '?subject=' + encodeURIComponent('New conversation: ' + d.brand)
        + '&body=' + encodeURIComponent('Name: ' + d.name + '\nBrand: ' + d.brand + '\nEmail: ' + d.email + '\n\n' + (d.message || ''));
      return;
    }
    btn.disabled = true;
    fetch(form.dataset.endpoint, { method: 'POST', body: new URLSearchParams(new FormData(form)) })
      .then(function (r) { if (!r.ok) throw r; return r.json(); })
      .then(function (j) {
        if (!j || !j.ok) throw j;
        form.classList.add('sent');
        ok.hidden = false;
        // Analytics drops its automatic form_submit because the submit above is canceled, so the lead
        // is reported here, only once the relay has confirmed it. No name, brand or email goes with it.
        if (window.gtag && form.dataset.event) gtag('event', form.dataset.event, { lead_source: form.dataset.source || undefined });
        if (window.gtag && form.dataset.conversion) gtag('event', 'conversion', { send_to: form.dataset.conversion });
      })
      .catch(function () { err.hidden = false; btn.disabled = false; });
  });

  // The channel names: a slash belongs between two names on the same line. One that a line ends on (the next
  // name wrapped below it) is hidden but keeps its room, so nothing moves.
  function seps() {
    [].forEach.call(document.querySelectorAll('.chan-words .sep'), function (sp) {
      var a = sp.previousElementSibling, b = sp.nextElementSibling;
      sp.classList.toggle('end', !!(a && b && Math.abs(a.offsetTop - b.offsetTop) > 4));
    });
  }

  fit();
  shape();
  onScroll();
  seps();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { fit(); shape(); onScroll(); seps(); });
  window.addEventListener('resize', function () { fit(); shape(); onScroll(); seps(); });
  window.addEventListener('scroll', onScroll, { passive: true });
})();
