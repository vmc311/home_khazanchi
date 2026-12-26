"""CSS glass for Streamlit. The values come from DESIGN.md."""
import streamlit as st

LIGHT = ("--top:#E6F7F5;--mid:#A9DEDC;--deep:#5DB8BF;--pane:rgba(255,255,255,.74);"
         "--glass:rgba(255,255,255,.46);--solid:#F1FAF9;--ink:#04262D;--muted:#33565C;"
         "--line:rgba(4,38,45,.14);--rim:rgba(255,255,255,.85);--link:#00535F;--on-link:#fff;"
         "--glow:rgba(255,255,255,.8)")
DARK = ("--top:#0B5560;--mid:#06363F;--deep:#021B21;--pane:rgba(3,34,41,.72);"
        "--glass:rgba(3,34,41,.5);--solid:#07333B;--ink:#EAF7F6;--muted:#A9C9CB;"
        "--line:rgba(234,247,246,.16);--rim:rgba(234,247,246,.34);--link:#8FE0E3;"
        "--on-link:#04262D;--glow:rgba(143,224,227,.22)")

CSS = """
.stApp{background:
  radial-gradient(60rem 30rem at 85% -6rem,var(--glow),transparent 65%),
  linear-gradient(180deg,var(--top),var(--mid) 46%,var(--deep)) fixed}
.stApp header{background:none}
.stMainBlockContainer{max-inline-size:38rem;padding:1.5rem 20px 8.5rem}
h1{font-size:1.75rem!important;font-weight:750!important;letter-spacing:-.02em;padding:0!important}
h2,h3,h4{font-size:1.5rem!important;font-weight:650!important;letter-spacing:-.01em;padding:0!important}
.stCaptionContainer,.stCaptionContainer p,small{font-size:.9375rem!important;color:var(--muted)!important;opacity:1!important}

[data-testid=stDialog] h2{padding:4px 0 8px!important}
[data-testid=stDialog] [role=dialog]>h2,[data-testid=stDialog] header{padding-inline:24px!important}

/* panes: forms, bordered boxes, expanders and the keyed boxes */
[data-testid=stForm],[data-testid=stExpander] details,[class*="st-key-pane"]{
  background:var(--pane);-webkit-backdrop-filter:blur(20px);backdrop-filter:blur(20px);
  border:1px solid var(--rim)!important;border-radius:28px!important;padding:20px}
[data-testid=stExpander] details{padding:4px 8px}
.stButton button,.stDownloadButton button,.stFormSubmitButton button{min-block-size:48px;font-weight:600}
button[kind=primary],button[kind=primaryFormSubmit]{color:var(--on-link)!important}
button[kind=secondary],button[kind=secondaryFormSubmit]{background:var(--glass);border:1px solid var(--rim)}
:focus-visible{outline:3px solid var(--link)!important;outline-offset:2px}

/* tab bar: glass, always in reach of the thumb */
.st-key-page{position:fixed!important;z-index:99;inset-inline:0;margin-inline:auto;
  inset-block-end:calc(14px + env(safe-area-inset-bottom));inline-size:min(100vw - 24px,32rem)!important;max-inline-size:none!important}
.st-key-page>div,.st-key-page .stButtonGroup{inline-size:100%!important}
.st-key-page [data-testid=stWidgetLabel]{display:none}
.st-key-page [role=radiogroup],.st-key-page [data-testid=stButtonGroup]>div{
  display:flex;flex-wrap:nowrap;inline-size:100%;gap:0;padding:4px;border-radius:9999px;
  background:var(--glass);-webkit-backdrop-filter:blur(24px) saturate(1.5);
  backdrop-filter:blur(24px) saturate(1.5);
  box-shadow:inset 0 1px 0 var(--rim),inset 0 0 0 1px var(--line),0 8px 32px rgba(4,38,45,.2)}
.st-key-page [data-testid=stButtonGroup]>div>div{display:contents}
.st-key-page button{flex:1 1 0;min-inline-size:0;min-block-size:56px;padding:4px 0;border:0!important;
  border-radius:9999px!important;background:none;color:var(--ink)}
.st-key-page button[aria-checked=true],.st-key-page button[kind$=Active]{background:var(--pane);color:var(--ink)}
.st-key-page button>div,.st-key-page button span[data-has-shortcut]{display:flex;flex-direction:column;
  align-items:center;justify-content:center;gap:0;inline-size:100%}
.st-key-page button [data-testid=stIconMaterial]{font-size:1.5rem;line-height:1.1;margin:0}
.st-key-page button p{font-size:.875rem;font-weight:550;line-height:1.25;color:var(--ink);overflow:visible;text-overflow:clip}
.st-key-page button[aria-checked=true] p,.st-key-page button[kind$=Active] p{font-weight:700}

/* entry rows: one button for each row, shop and amount on one line */
[class*="st-key-pane-rows"]{gap:0!important;padding:8px 18px!important}
[class*="st-key-pane-rows"] .stElementContainer{inline-size:100%}
[class*="st-key-pane-rows"] .stButton button{inline-size:100%;border:0;border-radius:14px;background:none;
  padding:10px 4px;min-block-size:60px;justify-content:flex-start;text-align:start}
[class*="st-key-pane-rows"] .stElementContainer+.stElementContainer .stButton button{border-block-start:1px solid var(--line);border-radius:0}
[class*="st-key-pane-rows"] .stButton,[class*="st-key-pane-rows"] .stButton>div{inline-size:100%}
[class*="st-key-pane-rows"] .stButton button>div,[class*="st-key-pane-rows"] .stButton button span[data-has-shortcut]{
  display:flex;align-items:center;inline-size:100%;justify-content:flex-start;gap:12px}
[class*="st-key-pane-rows"] .stButton button span[data-has-shortcut]>span:first-child{flex:none;color:var(--link)}
[class*="st-key-pane-rows"] [data-testid=stMarkdownContainer]{flex:1;min-inline-size:0}
[class*="st-key-pane-rows"] button p{color:var(--ink)}
[class*="st-key-pane-rows"] button p{display:grid;grid-template-columns:minmax(0,1fr) auto;column-gap:12px;line-height:1.35}
[class*="st-key-pane-rows"] button p strong{font-weight:650;overflow-wrap:anywhere}
[class*="st-key-pane-rows"] button p em{font-style:normal;font-weight:650;font-variant-numeric:tabular-nums;white-space:nowrap}
[class*="st-key-pane-rows"] button p small,[class*="st-key-pane-rows"] button p>span{grid-column:1/-1;font-weight:500;color:var(--muted);font-size:.9375rem}

/* the other switches: joined, on one line, on a glass track */
.stButtonGroup [role=radiogroup]{flex-wrap:nowrap;max-inline-size:100%}
.stButtonGroup [role=radiogroup] button{min-block-size:48px;padding-inline:12px}
.stButtonGroup button[aria-checked=true] p{font-weight:700}

/* small rows that must not stack on a phone */
[class*="st-key-line"] [data-testid=stHorizontalBlock]{flex-wrap:nowrap;align-items:center;gap:8px}
[class*="st-key-line"] [data-testid=stColumn]{min-inline-size:0}
.amount{font-size:clamp(2.75rem,2rem + 4vw,3.5rem);font-weight:700;line-height:1;letter-spacing:-.03em;font-variant-numeric:tabular-nums}
.pair{display:flex;justify-content:space-between;gap:12px;align-items:baseline}
.pair b{font-variant-numeric:tabular-nums;white-space:nowrap;font-weight:650}
.meter{block-size:8px;border-radius:8px;background:var(--line);overflow:hidden;margin-block:6px 4px}
.meter i{display:block;block-size:100%;background:var(--link);border-radius:8px}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
@media (prefers-reduced-transparency:reduce),(prefers-contrast:more){
  [data-testid=stForm],[data-testid=stExpander] details,[class*="st-key-pane"],
  .st-key-page [role=radiogroup]{background:var(--solid);-webkit-backdrop-filter:none;backdrop-filter:none}}
"""


def scroll_up(page: str) -> None:
    """Streamlit keeps the scroll position, so a new page would open half way down."""
    st.html(f"<span data-page='{page}'></span><script>"
            "document.querySelector('[data-testid=stMain]')?.scrollTo(0,0)</script>",
            unsafe_allow_javascript=True)


def apply() -> None:
    dark = st.context.theme.type == "dark"
    st.html(f"<style>:root{{{DARK if dark else LIGHT}}}{CSS}</style>")
