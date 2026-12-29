"""The spoken review with captions. Each line is one clip, so the captions need no guessed times."""
import hashlib
from pathlib import Path

import streamlit as st

import config
from core import sarvam, lang
from ui import signals
from ui.common import Book, sarvam_call
from ui.parts import COIN
from ui.voice import ORB_CSS, VOICE_JS, as_url

state = st.session_state
DEMO_AUDIO = Path(__file__).parent.parent / "assets" / "audio"
# the card that a line is about: its picture, and the key of its container on the Review page
CARDS = {"win": (COIN, "pane-win"), "extra": (signals.UP, "pane-hero"), "step": ("", "pane-step")}

# The place of the player on the page, and .spoken for its cards, are in ui/draw_review.py.
HTML = """
<section class="box" aria-label="Spoken review">
  <div class="now"><span class="orb" aria-hidden="true"><span class="card"></span></span>
    <div aria-live="off"><p class="ta" lang="ta"></p><p class="en"></p></div></div>
  <p class="note" role="status"></p>
  <ol class="lines" hidden></ol>
  <div class="bar" aria-hidden="true"></div>
  <div class="keys">
    <button class="play" type="button">Pause</button>
    <button class="cc" type="button" aria-pressed="true" aria-label="Captions">CC</button>
    <button class="all" type="button" aria-expanded="false">All lines</button>
    <button class="close" type="button">Close</button>
  </div>
</section>
"""
CSS = ORB_CSS + """
:host{display:block}
*{box-sizing:border-box}
[hidden]{display:none!important}
.box{background:var(--pane);color:var(--ink);border:1px solid var(--line);border-radius:28px;padding:16px;
  box-shadow:0 12px 40px rgba(0,0,0,.28);font-family:inherit}
.now{display:flex;gap:14px;align-items:flex-start;min-block-size:7.5rem}
.now>div{flex:1;min-inline-size:0}
.card:empty{display:none}
.now .orb{inline-size:52px;block-size:52px;margin:4px}
.card{position:absolute;inset-block-end:-6px;inset-inline-end:-6px}
.card img{display:block;inline-size:24px;block-size:24px}
p{margin:0;overflow-wrap:anywhere}
.ta{font-size:1.25rem;font-weight:600;line-height:1.6;letter-spacing:0}
.en{font-size:1rem;line-height:1.45;color:var(--muted);margin-block-start:4px}
.note{font-size:.9375rem;color:var(--muted)}
.note:not(:empty){padding-block-start:6px}
.bar{display:flex;gap:4px;margin-block:12px 8px}
.bar i{flex:1;block-size:4px;border-radius:4px;background:var(--off)}
.bar i.on{background:#3a74c9}
.keys{display:flex;gap:6px}
button{font:600 .9375rem/1.3 inherit;font-family:inherit;color:var(--ink);background:none;cursor:pointer}
.keys button{flex:1 1 auto;min-block-size:48px;padding:0 10px;border:1px solid var(--line);border-radius:999px;white-space:nowrap}
.keys .play{background:var(--button);color:var(--on-button);border-color:transparent;min-inline-size:5.5rem}
.keys .cc[aria-pressed=true]{background:var(--off);text-decoration:underline;text-decoration-thickness:3px;text-underline-offset:4px}
.lines{list-style:none;margin:12px 0 0;padding:0;max-block-size:min(38vh,20rem);overflow:auto;overscroll-behavior:contain}
.lines button{display:block;inline-size:100%;min-block-size:48px;padding:10px 8px;border:0;border-block-start:1px solid var(--line);
  text-align:start;font-weight:500}
.lines button[aria-current=true]{font-weight:700;box-shadow:inset 4px 0 0 #3a74c9}
.lines span{display:block;line-height:1.6}
.lines small{display:block;font-size:.9375rem;color:var(--muted);line-height:1.4}
button:focus-visible{outline:3px solid var(--link);outline-offset:2px}
"""
JS = VOICE_JS + """
const players = new WeakMap();

function make(root, send) {
  const q = s => root.querySelector(s), box = q('.box'), sound = new Audio();
  const still = matchMedia('(prefers-reduced-motion:reduce)');
  const rest = pulse(q('.orb'), sound);
  let id = null, lines = [], at = 0, playing = false, timer = 0, lit = null;

  const light = () => {
    const key = playing || at ? lines[at]?.key : null;
    const card = key ? document.querySelector('.st-key-' + key) : null;
    if (lit && lit !== card) lit.classList.remove('spoken');
    lit = card;
    card?.classList.add('spoken');
    return card;
  };
  const show = () => {
    const now = lines[at];
    q('.ta').textContent = now.ta;
    q('.en').textContent = now.en;
    q('.card').innerHTML = now.icon;
    q('.play').textContent = playing ? 'Pause' : 'Play';
    box.dataset.at = at;
    box.dataset.playing = playing;
    root.querySelectorAll('.bar i').forEach((x, i) => x.classList.toggle('on', i <= at));
    root.querySelectorAll('.lines button').forEach((x, i) => x.setAttribute('aria-current', i === at));
    light();
  };
  // the page moves only if the player hides the card
  const follow = () => {
    const card = light();
    if (!card) return;
    const place = card.getBoundingClientRect(), top = box.getBoundingClientRect().top;
    if (place.top < 0 || place.bottom > top) {
      const page = document.querySelector('[data-testid=stMain]');
      const room = Math.max((top - place.height) / 2, 12);
      page?.scrollBy({top: place.top - room, behavior: still.matches ? 'auto' : 'smooth'});
    }
  };
  const halt = () => { clearTimeout(timer); sound.pause(); };
  const pause = text => { playing = false; halt(); q('.note').textContent = text || ''; show(); };
  const next = () => {
    if (at + 1 < lines.length) return play(at + 1);
    pause(); at = 0; show();
  };
  // a line without sound stays long enough to read, then the review goes on
  const silent = () => {
    sound.removeAttribute('src');
    q('.note').textContent = 'No sound for this line.';
    clearTimeout(timer);
    timer = setTimeout(next, Math.max(3000, lines[at].en.split(' ').length * 400));
  };
  const play = (i, again) => {
    halt();
    at = i; playing = true;
    q('.note').textContent = '';
    show(); follow();
    if (!lines[i].sound) return silent();
    if (!again) sound.src = lines[i].sound;
    sound.play().catch(e => {
      if (at !== i || !playing || e.name === 'AbortError') return;
      if (e.name === 'NotAllowedError') pause('Tap Play to hear it.'); else silent();
    });
  };
  sound.onended = () => playing && next();
  q('.play').onclick = () => playing ? pause()
    : play(at, sound.src && sound.currentTime > 0 && !sound.ended && sound.src === lines[at].sound);
  // the open list has the captions of all lines, so the large one steps back
  const captions = () => {
    const all = q('.all').getAttribute('aria-expanded') === 'true';
    q('.lines').hidden = !all;
    q('.now').hidden = all || q('.cc').getAttribute('aria-pressed') !== 'true';
  };
  q('.cc').onclick = () => {
    q('.cc').setAttribute('aria-pressed', q('.cc').getAttribute('aria-pressed') !== 'true');
    captions();
  };
  q('.all').onclick = () => {
    q('.all').setAttribute('aria-expanded', q('.lines').hidden);
    captions();
  };
  const stop = () => { playing = false; halt(); rest(); lit?.classList.remove('spoken'); lit = null; };
  q('.close').onclick = () => { stop(); send('closed', true); };

  return {stop, load(data) {
    if (data.id === id) return light();             // the page was drawn again: go on
    stop();
    id = data.id; lines = data.lines; at = 0;
    q('.bar').replaceChildren(...lines.map(() => document.createElement('i')));
    q('.lines').replaceChildren(...lines.map((x, i) => {
      const row = document.createElement('li'), button = document.createElement('button');
      const ta = document.createElement('span'), en = document.createElement('small');
      ta.lang = 'ta'; ta.textContent = x.ta; en.textContent = x.en;
      button.type = 'button'; button.onclick = () => play(i);
      button.append(ta, en); row.append(button);
      return row;
    }));
    if (data.start) play(0); else show();
  }};
}

export default function ({data, parentElement, setTriggerValue}) {
  let player = players.get(parentElement);
  if (!player) players.set(parentElement, player = make(parentElement, setTriggerValue));
  player.load(data);
  return () => { player.stop(); players.delete(parentElement); };       // another page: no sound
}
"""


def clip(script: str, book: Book | None = None) -> bytes | None:
    """The sound of one text. It is paid for once in a visit."""
    name = hashlib.sha256(f"{config.TTS_MODEL}{config.TTS_VOICE}{script}{'' if lang.current() == 'ta' else lang.current()}".encode()).hexdigest()
    ready = DEMO_AUDIO / f"{name[:24]}.mp3"
    if name not in state:
        sound = ready.read_bytes() if ready.exists() else sarvam_call(sarvam.speak, script, book=book)
        if sound:
            state[name] = sound
    return state.get(name)


def get_clips(lines: list[dict], book: Book, place) -> list[bytes | None]:
    """One clip for each line. After two failures in a row, the rest is not tried.

    place: holds one message at a time, not one for each line."""
    out = []
    for line in lines:
        failed = out[-2:] == [None, None]
        with place.container():
            out.append(None if failed else clip(line["ta"], book))
    if any(out):
        place.empty()
    return out


def listen(label: str, lines: list[dict], key: str, book: Book) -> None:
    """The button, then the player. The player stays open until the family closes it."""
    text = hashlib.sha256("".join(x["ta"] for x in lines).encode()).hexdigest()[:16]
    now = state.get("player")
    tapped = st.button(label, key=key, icon=":material/volume_up:")
    place = st.empty()                  # always here: if the player moved, it would start again
    if tapped:
        sounds = get_clips(lines, book, place)
        if not any(sounds):
            state.pop("player", None)
            st.caption("You can read it on the screen.")
            return
        now = state.player = {"text": text, "sounds": sounds, "turn": (now or {}).get("turn", 0) + 1}
    if now and now["text"] == text:
        draw(lines, now, tapped)


def draw(lines: list[dict], now: dict, start: bool) -> None:
    def row(line: dict, sound: bytes | None) -> dict:
        icon, card = CARDS.get(line["card"], ("", ""))
        return {"ta": sarvam.localise(line["ta"]) if sound else line["ta"], "en": line["en"], "icon": icon, "key": card,
                "sound": sound and as_url(sound)}
    # made here and not at import, because a component belongs to the server that runs now
    player = st.components.v2.component("review_player", html=HTML, css=CSS, js=JS)
    with st.container(key="player"):
        player(key="review-player", on_closed_change=lambda: state.pop("player", None),
               data={"id": f"{now['text']}-{now['turn']}", "start": start,
                     "lines": [row(*pair) for pair in zip(lines, now["sounds"])]})
