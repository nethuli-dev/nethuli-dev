"""
Builds the Tech Stack icon rows (assets/stack-*.svg). Each file is self-contained, so
nothing depends on an outside icon service.

Edit the CATS list below to add or remove tools, then run from the repo root:
    cd tools && npm install && cd ..
    python tools/build_stack.py
tag="learning" adds the orange dot, tag="star" adds the star.
"""
import json, os, re, sys
from xml.sax.saxutils import escape as e

HERE = os.path.dirname(os.path.abspath(__file__))
NM = os.environ.get("ICON_MODULES", os.path.join(HERE, "node_modules"))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "assets")
PER_ROW = 10
SI = {i["slug"] if "slug" in i else None: i for i in json.load(open(f"{NM}/simple-icons/data/simple-icons.json"))}
# simple-icons json may not carry slug for every entry; build by file name fallback
SI_HEX = {}
for i in json.load(open(f"{NM}/simple-icons/data/simple-icons.json")):
    slug = i.get("slug") or re.sub(r"[^a-z0-9]", "", i["title"].lower())
    SI_HEX[slug] = i["hex"]

MONO = "'JetBrains Mono','Fira Code','SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace"
TILE, GAP, LABEL_H = 64, 12, 22
_uid = [0]

def devicon(name, variant="original"):
    p = f"{NM}/devicon/icons/{name}/{name}-{variant}.svg"
    if not os.path.exists(p):
        p = f"{NM}/devicon/icons/{name}/{name}-plain.svg"
    s = open(p).read()
    vb = re.search(r'viewBox="([^"]+)"', s).group(1)
    inner = re.search(r"<svg[^>]*>(.*)</svg>", s, re.S).group(1)
    _uid[0] += 1
    pre = f"d{_uid[0]}"
    ids = set(re.findall(r'id="([^"]+)"', inner))
    for i in ids:
        inner = inner.replace(f'id="{i}"', f'id="{pre}{i}"').replace(f"#{i})", f"#{pre}{i})").replace(f'"#{i}"', f'"#{pre}{i}"')
    inner = re.sub(r"<title>.*?</title>", "", inner, flags=re.S)
    inner = re.sub(r'\s(?:sodipodi|inkscape|sketch|serif):[\w-]+="[^"]*"', "", inner)
    inner = re.sub(r"<(sodipodi|inkscape):[^>]*/>", "", inner)
    return vb, inner

def simple(slug, color=None):
    s = open(f"{NM}/simple-icons/icons/{slug}.svg").read()
    d = re.search(r'<path d="([^"]+)"', s).group(1)
    hexc = color or "#" + SI_HEX.get(slug, "E6EDF3")
    r, g, b = (int(hexc[i:i+2], 16) for i in (1, 3, 5))
    if 0.2126*r + 0.7152*g + 0.0722*b < 70:   # too dark on a dark tile
        hexc = "#E6EDF3"
    return "0 0 24 24", f'<path d="{d}" fill="{hexc}"/>'

# Generic glyphs for concepts / tools without a public icon (drawn here, not brand logos)
def glyph(kind, c):
    s = f'fill="none" stroke="{c}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"'
    g = {
        "db":     f'<ellipse cx="12" cy="5.5" rx="7.5" ry="3" {s}/><path d="M4.5 5.5v13c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3v-13M4.5 12c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3" {s}/>',
        "vec":    f'<ellipse cx="12" cy="5.5" rx="7.5" ry="3" {s}/><path d="M4.5 5.5v13c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3v-13" {s}/><circle cx="9" cy="12" r="1.3" fill="{c}"/><circle cx="15" cy="11" r="1.3" fill="{c}"/><circle cx="12" cy="16" r="1.3" fill="{c}"/><path d="M9 12l6-1-3 5z" fill="none" stroke="{c}" stroke-width="1"/>',
        "spark":  f'<path d="M12 2.5l2.2 6.3 6.3 2.2-6.3 2.2L12 19.5l-2.2-6.3L3.5 11l6.3-2.2z" {s}/><path d="M19 17.5l.8 2 2 .8-2 .8-.8 2-.8-2-2-.8 2-.8z" fill="{c}"/>',
        "bolt":   f'<path d="M13.5 2.5L5 13.5h6l-1 8 8.5-11h-6z" {s}/>',
        "rag":    f'<path d="M5 2.5h9l4 4v15H5z" {s}/><path d="M8 9h7M8 12.5h5" {s}/><circle cx="15.5" cy="16.5" r="3" {s}/><path d="M17.7 18.7l3 3" {s}/>',
        "agent":  f'<rect x="4" y="7" width="16" height="12" rx="3" {s}/><path d="M12 7V3.5" {s}/><circle cx="12" cy="3" r="1.2" fill="{c}"/><circle cx="9" cy="13" r="1.5" fill="{c}"/><circle cx="15" cy="13" r="1.5" fill="{c}"/><path d="M2 12v3M22 12v3" {s}/>',
        "prompt": f'<path d="M3.5 5.5a2 2 0 0 1 2-2h13a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H11l-5 4v-4h-.5a2 2 0 0 1-2-2z" {s}/><path d="M7.5 8l2.5 2-2.5 2M12 12h4" {s}/>',
        "cube":   f'<path d="M12 2.5l8.5 4.8v9.4L12 21.5l-8.5-4.8V7.3z" {s}/><path d="M3.5 7.3L12 12l8.5-4.7M12 12v9.5" {s}/>',
        "chart":  f'<path d="M4 20.5h16" {s}/><rect x="5.5" y="12" width="3" height="8" rx="0.8" fill="{c}"/><rect x="10.5" y="7" width="3" height="13" rx="0.8" fill="{c}" opacity=".8"/><rect x="15.5" y="3.5" width="3" height="16.5" rx="0.8" fill="{c}" opacity=".6"/>',
        "rest":   f'<path d="M8 3.5c-2 0-3 1-3 3v3c0 1.2-.8 2.5-2 2.5 1.2 0 2 1.3 2 2.5v3c0 2 1 3 3 3M16 3.5c2 0 3 1 3 3v3c0 1.2.8 2.5 2 2.5-1.2 0-2 1.3-2 2.5v3c0 2-1 3-3 3" {s}/><circle cx="9" cy="12" r="1" fill="{c}"/><circle cx="12" cy="12" r="1" fill="{c}"/><circle cx="15" cy="12" r="1" fill="{c}"/>',
        "sse":    f'<circle cx="5" cy="12" r="2" fill="{c}"/><path d="M9.5 7.5a6.5 6.5 0 0 1 0 9M13.5 4.5a11 11 0 0 1 0 15M17.5 2a14.5 14.5 0 0 1 0 20" {s}/>',
        "sql":    f'<ellipse cx="12" cy="5.5" rx="7.5" ry="3" {s}/><path d="M4.5 5.5v13c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3v-13" {s}/><text x="12" y="16.5" text-anchor="middle" font-family="{MONO}" font-size="6" font-weight="700" fill="{c}">SQL</text>',
        "foundry": f'<path d="M12 2.5l8.5 4.8v9.4L12 21.5l-8.5-4.8V7.3z" {s}/><path d="M12 7.5l1.3 3.2 3.2 1.3-3.2 1.3L12 16.5l-1.3-3.2L7.5 12l3.2-1.3z" fill="{c}"/>',
    }[kind]
    return "0 0 24 24", g

def I(label, src, *args, tag=None):
    return (label, src, args, tag)

CATS = [
 ("ai-ml", "Artificial Intelligence & Machine Learning", [
   I("Python", "dev", "python"), I("PyTorch", "dev", "pytorch"), I("TensorFlow", "dev", "tensorflow"),
   I("Scikit-learn", "dev", "scikitlearn"), I("Pandas", "si", "pandas", "#E70488"), I("NumPy", "dev", "numpy"),
   I("Matplotlib", "dev", "matplotlib"), I("OpenCV", "dev", "opencv"), I("Jupyter", "dev", "jupyter"),
   I("Colab", "dev", "googlecolab")]),
 ("genai", "Generative AI & LLM Engineering", [
   I("OpenAI API", "g", "spark", "#10A37F"), I("LangChain", "si", "langchain", "#1C9C8C"), I("LangGraph", "si", "langgraph", "#9F7AEA"),
   I("Groq", "g", "bolt", "#F55036"), I("Hugging Face", "dev", "huggingface"), I("Ollama", "si", "ollama"),
   I("RAG", "g", "rag", "#00F7FF"), I("AI Agents", "g", "agent", "#A78BFA"), I("Prompt Eng.", "g", "prompt", "#58A6FF"),
   I("ChromaDB", "g", "vec", "#FFDE2D"), I("Pinecone", "g", "vec", "#3FB950"), I("FAISS", "g", "vec", "#4C8BF5"),
   I("MS Foundry", "g", "foundry", "#3B9CFF", tag="learning")]),
 ("frontend", "Frontend Development", [
   I("React", "dev", "react"), I("React Router", "si", "reactrouter", "#F44250"), I("TypeScript", "dev", "typescript"),
   I("JavaScript", "dev", "javascript"), I("HTML5", "dev", "html5"), I("CSS3", "dev", "css3"),
   I("Tailwind", "dev", "tailwindcss"), I("Vite", "dev", "vite"), I("Flutter", "dev", "flutter")]),
 ("backend", "Backend Development", [
   I("Node.js", "dev", "nodejs"), I("Express.js", "si", "express"), I("FastAPI", "dev", "fastapi"),
   I("Fastify", "si", "fastify"), I("REST API", "g", "rest", "#58A6FF"), I("JWT Auth", "dev", "jwt")]),
 ("databases", "Databases & ORM", [
   I("PostgreSQL", "dev", "postgresql"), I("MongoDB", "dev", "mongodb"), I("MySQL", "si", "mysql", "#5D9BC9"),
   I("Prisma", "si", "prisma"), I("Mongoose", "si", "mongoose", "#D24C4C")]),
 ("cloud", "Cloud & Deployment", [
   I("Vercel", "si", "vercel"), I("Render", "si", "render"), I("Google Cloud", "dev", "googlecloud"),
   I("Azure", "dev", "azure", tag="learning")]),
 ("devops", "DevOps & Tools", [
   I("Git", "dev", "git"), I("GitHub", "si", "github"), I("Docker", "dev", "docker"),
   I("Kubernetes", "dev", "kubernetes", tag="learning"), I("Postman", "dev", "postman"), I("VS Code", "dev", "vscode"),
   I("npm", "dev", "npm")]),
 ("data", "Data Analytics", [
   I("Power BI", "g", "chart", "#F2C811"), I("Pandas", "si", "pandas", "#E70488"), I("NumPy", "dev", "numpy"),
   I("Matplotlib", "dev", "matplotlib"), I("SQL", "g", "sql", "#58A6FF")]),
 ("design", "UI/UX & Design", [I("Figma", "dev", "figma"), I("Canva", "dev", "canva")]),
 ("languages", "Programming Languages", [
   I("Python", "dev", "python", tag="star"), I("Java", "dev", "java"), I("JavaScript", "dev", "javascript"),
   I("TypeScript", "dev", "typescript"), I("C#", "dev", "csharp"), I("SQL", "g", "sql", "#58A6FF"),
   I("HTML", "dev", "html5"), I("CSS", "dev", "css3"), I("Go", "dev", "go", tag="learning"), I("Dart", "dev", "dart")]),
 ("mobile", "Mobile Development", [I("Flutter", "dev", "flutter"), I("Dart", "dev", "dart")]),
 ("apis", "APIs & Authentication", [
   I("REST API", "g", "rest", "#58A6FF"), I("JWT", "dev", "jwt"), I("SSE", "g", "sse", "#00F7FF"),
   I("GitHub API", "si", "github")]),
]

def tile(x, label, src, args, tag):
    if src == "dev":
        vb, inner = devicon(*args)
    elif src == "si":
        vb, inner = simple(*args)
    else:
        vb, inner = glyph(*args)
    ic = 34
    o = (TILE - ic) / 2
    parts = [f'<g transform="translate({x},0)">',
             f'<rect x="0.5" y="0.5" width="{TILE-1}" height="{TILE-1}" rx="14" fill="#161B22" stroke="#30363D"/>',
             f'<svg x="{o}" y="{o}" width="{ic}" height="{ic}" viewBox="{vb}">{inner}</svg>',
             f'<text x="{TILE/2}" y="{TILE+16}" text-anchor="middle" font-family="{MONO}" font-size="10" fill="#8B949E">{e(label)}</text>']
    if tag == "learning":
        parts.append(f'<circle cx="{TILE-9}" cy="9" r="4" fill="#D29922" stroke="#161B22" stroke-width="2"><title>learning</title></circle>')
    if tag == "star":
        parts.append(f'<text x="{TILE-12}" y="17" text-anchor="middle" font-size="13" fill="#F2CC60">★</text>')
    parts.append("</g>")
    return "".join(parts)

for key, title, items in CATS:
    rows = [items[i:i + PER_ROW] for i in range(0, len(items), PER_ROW)]
    per = len(rows[0])
    w = per * TILE + (per - 1) * GAP
    rh = TILE + LABEL_H + 10
    h = rh * len(rows) - 10
    body = ""
    for r, row in enumerate(rows):
        off = (w - (len(row) * TILE + (len(row) - 1) * GAP)) / 2
        body += f'<g transform="translate({off},{r*rh})">' + "".join(tile(i * (TILE + GAP), *it) for i, it in enumerate(row)) + "</g>"
    names = ", ".join(it[0] for it in items)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
           f'aria-label="{e(title)}: {e(names)}"><title>{e(title)}: {e(names)}</title>{body}</svg>')
    open(os.path.join(OUT, f"stack-{key}.svg"), "w").write(svg)
print("icons ok")
