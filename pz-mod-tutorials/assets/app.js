/* PZ 教程站 · 全站交互：TOC 高亮 / 术语卡 / 测验 / 复制 / 音效 / 渐显 / 进度条 */
(function () {
  "use strict";
  var D = function (s, r) { return (r || document).querySelector(s); };
  var Ds = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  /* ── 术语字典合并 ── */
  var TERMS = window.PZ_TERMS || {};
  try { var pg = window.PAGE_TERMS || {}; for (var k in pg) { if (pg.hasOwnProperty(k)) TERMS[k] = pg[k]; } } catch (e) {}

  /* ── 音效（WebAudio 空灵合成，古琴泛音感） ── */
  var actx = null, muted = false;
  function ac() {
    if (!actx) { try { actx = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { return null; } }
    if (actx.state === "suspended") actx.resume();
    return actx;
  }
  function tone(freq, dur, type, peak) {
    if (muted) return;
    var ctx = ac(); if (!ctx) return;
    var t0 = ctx.currentTime;
    var master = ctx.createGain();
    master.gain.setValueAtTime(peak == null ? 0.5 : peak, t0);
    master.connect(ctx.destination);
    // 整数倍泛音，幅度递减 —— 空灵泛音质感
    [1, 2, 3, 4].forEach(function (h, i) {
      var o = ctx.createOscillator(), g = ctx.createGain();
      o.type = "sine"; o.frequency.value = freq * h;
      g.gain.setValueAtTime(0, t0);
      g.gain.linearRampToValueAtTime(0.6 / (h * (i + 1)), t0 + 0.008);   // 软起音
      g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);              // 指数长余韵
      o.connect(g); g.connect(master);
      o.start(t0); o.stop(t0 + dur + 0.05);
    });
  }
  var SND = {
    click: function () { tone(784, 0.16); },
    ok: function () { tone(660, 0.2); setTimeout(function () { tone(880, 0.3); }, 70); },
    bad: function () { tone(196, 0.22, "sine", 0.4); },
    chap: function () { tone(523, 0.5); setTimeout(function () { tone(784, 0.6); }, 90); }
  };

  /* ── 顶栏 ── */
  function initTop() {
    var t = D(".sound-toggle"); if (!t) return;
    t.addEventListener("click", function () {
      muted = !muted; t.classList.toggle("off", muted);
      if (!muted) SND.click();
    });
    Ds(".toc a").forEach(function (a) {
      a.addEventListener("click", function () { SND.click(); });
    });
  }

  /* ── 阅读进度条 ── */
  function initProgress() {
    var bar = D(".progress"); if (!bar) return;
    function upd() {
      var h = document.documentElement;
      var p = h.scrollTop / (h.scrollHeight - h.clientHeight);
      bar.style.width = (Math.max(0, Math.min(1, p)) * 100) + "%";
    }
    window.addEventListener("scroll", upd, { passive: true }); upd();
  }

  /* ── TOC 滚动高亮 ── */
  function initToc() {
    var links = Ds(".toc a"); if (!links.length) return;
    var map = {};
    links.forEach(function (a) {
      var id = a.getAttribute("href").slice(1);
      var s = document.getElementById(id);
      if (s) map[id] = { a: a, s: s };
    });
    var ids = Object.keys(map);
    function upd() {
      var y = window.scrollY + 90, cur = ids[0] ? ids[0] : null;
      ids.forEach(function (id) { if (map[id].s.offsetTop <= y) cur = id; });
      links.forEach(function (a) { a.classList.toggle("on", a.getAttribute("href") === "#" + cur); });
    }
    window.addEventListener("scroll", upd, { passive: true }); upd();
  }

  /* ── 术语卡 ── */
  function initTerms() {
    var card = D(".term-card");
    if (!card) {
      card = document.createElement("div");
      card.className = "term-card";
      card.innerHTML = "<span class='close'>✕</span><h5></h5><p></p>";
      document.body.appendChild(card);
    }
    var h5 = D("h5", card), p = D("p", card), close = D(".close", card);
    function hide() { card.classList.remove("show"); }
    close.addEventListener("click", hide);
    document.addEventListener("click", function (e) {
      var t = e.target.closest ? e.target.closest(".term") : null;
      if (t) {
        var key = t.getAttribute("data-term");
        var def = TERMS[key];
        if (def) {
          h5.textContent = t.textContent;
          p.textContent = def;
          card.classList.add("show");
          SND.click();
        }
        e.stopPropagation();
        return;
      }
      if (!card.classList.contains("show")) return;
      hide();
    });
  }

  /* ── 测验 ── */
  function initQuiz() {
    Ds(".quiz").forEach(function (q) {
      var opts = Ds(".opt", q), exp = D(".exp", q), scoreBox = D(".quiz-score", q);
      if (!opts.length) return;
      var total = opts.length, answered = 0, correct = 0;
      opts.forEach(function (o) {
        o.addEventListener("click", function () {
          if (o.classList.contains("ok") || o.classList.contains("bad")) return;
          var isOk = o.getAttribute("data-ok") === "1";
          if (isOk) { o.classList.add("ok"); correct++; SND.ok(); }
          else { o.classList.add("bad"); SND.bad(); }
          answered++;
          if (exp) exp.classList.add("show");
          if (answered === total && scoreBox) {
            scoreBox.textContent = "得分：" + correct + " / " + total + (correct === total ? "　完美，古琴一挑一音全中。" : correct >= total * 0.6 ? "　不错，再翻一遍小结。" : "　别灰心，看解析再来。");
            scoreBox.classList.add("show");
          }
        });
      });
    });
  }

  /* ── 复制按钮 ── */
  function initCopy() {
    Ds(".code-block").forEach(function (b) {
    if (b.querySelector(".copy-btn")) return;
      var btn = document.createElement("button");
      btn.className = "copy-btn"; btn.textContent = "复制";
      btn.addEventListener("click", function () {
        var code = D("code", b).innerText;
        var done = function () { btn.textContent = "已复制 ✓"; setTimeout(function () { btn.textContent = "复制"; }, 1400); };
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(code).then(done, function () { fallback(code, done); });
        } else fallback(code, done);
      });
      b.appendChild(btn);
    });
  }
  function fallback(text, done) {
    var ta = document.createElement("textarea");
    ta.value = text; document.body.appendChild(ta); ta.select();
    try { document.execCommand("copy"); } catch (e) {}
    document.body.removeChild(ta); done();
  }

  /* ── 滚动渐显 ── */
  function initReveal() {
    var els = Ds("[data-reveal]");
    if (!("IntersectionObserver" in window)) { els.forEach(function (e) { e.classList.add("in"); }); return; }
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); } });
    }, { threshold: 0.08 });
    els.forEach(function (e) { io.observe(e); });
  }

  /* ── 章首音（进入视口的章节） ── */
  function initChapSound() {
    var chs = Ds("h2.chap"); if (!chs.length || !("IntersectionObserver" in window)) return;
    var fired = {};
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (en) {
        if (en.isIntersecting && !fired[en.target.id]) {
          fired[en.target.id] = true; SND.chap();
        }
      });
    }, { threshold: 0.4 });
    chs.forEach(function (c) { io.observe(c); });
  }

  document.addEventListener("DOMContentLoaded", function () {
    initTop(); initProgress(); initToc(); initTerms(); initQuiz(); initCopy(); initReveal(); initChapSound();
  });
})();
