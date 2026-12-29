"""CSS glass for Streamlit. The values come from DESIGN.md."""
import streamlit as st

from ui import draw_deals, draw_review, draw_savings, parts, signals
from ui.voice import MASK

LIGHT = ("--top:#F1F1F2;--deep:#E3E3E5;--notch:#E9E9EA;--pane:#FCFCFC;--glass:rgba(252,252,252,.55);"
         "--solid:#FFFFFF;--ink:#232325;--muted:#5C5C61;--faint:#7C7C82;--line:rgba(35,35,37,.12);"
         "--off:#D3D3D6;--rim:rgba(255,255,255,.95);--shade:rgba(35,35,37,.10);--link:#232325;"
         "--button:#2B2B2D;--on-button:#FFFFFF;--good:#00B040;--goodtext:#096B32;"
         "--calfoot:#E6E7EC;--caledge:#C9CAD1;--gold:#A66A00;--on-gold:#F7BD31")
DARK = ("--top:#202022;--deep:#131314;--notch:#19191B;--pane:#2A2A2D;--glass:rgba(50,50,54,.55);"
        "--solid:#232326;--ink:#F4F4F5;--muted:#B4B4B9;--faint:#8E8E94;--line:rgba(244,244,245,.15);"
        "--off:#47474B;--rim:rgba(255,255,255,.14);--shade:rgba(0,0,0,.35);--link:#F4F4F5;"
        "--button:#F4F4F5;--on-button:#1B1B1D;--good:#2FD267;--goodtext:#5BE08A;"
        "--calfoot:#232326;--caledge:#161618;--gold:#F7BD31;--on-gold:#A66A00")

CSS = """
.stApp{background:linear-gradient(180deg,var(--top),var(--deep)) fixed;color:var(--ink)}
.stApp header{background:none}
.stMainBlockContainer{max-inline-size:38rem;padding:calc(1.5rem + var(--drop,0px)) 20px calc(136px + var(--lift,0px) + env(safe-area-inset-bottom))}
h1{font-size:1.75rem!important;font-weight:750!important;letter-spacing:-.02em;padding:0!important}
h2,h3,h4{font-size:1.5rem!important;font-weight:650!important;letter-spacing:-.01em;padding:0!important}
[data-testid=stCaptionContainer],[data-testid=stCaptionContainer] p,small{font-size:.9375rem!important;color:var(--muted)!important;opacity:1!important}

[data-testid=stDialog] h2{padding:20px 0 8px!important}
[data-testid=stDialog] [role=dialog]>h2,[data-testid=stDialog] header{padding-inline:24px!important}

/* panes: forms, bordered boxes, expanders and the keyed boxes */
[data-testid=stForm],[data-testid=stExpander] details,[class*="st-key-pane"]{
  background:var(--pane);border:1px solid var(--rim)!important;border-radius:28px!important;padding:20px;
  box-shadow:0 1px 1px var(--shade),0 10px 26px var(--shade)}
[data-testid=stExpander] details{padding:4px 8px}
.stCaptionContainer a,.stCaptionContainer a *,[data-testid=stCaptionContainer] a,[data-testid=stCaptionContainer] a *{color:var(--ink)!important;text-decoration:underline}
.stLinkButton a{min-block-size:48px;font-weight:600;color:var(--ink)!important;background:var(--pane)!important;
  border:1px solid var(--rim)!important;box-shadow:0 1px 1px var(--shade),0 4px 12px var(--shade)}
.stButton button,.stDownloadButton button,.stFormSubmitButton button{min-block-size:48px;font-weight:600}
button[kind=primary],button[kind=primaryFormSubmit]{background:var(--button)!important;border:0!important;
  color:var(--on-button)!important;box-shadow:inset 0 1px 0 rgba(255,255,255,.18),0 8px 18px var(--shade)}
button[kind=secondary],button[kind=secondaryFormSubmit],.stDownloadButton button{background:var(--pane);
  border:1px solid var(--rim);box-shadow:0 1px 1px var(--shade),0 4px 12px var(--shade)}

/* the microphone is a gold coin */
[data-testid=stAudioInput]>div{background:var(--pane)!important;border:1px solid var(--rim)!important;border-radius:9999px!important;
  min-block-size:84px;padding-inline:12px 20px!important;box-shadow:0 1px 1px var(--shade),0 10px 26px var(--shade)}
[data-testid=stAudioInputActionButton]{inline-size:60px!important;min-inline-size:60px!important;block-size:60px!important;flex:none!important;display:grid;place-items:center;padding:0!important;border-radius:50%!important;
  background:radial-gradient(circle at 35% 25%,#FFE08A,#F7BD31 55%,#E09A14)!important;color:#4A2B00!important;
  box-shadow:inset 0 0 0 4px #F7BD31,inset 0 0 0 5px #D8930F,0 3px 0 #B87408,0 8px 16px var(--shade)}
[data-testid=stAudioInputActionButton] *{color:#4A2B00!important}
[data-testid=stAudioInputActionButton] svg{inline-size:26px!important;block-size:26px!important}
[data-testid=stAudioInput]:has([aria-label="Stop recording"])::after{content:"Listening. Tap the coin when you finish.";
  display:block;margin-block-start:10px;font-weight:650;color:var(--ink)}
/* listening: rings leave the coin */
[data-testid=stAudioInputActionButton][aria-label="Stop recording"]{position:relative;overflow:visible!important}
[data-testid=stAudioInputActionButton][aria-label="Stop recording"]::before,
[data-testid=stAudioInputActionButton][aria-label="Stop recording"]::after{content:"";position:absolute;inset:0;border-radius:50%;
  border:3px solid #F7BD31;pointer-events:none;animation:hear 1.8s ease-out infinite}
[data-testid=stAudioInputActionButton][aria-label="Stop recording"]::after{animation-delay:.9s}
@keyframes hear{0%{opacity:.8;transform:scale(1)}100%{opacity:0;transform:scale(1.6)}}
/* thinking: the spark breathes and light runs over the words */
[data-testid=stSpinner]>div{display:flex;align-items:center;gap:12px}
[data-testid=stSpinner] span:has(>[data-testid=stSpinnerIcon]){display:none!important}
[data-testid=stSpinner]>div::before{content:"";flex:none;inline-size:24px;block-size:24px;background:#E0A11C;
  -webkit-mask:MASK center/contain no-repeat;mask:MASK center/contain no-repeat;animation:think 1.6s ease-in-out infinite}
[data-testid=stSpinner] p{font-weight:600;color:transparent!important;background:linear-gradient(100deg,var(--muted) 40%,var(--gold) 50%,var(--muted) 60%) 0/250% 100%;
  -webkit-background-clip:text;background-clip:text;animation:shine 1.8s linear infinite}
@keyframes think{0%,100%{transform:scale(.7) rotate(0)}50%{transform:scale(1.1) rotate(90deg)}}
@keyframes shine{from{background-position:100% 0}to{background-position:0 0}}
/* the spark on a button or a box where Sarvam does the work */
[class*="st-key-ai-"] :is(button [data-testid=stIconMaterial],summary [data-testid=stExpanderIcon]){color:var(--gold)!important}
[class*="st-key-ai-"] button[kind=primary] [data-testid=stIconMaterial]{color:var(--on-gold)!important}
.st-key-line-top .by{margin-block-start:2px}
.st-key-line-top [data-testid=stColumn] [data-testid=stVerticalBlock]{gap:2px}
.st-key-pane-ticket{overflow:clip}
:focus-visible{outline:3px solid var(--link)!important;outline-offset:2px}

/* tab bar: glass, always in reach of the thumb */
.st-key-page{position:fixed!important;z-index:99;inset-inline:0;margin-inline:auto;
  inset-block-end:calc(14px + var(--lift,0px) + env(safe-area-inset-bottom));inline-size:min(100vw - 24px,32rem)!important;max-inline-size:none!important}
/* the page fades out behind the bar, so no half line shows above or below it */
.st-key-page::before{content:"";position:fixed;z-index:-1;inset-inline:0;inset-block-end:0;pointer-events:none;
  block-size:calc(116px + var(--lift,0px) + env(safe-area-inset-bottom));background:linear-gradient(180deg,transparent,var(--deep) 42%)}
.st-key-page>div,.st-key-page .stButtonGroup{inline-size:100%!important}
.st-key-page [data-testid=stWidgetLabel]{display:none}
.st-key-page [role=radiogroup],.st-key-page [data-testid=stButtonGroup]>div{
  display:flex;flex-wrap:nowrap;inline-size:100%;gap:0;padding:4px;border-radius:9999px;
  background:var(--glass)!important;-webkit-backdrop-filter:blur(24px) saturate(1.5);
  backdrop-filter:blur(24px) saturate(1.5);
  box-shadow:inset 0 1px 0 var(--rim),inset 0 0 0 1px var(--line),0 8px 32px rgba(4,38,45,.2)}
.st-key-page [data-testid=stButtonGroup]>div>div{display:contents}
.st-key-page button{flex:1 1 0;min-inline-size:0;min-block-size:56px!important;padding:4px 0!important;border:0!important;
  border-radius:9999px!important;background:none;color:var(--ink)}
.st-key-page button[aria-checked=true],.st-key-page button[kind$=Active]{background:var(--button);color:var(--on-button)}
.st-key-page button>div,.st-key-page button span[data-has-shortcut]{display:flex;flex-direction:column;
  align-items:center;justify-content:center;gap:0;inline-size:100%}
/* Streamlit gives each icon a 16px box, so a larger icon is cut or off centre: size the box too */
.st-key-page button span:has(>[data-testid=stIconMaterial]),.st-key-page button [data-testid=stIconMaterial]{
  font-size:1.5rem;line-height:1;inline-size:1.5rem;block-size:1.5rem;flex:none;margin:0;overflow:visible}
.st-key-page button p{font-size:.875rem;font-weight:550;line-height:1.2;margin:2px 0 0;color:var(--ink);overflow:visible;text-overflow:clip}
.st-key-page button[aria-checked=true] p,.st-key-page button[kind$=Active] p,.st-key-page button[aria-checked=true] *{font-weight:700;color:var(--on-button)}

@media (max-width:360px){.st-key-page{inline-size:calc(100vw - 8px)!important}
  .st-key-page button p{letter-spacing:-.03em}}
/* the family's own page: one round button at the top */
.st-key-line-top [data-testid=stColumn]:not(:first-child){flex:0 0 48px!important;min-inline-size:48px!important}
.st-key-line-top .stHeading [data-testid=stMarkdownContainer]{margin:0}  /* else the name sits below the middle */
:is(.st-key-profile,.st-key-help) button{inline-size:48px;min-inline-size:48px;block-size:48px;padding:0!important;border-radius:50%!important}
:is(.st-key-profile,.st-key-help) button p{position:absolute;inline-size:1px;block-size:1px;overflow:hidden;clip-path:inset(50%)}
:is(.st-key-profile,.st-key-help) button span{gap:0}
:is(.st-key-profile,.st-key-help) button span:has(>[data-testid=stIconMaterial]),:is(.st-key-profile,.st-key-help) button [data-testid=stIconMaterial]{
  font-size:1.75rem;line-height:1;inline-size:1.75rem;block-size:1.75rem;flex:none;margin:0}
.st-key-line-demo{flex-wrap:nowrap!important;justify-content:space-between}
.st-key-line-demo .stElementContainer:first-child{flex:1 1 0;min-inline-size:0}
.st-key-line-demo button{white-space:nowrap}

/* a new page rises into place once; its container is new, so a tap inside it does not repeat this */
[class*="st-key-screen-"],[class*="st-key-part-"],[class*="st-key-saving-"],[class*="st-key-view-"]{
  animation:enter .24s cubic-bezier(.22,1,.36,1)}
@keyframes enter{from{opacity:0;transform:translateY(8px)}}
button{transition:transform .16s cubic-bezier(.22,1,.36,1),opacity .16s!important}
button:active:not(:disabled){transform:scale(.97)}

/* messages are paper too: the words carry the meaning, not a color */
[data-testid=stAlert] [data-testid=stAlertContainer]{background:var(--pane)!important;color:var(--ink)!important;
  border:1px solid var(--line)!important;border-radius:20px!important}
[data-testid=stAlert] *{color:var(--ink)!important}

/* entry rows: one button for each row, shop and amount on one line */
[class*="st-key-pane-rows"]{gap:0!important;padding:8px 18px!important}
[class*="st-key-pane-rows"] .stElementContainer{inline-size:100%}
[class*="st-key-pane-rows"] .stButton button{inline-size:100%;border:0;border-radius:14px;background:none;box-shadow:none;
  padding:10px 4px;min-block-size:60px;justify-content:flex-start;text-align:start}
[class*="st-key-pane-rows"] .stElementContainer+.stElementContainer .stButton button{border-block-start:1px solid var(--line);border-radius:0}
[class*="st-key-pane-rows"] .stButton,[class*="st-key-pane-rows"] .stButton>div{inline-size:100%}
[class*="st-key-pane-rows"] .stButton button>div,[class*="st-key-pane-rows"] .stButton button span[data-has-shortcut]{
  display:flex;align-items:center;inline-size:100%;justify-content:flex-start;gap:12px}
[class*="st-key-pane-rows"] .stButton button span[data-has-shortcut]>span:first-child{flex:none;color:var(--ink);font-size:1.625rem}
[class*="st-key-pane-rows"] [data-testid=stMarkdownContainer]{flex:1;min-inline-size:0}
[class*="st-key-pane-rows"] button p{color:var(--ink)}
[class*="st-key-pane-rows"] button p{display:grid;grid-template-columns:minmax(0,1fr) auto;column-gap:12px;line-height:1.35}
[class*="st-key-pane-rows"] button p strong{font-weight:650;overflow-wrap:anywhere}
[class*="st-key-pane-rows"] button p em{font-style:normal;font-weight:650;font-variant-numeric:tabular-nums;white-space:nowrap}
[class*="st-key-pane-rows"] button p small,[class*="st-key-pane-rows"] button p>span{grid-column:1/-1;font-weight:500;color:var(--muted);font-size:.9375rem}

/* the other switches: joined, on one line, with a dark pill on the chosen part */
.stButtonGroup [role=radiogroup]{flex-wrap:nowrap;max-inline-size:100%}
.stButtonGroup [role=radiogroup] button{min-block-size:48px;padding-inline:12px}
.stButtonGroup button{border:0!important;background:none!important;border-radius:9999px!important;color:var(--muted)}
.stButtonGroup [role=radiogroup]{background:var(--pane);border-radius:9999px;padding:4px;inline-size:fit-content;
  box-shadow:0 1px 1px var(--shade),0 4px 12px var(--shade)}
.stButtonGroup button[aria-checked=true]{background:var(--button)!important}
.stButtonGroup button[aria-checked=true] p{font-weight:700;color:var(--on-button)}

/* the week ticket: seven days on one line */
.st-key-week,.st-key-week .stButtonGroup{inline-size:100%!important}
.st-key-week [role=radiogroup]{inline-size:100%;box-shadow:none;padding:0;background:none}
.st-key-week button{flex:1 1 0;min-inline-size:0;padding:8px 0!important;border-radius:16px!important;min-block-size:84px!important}
.st-key-week button p{display:grid;justify-items:center;gap:2px;font-size:.9375rem;line-height:1.2}
.st-key-week button strong{font-size:1.25rem;font-weight:650;color:var(--ink);font-variant-numeric:tabular-nums}
.st-key-week button[aria-checked=true] strong{color:var(--on-button)}
.st-key-week button[aria-checked=true] small,.st-key-week button[aria-checked=true] p>span{color:var(--good)!important}

/* small rows that must not stack on a phone */
[class*="st-key-line"] [data-testid=stHorizontalBlock]{flex-wrap:nowrap;align-items:center;gap:8px}
[class*="st-key-line"] [data-testid=stColumn]{min-inline-size:0}
.pair{display:flex;justify-content:space-between;gap:12px;align-items:baseline}
.pair b{font-variant-numeric:tabular-nums;white-space:nowrap;font-weight:650}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}
  [data-testid=stSpinner] p{color:var(--muted)!important;background:none}}
@media (prefers-reduced-transparency:reduce),(prefers-contrast:more){
  [data-testid=stForm],[data-testid=stExpander] details,[class*="st-key-pane"],
  .st-key-page [role=radiogroup]{background:var(--solid)!important;-webkit-backdrop-filter:none!important;backdrop-filter:none!important}}
"""


def scroll_up(page: str) -> None:
    """Streamlit keeps the scroll position, so a new page would open half way down."""
    st.html(f"<span data-page='{page}'></span><script>"
            "document.querySelector('[data-testid=stMain]')?.scrollTo(0,0)</script>",
            unsafe_allow_javascript=True)


# On a phone, Streamlit's host draws its badges over the corners of the page
BADGES = """@media (max-width:40em){:root{--lift:46px;--drop:34px}}"""


def apply() -> None:
    dark = st.context.theme.type == "dark"
    st.html(f"<style>:root{{{DARK if dark else LIGHT}}}{CSS.replace("MASK", MASK)}{"" if st.context.is_embedded else BADGES}{parts.CSS}"
            f"{draw_review.CSS}{draw_savings.CSS}{draw_deals.CSS}{signals.CSS}</style>")
