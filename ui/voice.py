"""How the app looks while Sarvam works: one gold spark that listens, thinks and speaks.

The movement of a voice is the real loudness of its sound. The sound itself is never sent through
Web Audio, because a phone can keep that silent. The page only reads the loudness from a copy.
"""
import base64
import hashlib

import streamlit as st

SPARK_PATH = ("M12 0c.8 7.5 4.500 11.200 12 12-7.500.8-11.200 4.500-12 12-.8-7.500-4.500-11.200-12-12"
              " 7.500-.8 11.200-4.500 12-12z")
MASK = "url(\"data:image/svg+xml;base64," + base64.b64encode(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="{SPARK_PATH}"/></svg>'.encode()
).decode() + "\")"

ORB_CSS = """
.orb{--v:0;position:relative;display:grid;place-items:center;flex:none;inline-size:44px;block-size:44px;border-radius:50%;
  background:radial-gradient(circle at 35% 25%,#FFE9A8,#F7BD31 55%,#D98E0C);
  box-shadow:0 0 0 calc(var(--v)*5px) rgba(247,189,49,.42),0 0 0 calc(var(--v)*12px) rgba(247,189,49,.18)}
.orb::before{content:"";inline-size:52%;block-size:52%;background:#5A3600;-webkit-mask:MASK center/contain no-repeat;
  mask:MASK center/contain no-repeat;transform:scale(calc(.86 + var(--v)*.34)) rotate(calc(var(--v)*24deg))}
""".replace("MASK", MASK)

# loudness 20 times a second, and an element whose --v follows a sound
VOICE_JS = """
const LOUD = new Map();
async function loudness(src) {
  if (!LOUD.has(src)) LOUD.set(src, (async () => {
    const text = atob(src.slice(src.indexOf(',') + 1)), bytes = new Uint8Array(text.length);
    for (let i = 0; i < text.length; i++) bytes[i] = text.charCodeAt(i);
    const audio = await new OfflineAudioContext(1, 1, 22050).decodeAudioData(bytes.buffer);
    const data = audio.getChannelData(0), step = Math.floor(audio.sampleRate / 20), out = [];
    for (let i = 0; i < data.length; i += step) {
      let sum = 0;
      for (let k = i; k < Math.min(i + step, data.length); k++) sum += data[k] * data[k];
      out.push(Math.sqrt(sum / step));
    }
    const top = Math.max(...out, .001);
    return out.map(x => Math.min(x / top * 1.15, 1));
  })().catch(() => null));
  return LOUD.get(src);
}
function pulse(orb, sound) {
  const still = matchMedia('(prefers-reduced-motion:reduce)');
  let peaks = null, of = '', v = 0, frame = 0;
  const step = () => {
    if (sound.src !== of) { of = sound.src; peaks = null; if (of.startsWith('data:')) loudness(of).then(p => { if (of === sound.src) peaks = p; }); }
    const goal = sound.paused || still.matches ? 0 : peaks ? peaks[Math.floor(sound.currentTime * 20)] || 0 : .45;
    v += (goal - v) * .3;
    orb.style.setProperty('--v', v.toFixed(3));
    if (sound.paused && v < .01) { orb.style.setProperty('--v', 0); frame = 0; return; }
    frame = requestAnimationFrame(step);
  };
  const go = () => { if (!frame) frame = requestAnimationFrame(step); };
  sound.addEventListener('play', go);
  return () => { cancelAnimationFrame(frame); frame = 0; };
}
"""

HTML = """
<div class="chip" role="group" aria-label="Khazanchi's voice">
  <button class="orb" type="button" aria-label="Pause"></button>
  <div class="mid"><span class="say" role="status"></span><div class="wave" aria-hidden="true"></div></div>
</div>
"""
CSS = ORB_CSS + """
:host{display:block}
.chip{display:flex;align-items:center;gap:16px;padding:12px 16px 12px 14px;border-radius:999px;background:var(--pane);
  color:var(--ink);border:1px solid var(--line);font-family:inherit}
.orb{border:0;padding:0;cursor:pointer;inline-size:48px;block-size:48px}
.orb:focus-visible{outline:3px solid var(--link);outline-offset:4px}
.mid{flex:1;min-inline-size:0;display:grid;gap:4px}
.say{font-size:.9375rem;font-weight:600;line-height:1.3}
.wave{display:flex;align-items:center;gap:2px;block-size:22px}
.wave i{flex:1;min-block-size:3px;border-radius:3px;background:var(--off)}
.wave i.on{background:#E0A11C}
"""
JS = VOICE_JS + """
const chips = new WeakMap();
function make(root) {
  const q = s => root.querySelector(s), sound = new Audio(), rest = pulse(q('.orb'), sound);
  q('.wave').replaceChildren(...Array.from({length: 36}, () => document.createElement('i')));
  const bars = [...root.querySelectorAll('.wave i')];
  let id = null, tick = 0;
  const show = text => {
    q('.say').textContent = text;
    q('.orb').setAttribute('aria-label', sound.paused ? 'Play' : 'Pause');
  };
  const progress = () => bars.forEach((b, i) =>
    b.classList.toggle('on', i / bars.length < sound.currentTime / (sound.duration || 1)));
  const play = () => sound.play().catch(() => show('Tap the spark to hear it'));
  sound.onplay = () => { show('Khazanchi is speaking'); clearInterval(tick); tick = setInterval(progress, 80); };
  sound.onpause = () => { clearInterval(tick); if (!sound.ended) show('Paused. Tap the spark to go on'); };
  sound.onended = () => { clearInterval(tick); progress(); show('Tap the spark to hear it again'); };
  q('.orb').onclick = () => sound.paused ? play() : sound.pause();
  const stop = () => { clearInterval(tick); sound.pause(); rest(); };
  return {stop, load(data) {
    if (data.id === id) return;
    id = data.id; sound.src = data.sound; show('');
    loudness(data.sound).then(p => p && bars.forEach((b, i) => {
      const from = Math.floor(i * p.length / bars.length), part = p.slice(from, Math.max(from + 1, Math.floor((i + 1) * p.length / bars.length)));
      b.style.blockSize = Math.max(14, 100 * Math.max(...part)) + '%';
    }));
    play();
  }};
}
export default function ({data, parentElement}) {
  let chip = chips.get(parentElement);
  if (!chip) chips.set(parentElement, chip = make(parentElement));
  chip.load(data);
  return () => { chip.stop(); chips.delete(parentElement); };
}
"""


def as_url(sound: bytes) -> str:
    return f"data:audio/mpeg;base64,{base64.b64encode(sound).decode()}"


def say(sound: bytes, key: str) -> None:
    """Play one clip. The spark moves with the voice."""
    chip = st.components.v2.component("voice_chip", html=HTML, css=CSS, js=JS)
    chip(key=f"voice-{key}", data={"id": hashlib.sha256(sound).hexdigest()[:16], "sound": as_url(sound)})
