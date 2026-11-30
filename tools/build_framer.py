#!/usr/bin/env python3
"""Build the Framer code component (framer/GpayCaseStudy.tsx) from site/index.html.

The page's own top nav and footer are left out: the Framer Navigation Bar and footer take over.
CSS is scoped to .gpc-in; width media queries become container queries on the component, and vw becomes cqw.
The bottom section bar is position:fixed, so it renders outside the size container (in .gpc-barw).
Images point at copies uploaded to Framer (tools/framer_assets.json maps a/... paths to framerusercontent ids).

Usage: python3 tools/build_framer.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = (ROOT / "site/index.html").read_text()
ASSETS = json.loads((ROOT / "tools/framer_assets.json").read_text())
OUT = ROOT / "framer/GpayCaseStudy.tsx"
SCOPE = ".gpc-in"
CONTAINER = "gpc"


def url(path: str) -> str:
    return "https://framerusercontent.com/images/" + ASSETS[path]


# ---------------------------------------------------------------- split the page
css = re.search(r"<style>(.*?)</style>", SRC, re.S).group(1)
body = re.search(r"<body>(.*?)<script>", SRC, re.S).group(1)
js = re.search(r"<script>(.*?)</script>", SRC, re.S).group(1)
font_url = re.search(r'<link href="(https://fonts.googleapis.com/css2[^"]+)"', SRC).group(1)

# ---------------------------------------------------------------- CSS
keyframes = set(re.findall(r"@keyframes\s+([\w-]+)", css))


def split_selectors(sel: str):
    out, depth, cur = [], 0, ""
    for ch in sel:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return [s.strip() for s in out if s.strip()]


def scope_selector(sel: str):
    if re.match(r"body::-webkit-scrollbar", sel):
        return None
    m = re.match(r"^(:root|html|body)(?![\w-])", sel)
    if m:
        return SCOPE + sel[m.end():]
    return f"{SCOPE} {sel}"


def rename_anims(decls: str) -> str:
    def fix(m):
        val = m.group(2)
        for k in keyframes:
            val = re.sub(rf"(?<![\w-]){re.escape(k)}(?![\w-])", f"gpc-{k}", val)
        return m.group(1) + val

    return re.sub(r"(animation(?:-name)?\s*:)([^;}]*)", fix, decls)


def parse_blocks(s: str):
    """Yield (prelude, body) for each top-level block in s."""
    i, n = 0, len(s)
    while i < n:
        j = s.find("{", i)
        if j < 0:
            break
        prelude = s[i:j].strip()
        depth, k = 1, j + 1
        while k < n and depth:
            if s[k] == "{":
                depth += 1
            elif s[k] == "}":
                depth -= 1
            k += 1
        yield prelude, s[j + 1:k - 1]
        i = k


def vw_to_cqw(text: str) -> str:
    return re.sub(r"(\d)vw\b", r"\1cqw", text)


def conv_rules(s: str, in_container: bool):
    out = []
    for prelude, block in parse_blocks(s):
        if prelude.startswith("@keyframes"):
            name = prelude.split()[1]
            out.append(f"@keyframes gpc-{name}{{{block}}}")
        elif prelude.startswith("@media"):
            q = prelude[len("@media"):].strip()
            if "width" in q:
                inner = conv_rules(block, True)
                out.append(f"@container {CONTAINER} {q}{{{inner}}}")
                # the fixed bottom bar lives outside the container: keep a viewport query for its rules
                bar = [f"{p}{{{b}}}" for p, b in parse_blocks(block) if ".bbar" in p]
                if bar:
                    out.append(f"@media {q}{{{conv_rules(''.join(bar), False)}}}")
            else:
                out.append(f"@media {q}{{{conv_rules(block, in_container)}}}")
        else:
            sels = [x for x in (scope_selector(x) for x in split_selectors(prelude)) if x]
            if not sels:
                continue
            decl = rename_anims(block)
            if ".bbar" not in prelude:
                decl = vw_to_cqw(decl)
            out.append(",".join(sels) + "{" + decl + "}")
    return "".join(out)


css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
css_out = conv_rules(css, False)
# component overrides: Framer's nav bar sits above the hero, so the hero no longer clears a floating nav
css_out += (
    f"{SCOPE}{{position:relative;width:100%;overflow-x:clip;text-align:left}}"
    f"{SCOPE} .hero{{padding-top:48px}}"
    f"{SCOPE} [id]{{scroll-margin-top:24px}}"
    ".gpc-barw{position:static!important;width:auto!important;height:0!important;overflow:visible!important;background:none!important}"
)

# ---------------------------------------------------------------- HTML
body = re.sub(r'<nav class="topnav".*?</nav>\s*', "", body, count=1, flags=re.S)
body = re.sub(r"<footer>.*?</footer>\s*", "", body, count=1, flags=re.S)
bar_m = re.search(r'<nav class="bbar".*?</nav></nav>', body, re.S)
bar_html = bar_m.group(0)
body = body.replace(bar_html, "")
body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
body = vw_to_cqw(body)
body = re.sub(r"\s*\n\s*", "\n", body).strip()


def sub_assets(text: str) -> str:
    return re.sub(r"(?<![\w/.])a/[\w/]+\.webp", lambda m: url(m.group(0)), text)


body = sub_assets(body)
css_out = sub_assets(css_out)

# ---------------------------------------------------------------- JS
js = js.strip()
assert js.startswith("{") and js.endswith("}")
# dynamic paths such as `a/rv/${img}.webp` look the file up in the asset map
js = re.sub(r"a/([\w/]*)\$\{([^}]+)\}\.webp", lambda m: "${__u('a/" + m.group(1) + "'+(" + m.group(2) + ")+'.webp')}", js)
js = sub_assets(js)
# hide the bottom bar once the case study has scrolled past (the Framer footer follows)
js = js.replace(
    "bb.classList.toggle('hide',scrollY<innerHeight*.5||",
    "bb.classList.toggle('hide',scrollY<innerHeight*.5||root.getBoundingClientRect().bottom<innerHeight*.7||",
)
assert "root.getBoundingClientRect().bottom" in js

asset_map = {k: url(k) for k in ASSETS}

TSX = f'''// @ts-nocheck
// Google Pay redesign case study (Human Computer Interaction, CS798H, IIT Kanpur).
// Generated by tools/build_framer.py from site/index.html in github.com/BbsvgFace/GPAY-redesign.
// Edit the site and rebuild, or edit the strings below directly in Framer.
// The page's own nav and footer are left out: the Framer Navigation Bar and footer take over.
// CSS is scoped to .gpc-in; width media queries became container queries on this component, and vw became cqw.
// Images are copies uploaded to Framer (framerusercontent.com).
import {{ useEffect, useRef }} from "react"
import {{ RenderTarget }} from "framer"

const FONT_URL: string = {json.dumps(font_url)}
const CSS: string = {json.dumps(css_out)}
const HTML: string = {json.dumps(body)}
const BAR: string = {json.dumps(bar_html)}
const ASSETS: Record<string, string> = {json.dumps(asset_map)}

function init(root: HTMLElement, bar: HTMLElement, onCanvas: boolean): () => void {{
    const ac = new AbortController()
    const dead = {{ v: false }}
    const obs: any[] = []
    const ivs: any[] = []
    const W: any = window
    const D: any = window.document
    const __u = (p: string) => ASSETS[p] || p
    const sig = (o?: any) => (typeof o === "object" && o ? {{ ...o, signal: ac.signal }} : {{ capture: !!o, signal: ac.signal }})
    const addEventListener = (t: string, f: any, o?: any) => W.addEventListener(t, f, sig(o))
    const requestAnimationFrame = (f: any) => (dead.v ? 0 : W.requestAnimationFrame((t: number) => {{ if (!dead.v) f(t) }}))
    const cancelAnimationFrame = (id: any) => W.cancelAnimationFrame(id)
    const setTimeout = (f: any, ms?: number) => W.setTimeout(() => {{ if (!dead.v) f() }}, ms)
    const clearTimeout = (id: any) => W.clearTimeout(id)
    const setInterval = (f: any, ms?: number) => {{ const id = W.setInterval(() => {{ if (!dead.v) f() }}, ms); ivs.push(id); return id }}
    const clearInterval = (id: any) => W.clearInterval(id)
    class IntersectionObserver extends W.IntersectionObserver {{ constructor(cb: any, o?: any) {{ super(cb, o); obs.push(this) }} }}
    class ResizeObserver extends W.ResizeObserver {{ constructor(cb: any) {{ super(cb); obs.push(this) }} }}
    // a full-screen map is position:fixed, which the size container would trap: lift the container while one is open
    const host: any = root.parentElement
    const mo = new W.MutationObserver(() => {{ if (host) host.style.containerType = root.querySelector(".map.full") ? "normal" : "inline-size" }})
    mo.observe(root, {{ subtree: true, attributes: true, attributeFilter: ["class"] }})
    obs.push(mo)
    const both = (s: string) => [...root.querySelectorAll(s), ...bar.querySelectorAll(s)]
    const document: any = {{
        documentElement: {{ get scrollHeight() {{ return root.getBoundingClientRect().bottom + W.scrollY }}, get clientWidth() {{ return root.clientWidth }} }},
        body: D.body,
        createElement: (t: string) => D.createElement(t),
        querySelector: (s: string) => root.querySelector(s) || bar.querySelector(s),
        querySelectorAll: (s: string) => both(s),
        getElementById: (id: string) => root.querySelector("#" + id) || bar.querySelector("#" + id),
        addEventListener: (t: string, f: any, o?: any) => D.addEventListener(t, f, sig(o)),
    }}
    const matchMedia = (q: string) => (onCanvas && /reduced-motion/.test(q) ? {{ matches: true }} : W.matchMedia(q))
    try {{
        {js}
    }} catch (err) {{
        console.error("[GpayCaseStudy]", err)
    }}
    return () => {{
        dead.v = true
        ac.abort()
        obs.forEach((o) => o.disconnect())
        ivs.forEach((id) => W.clearInterval(id))
        if (host) host.style.containerType = "inline-size"
        D.body.style.overflow = ""
    }}
}}

/**
 * @framerIntrinsicWidth 1200
 * @framerSupportedLayoutWidth any-prefer-fixed
 * @framerSupportedLayoutHeight auto
 */
export default function GpayCaseStudy(props: {{ style?: React.CSSProperties }}) {{
    const ref = useRef<HTMLDivElement>(null)
    const barRef = useRef<HTMLDivElement>(null)

    useEffect(() => {{
        const root = ref.current
        const bar = barRef.current
        if (!root || !bar) return
        return init(root, bar, RenderTarget.current() === RenderTarget.canvas)
    }}, [])

    const onCanvas = RenderTarget.current() === RenderTarget.canvas
    return (
        <div style={{{{ ...props.style, width: "100%" }}}}>
            <link rel="preconnect" href="https://fonts.googleapis.com" />
            <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="" />
            <link rel="stylesheet" href={{FONT_URL}} />
            <style dangerouslySetInnerHTML={{{{ __html: CSS }}}} />
            <div style={{{{ width: "100%", containerType: "inline-size", containerName: "{CONTAINER}" }} as React.CSSProperties}}>
                <div ref={{ref}} className="gpc-in" dangerouslySetInnerHTML={{{{ __html: HTML }}}} />
            </div>
            <div ref={{barRef}} className="gpc-in gpc-barw" style={{{{ display: onCanvas ? "none" : undefined }}}} dangerouslySetInnerHTML={{{{ __html: BAR }}}} />
        </div>
    )
}}
'''

OUT.parent.mkdir(exist_ok=True)
OUT.write_text(TSX)
print(f"wrote {OUT.relative_to(ROOT)} ({len(TSX):,} bytes)")
