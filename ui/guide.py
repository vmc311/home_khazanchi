"""How to use the app: five moving scenes, told by Khazanchi's own voice."""
import streamlit as st

from core import guide, lang
from ui.common import go
from ui.voice import ORB_CSS, VOICE_JS, as_url

SAID = {"ta": ("auto ku 80, Swiggy la 450", "Swiggy la evvalavu?", "Phone 40,000. Vaangalama?"),
        "hi": ("auto ko 80, Swiggy pe 450", "Swiggy pe kitna gaya?", "Phone 40,000. Le sakte hain?"),
        "kn": ("auto ge 80, Swiggy li 450", "Swiggy li eshtu?", "Phone 40,000. Tagobahuda?"),
        "en": ("Auto 80, Swiggy 450", "How much on Swiggy?", "A phone for 40,000?")}

HTML = """
<section class="guide" aria-label="How to use Home Khazanchi">
  <div class="stage" aria-hidden="true">
    <div class="scene" data-name="talk"><div class="mic"><svg viewBox="0 0 24 24"><path d="M12 14a3 3 0 0 0 3-3V5a3 3 0 0 0-6 0v6a3 3 0 0 0 3 3zm5-3a5 5 0 0 1-10 0H5a7 7 0 0 0 6 6.900V21h2v-3.100A7 7 0 0 0 19 11z"/></svg></div>
      <p class="bubble s0"></p></div>
    <div class="scene" data-name="check"><div class="card"><div class="row r1"><i>🛺</i><b>Auto</b><b>₹80</b></div>
      <div class="row r2"><i>🍛</i><b>Swiggy</b><b>₹450</b></div></div><div class="ok">✓ Saved</div></div>
    <div class="scene" data-name="ask"><p class="bubble s1"></p><div class="card"><strong>₹2,740 this month</strong>
      <div class="bars"><i style="--h:19%"></i><i style="--h:31%"></i><i style="--h:44%"></i><i style="--h:58%"></i><i style="--h:74%"></i><i class="now" style="--h:100%"></i></div></div></div>
    <div class="scene" data-name="buy"><p class="bubble s2"></p><div class="card fit"><strong>Fits now</strong>
      <span>Emergency cover goes from 2.0 to 1.4 months</span><div class="cover"><i></i></div></div></div>
    <div class="scene" data-name="review"><div class="card"><strong>₹1,740 more than usual</strong>
      <div class="more"><span>Food delivery</span><i style="--w:92%"></i><span>Quick commerce</span><i style="--w:64%"></i><span>Cabs</span><i style="--w:46%"></i></div></div></div>
  </div>
  <div class="told"><button class="orb" type="button" aria-label="Pause"></button><p class="line" aria-live="polite"></p></div>
  <div class="dots" role="group" aria-label="Scenes"></div>
  <button class="start" type="button">Try it now</button>
</section>
"""
CSS = ORB_CSS + """
:host{display:block}
*{box-sizing:border-box}
[hidden]{display:none!important}
.guide{font-family:inherit;color:var(--ink);display:grid;gap:14px}
.stage{block-size:236px;border-radius:24px;overflow:hidden;background:radial-gradient(120% 90% at 50% 0,rgba(247,189,49,.22),transparent 70%),var(--notch)}
.scene{block-size:100%;display:grid;align-content:center;justify-items:center;gap:14px;padding:18px}
p{margin:0}
.bubble{background:var(--button);color:var(--on-button);padding:10px 16px;border-radius:20px 20px 6px 20px;font-weight:600;font-size:1.0625rem;
  max-inline-size:100%;animation:rise .4s .5s cubic-bezier(.22,1,.36,1) backwards}
.mic{position:relative;inline-size:84px;block-size:84px;border-radius:50%;display:grid;place-items:center;
  background:radial-gradient(circle at 35% 25%,#FFE08A,#F7BD31 55%,#E09A14);box-shadow:0 5px 0 #B87408}
.mic svg{inline-size:38px;fill:#4A2B00}
.mic::before,.mic::after{content:"";position:absolute;inset:0;border-radius:50%;border:3px solid #F7BD31;opacity:0;animation:ring 1.8s ease-out infinite}
.mic::after{animation-delay:.9s}
.card{inline-size:min(100%,300px);background:var(--pane);border:1px solid var(--line);border-radius:20px;padding:14px 16px;display:grid;gap:8px;animation:rise .4s .1s cubic-bezier(.22,1,.36,1) backwards}
.bubble+.card{animation-delay:1.3s}
.card strong{font-size:1.1875rem}.card span{color:var(--muted);font-size:.9375rem;line-height:1.35}
.row{display:grid;grid-template-columns:auto 1fr auto;gap:12px;align-items:center;font-size:1.0625rem}
.row i{font-style:normal;font-size:1.5rem}
.r1{animation:rise .4s .4s backwards}.r2{animation:rise .4s .9s backwards}
.ok{background:#0b8a3e;color:#fff;font-weight:700;border-radius:999px;padding:8px 18px;animation:pop .4s 1.7s cubic-bezier(.3,1.5,.5,1) backwards}
.bars{display:flex;align-items:end;gap:8px;block-size:72px}
.bars i{flex:1;block-size:var(--h);border-radius:5px 5px 0 0;background:var(--off);transform-origin:bottom;animation:grow .5s 1.6s cubic-bezier(.22,1,.36,1) backwards}
.bars .now{background:#E0A11C}
.cover{block-size:10px;border-radius:9px;background:var(--off);overflow:hidden}
.cover i{display:block;block-size:100%;inline-size:46%;background:#0b8a3e;border-radius:9px;animation:drain 1s 1.8s backwards}
.more{display:grid;gap:5px}.more i{block-size:12px;border-radius:6px;inline-size:var(--w);background:#3a74c9;transform-origin:left;animation:wide .6s .6s cubic-bezier(.22,1,.36,1) backwards}
.told{display:flex;gap:14px;align-items:center;min-block-size:8.75rem}
.told .orb{border:0;padding:0;cursor:pointer;inline-size:52px;block-size:52px;margin-inline-start:8px}
.line{font-size:1.125rem;font-weight:600;line-height:1.5;overflow-wrap:anywhere}
.dots{display:flex;justify-content:center;gap:0}
.dots button{inline-size:44px;block-size:32px;border:0;background:none;cursor:pointer;padding:0;display:grid;place-items:center}
.dots button::before{content:"";inline-size:8px;block-size:8px;border-radius:9px;background:var(--off);transition:inline-size .2s}
.dots button[aria-current=true]::before{inline-size:26px;background:#E0A11C}
.start{min-block-size:52px;border:0;border-radius:999px;background:var(--button);color:var(--on-button);font:650 1rem/1.2 inherit;font-family:inherit;cursor:pointer}
button:focus-visible{outline:3px solid var(--link);outline-offset:3px}
@keyframes rise{from{opacity:0;transform:translateY(14px)}}
@keyframes pop{from{opacity:0;transform:scale(.6)}}
@keyframes grow{from{transform:scaleY(0)}}
@keyframes wide{from{transform:scaleX(0)}}
@keyframes drain{from{inline-size:66%}}
@keyframes ring{0%{opacity:.8;transform:scale(1)}100%{opacity:0;transform:scale(1.75)}}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
"""
JS = VOICE_JS + """
const guides = new WeakMap();
function make(root, send) {
  const q = s => root.querySelector(s), all = s => [...root.querySelectorAll(s)];
  const sound = new Audio(), rest = pulse(q('.orb'), sound);
  let id = null, lines = [], at = 0, timer = 0, on = false;
  const label = () => q('.orb').setAttribute('aria-label', on ? 'Pause' : 'Play');
  const halt = () => { clearTimeout(timer); sound.pause(); };
  const show = i => {
    at = i;
    all('.scene').forEach(s => { s.hidden = true; });
    void q('.stage').offsetWidth;                   // the scene starts again from its first moment
    q(`.scene[data-name=${lines[i].scene}]`).hidden = false;
    q('.line').textContent = lines[i].text;
    all('.dots button').forEach((b, k) => b.setAttribute('aria-current', k === i));
  };
  const next = () => {
    if (at + 1 < lines.length) timer = setTimeout(() => play(at + 1), 700);
    else { on = false; label(); }
  };
  const quiet = () => { timer = setTimeout(next, Math.max(3500, lines[at].text.length * 80)); };
  const play = i => {
    halt(); on = true; show(i); label();
    if (!lines[i].sound) return quiet();
    sound.src = lines[i].sound;
    sound.play().catch(e => { if (on && at === i && e.name !== 'AbortError') quiet(); });
  };
  sound.onended = () => on && next();
  q('.orb').onclick = () => {
    if (on) { on = false; halt(); label(); }
    else if (sound.src && !sound.ended && sound.currentTime > 0) { on = true; label(); sound.play(); }
    else play(at + 1 < lines.length ? at : 0);
  };
  const stop = () => { on = false; halt(); rest(); };
  q('.start').onclick = () => { stop(); send('start', true); };
  return {stop, load(data) {
    if (data.id === id) return;
    id = data.id; lines = data.lines;
    data.said.forEach((t, i) => { q('.s' + i).textContent = '“' + t + '”'; });
    q('.start').textContent = data.button;
    q('.dots').replaceChildren(...lines.map((x, i) => {
      const b = document.createElement('button');
      b.type = 'button'; b.setAttribute('aria-label', 'Scene ' + (i + 1)); b.onclick = () => play(i);
      return b;
    }));
    play(0);
  }};
}
export default function ({data, parentElement, setTriggerValue}) {
  let g = guides.get(parentElement);
  if (!g) guides.set(parentElement, g = make(parentElement, setTriggerValue));
  g.load(data);
  return () => { g.stop(); guides.delete(parentElement); };
}
"""


@st.dialog("How to use")
def show(inside: bool = True) -> None:
    """inside: the family is past the first screen, so the last button opens Talk."""
    codes = list(guide.LANGUAGES)
    code = st.segmented_control("Language of the guide", codes, default=lang.current(), key="guide-lang",
                                format_func=guide.LANGUAGES.get, label_visibility="collapsed") or lang.current()
    lines = [{"scene": s, "text": t, "sound": (sound := guide.clip(code, i)) and as_url(sound)}
             for i, (s, t) in enumerate(zip(guide.SCENES, guide.LINES[code]))]
    part = st.components.v2.component("how_to_use", html=HTML, css=CSS, js=JS)
    done = part(key="guide", on_start_change=lambda: None,
                data={"id": code, "lines": lines, "said": SAID[code],
                      "button": "Try it now" if inside else "Got it"})
    st.caption("Made-up numbers. Voice by Sarvam Bulbul.")
    if done.start:
        go("Log") if inside else st.rerun()
