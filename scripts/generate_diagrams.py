"""Writes docs/diagrams/architecture.drawio (9 pages). Run: python scripts/generate_diagrams.py
Export: draw.io -x -f png -p <page, from 1> -o docs/diagrams/<n>.png docs/diagrams/architecture.drawio
"""

import pathlib
from xml.sax.saxutils import escape

OUT = pathlib.Path(__file__).resolve().parent.parent / "docs" / "diagrams" / "architecture.drawio"

# One color meaning on every page
OURS = "#1971C2"  # built in this repo
EXT = "#E8590C"  # outside systems and people's tools
DATA = "#2B8A3E"  # data stores, queues, caches
INFRA = "#495057"  # hosting, CI, network
RED = "#C92A2A"  # failure path
GREY = "#868E96"
FILL = {OURS: "#E7F5FF", EXT: "#FFF4E6", DATA: "#EBFBEE", INFRA: "#F1F3F5", RED: "#FFF5F5"}

# AWS architecture icon colors (official categories)
AWS_COMPUTE = "#ED7100"
AWS_DB = "#C925D1"
AWS_STORAGE = "#7AA116"
AWS_NET = "#8C4FFF"
AWS_SEC = "#DD344C"
AWS_MGMT = "#E7157B"
AWS_APP = "#E7157B"


class Page:
    def __init__(self, key, name, w=1500, h=900):
        self.key, self.name, self.w, self.h = key, name, w, h
        self.cells, self.n = [], 1

    def id(self):
        self.n += 1
        return f"{self.key}{self.n}"

    def add(self, style, value="", x=0, y=0, w=120, h=60, parent="1", edge=False, src=None, tgt=None, points=None):
        cid = self.id()
        a = f'id="{cid}" value="{escape(value, {chr(34): "&quot;"})}" style="{style}" parent="{parent}"'
        if edge:
            a += ' edge="1"' + (f' source="{src}"' if src else "") + (f' target="{tgt}"' if tgt else "")
            pts = ""
            if points:
                pts = '<Array as="points">' + "".join(f'<mxPoint x="{px}" y="{py}"/>' for px, py in points) + "</Array>"
            geo = f'<mxGeometry relative="1" as="geometry">{pts}</mxGeometry>'
        else:
            a += ' vertex="1"'
            geo = f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/>'
        self.cells.append(f"<mxCell {a}>{geo}</mxCell>")
        return cid

    def title(self, text, sub=""):
        self.add("text;html=1;fontSize=20;fontStyle=1;align=left;verticalAlign=middle;", text, 40, 16, 1000, 32)
        if sub:
            self.add("text;html=1;fontSize=12;fontColor=#495057;align=left;verticalAlign=middle;", sub, 40, 46, 1300, 22)

    def box(self, label, x, y, w, h, color, bold=False, size=12):
        return self.add(
            f"rounded=1;arcSize=8;html=1;whiteSpace=wrap;fillColor={FILL.get(color, '#FFFFFF')};strokeColor={color};"
            f"strokeWidth=1.5;fontSize={size};{'fontStyle=1;' if bold else ''}",
            label, x, y, w, h,
        )

    def db(self, label, x, y, w=120, h=74, color=DATA):
        return self.add(
            f"shape=cylinder3;boundedLbl=1;backgroundOutline=1;size=10;html=1;whiteSpace=wrap;fillColor={FILL[color]};"
            f"strokeColor={color};strokeWidth=1.5;fontSize=11;",
            label, x, y, w, h,
        )

    def queue(self, label, x, y, w=150, h=48):
        return self.add(
            f"shape=mxgraph.basic.layered_rect;dx=8;html=1;whiteSpace=wrap;fillColor={FILL[DATA]};strokeColor={DATA};"
            "strokeWidth=1.5;fontSize=11;",
            label, x, y, w, h,
        )

    def redis(self, label, x, y, size=54):
        # Official Redis logo shape from the draw.io "mscae" / "cisco" set is not stable; use the AWS ElastiCache icon.
        return self.aws("elasticache_for_redis", label, x, y, AWS_DB, size)

    def group(self, label, x, y, w, h, color, dashed=True):
        return self.add(
            f"rounded=1;arcSize=3;html=1;fillColor=none;{'dashed=1;' if dashed else ''}strokeColor={color};strokeWidth=2;"
            f"verticalAlign=top;align=left;spacingLeft=10;spacingTop=4;fontStyle=1;fontColor={color};fontSize=12;",
            label, x, y, w, h,
        )

    def aws_group(self, kind, label, x, y, w, h, stroke, dashed=False):
        icons = {"cloud": "group_aws_cloud_alt", "region": "group_region", "vpc": "group_vpc2",
                 "public": "group_security_group", "private": "group_security_group", "az": None}
        icon = icons.get(kind)
        style = (
            f"points=[];outlineConnect=0;html=1;whiteSpace=wrap;fontSize=12;fontStyle=1;container=1;collapsible=0;"
            f"recursiveResize=0;shape=mxgraph.aws4.group;grIcon=mxgraph.aws4.{icon};strokeColor={stroke};fillColor=none;"
            f"verticalAlign=top;align=left;spacingLeft=30;fontColor={stroke};{'dashed=1;' if dashed else 'dashed=0;'}"
            if icon else
            f"rounded=0;html=1;fillColor=none;dashed=1;strokeColor={stroke};verticalAlign=top;align=center;fontColor={stroke};fontSize=12;fontStyle=1;"
        )
        return self.add(style, label, x, y, w, h)

    def aws(self, res, label, x, y, color, size=54):
        return self.add(
            f"sketch=0;outlineConnect=0;fontColor=#232F3E;gradientColor=none;fillColor={color};strokeColor=#ffffff;dashed=0;"
            f"verticalLabelPosition=bottom;verticalAlign=top;align=center;html=1;fontSize=11;fontStyle=0;aspect=fixed;"
            f"shape=mxgraph.aws4.resourceIcon;resIcon=mxgraph.aws4.{res};labelBackgroundColor=#FFFFFF;",
            label, x, y, size, size,
        )

    def person(self, label, x, y):
        return self.add(
            "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;html=1;outlineConnect=0;fontSize=12;"
            "strokeColor=#343A40;fillColor=#FFFFFF;",
            label, x, y, 30, 56,
        )

    def arrow(self, s, t, label="", color=GREY, dashed=False, points=None, both=False):
        return self.add(
            f"edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=block;endFill=1;strokeColor={color};strokeWidth=1.5;"
            f"fontSize=10;labelBackgroundColor=#FFFFFF;{'dashed=1;' if dashed else ''}{'startArrow=block;startFill=1;' if both else ''}",
            label, edge=True, src=s, tgt=t, points=points,
        )

    def line(self, s, t, label=""):
        return self.add(f"endArrow=none;html=1;strokeColor={GREY};fontSize=10;labelBackgroundColor=#FFFFFF;", label, edge=True, src=s, tgt=t)

    def text(self, label, x, y, w=300, h=24, size=11, bold=False, color="#212529", align="left"):
        return self.add(
            f"text;html=1;whiteSpace=wrap;align={align};verticalAlign=middle;fontSize={size};fontColor={color};"
            f"{'fontStyle=1;' if bold else ''}",
            label, x, y, w, h,
        )

    def legend(self, x, y):
        self.text("Legend", x, y, 120, 20, 12, True)
        for i, (c, t) in enumerate([(OURS, "Built in this repo"), (EXT, "Outside system / user tool"),
                                    (DATA, "Data store / queue / cache"), (INFRA, "Hosting / CI / network"),
                                    (RED, "Failure path")]):
            self.add(f"rounded=1;html=1;fillColor={FILL[c]};strokeColor={c};strokeWidth=1.5;", "", x, y + 26 + i * 22, 16, 14)
            self.text(t, x + 24, y + 21 + i * 22, 190, 22, 11)

    def table(self, title, fields, x, y, color=DATA, w=240):
        h = 26 + 16 * len(fields)
        cid = self.add(
            f"swimlane;fontStyle=1;startSize=26;fillColor={FILL.get(color, '#fff')};strokeColor={color};html=1;fontSize=12;",
            title, x, y, w, h,
        )
        self.add("text;html=1;align=left;verticalAlign=top;spacingLeft=6;fontSize=10;whiteSpace=wrap;",
                 "<br>".join(fields), 0, 26, w, h - 26, parent=cid)
        return cid

    def az(self, path, label, x, y, size=50):
        return self.add(
            f"image;aspect=fixed;html=1;points=[];align=center;fontSize=11;image=img/lib/azure2/{path}.svg;"
            "verticalLabelPosition=bottom;verticalAlign=top;labelBackgroundColor=#FFFFFF;",
            label, x, y, size, size,
        )

    def phone(self, label, x, y, color=OURS):
        return self.add(
            f"shape=mxgraph.android.phone2;strokeWidth=2;html=1;fillColor={FILL[color]};strokeColor={color};"
            "verticalLabelPosition=bottom;verticalAlign=top;fontSize=11;whiteSpace=wrap;",
            label, x, y, 50, 90,
        )

    def state(self, label, x, y, color=OURS, w=150, h=50):
        return self.add(
            f"rounded=1;arcSize=30;html=1;whiteSpace=wrap;fillColor={FILL[color]};strokeColor={color};fontSize=11;",
            label, x, y, w, h,
        )

    def dot(self, x, y):
        return self.add("ellipse;html=1;fillColor=#212529;strokeColor=none;", "", x, y, 20, 20)

    def xml(self):
        edges = [c for c in self.cells if 'edge="1"' in c]
        others = [c for c in self.cells if 'edge="1"' not in c]
        body = '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(edges + others)
        return (
            f'<diagram id="{self.key}" name="{escape(self.name)}"><mxGraphModel dx="{self.w}" dy="{self.h}" grid="1" gridSize="10" '
            f'guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{self.w}" '
            f'pageHeight="{self.h}" math="0" shadow="0"><root>{body}</root></mxGraphModel></diagram>'
        )


pages = []


def msg(p, xs, a, b, label, y, color="#212529"):
    p.add(f"endArrow=block;endFill=1;html=1;strokeColor={color};fontSize=10;labelBackgroundColor=#FFFFFF;fontColor={color};", label, edge=True)
    p.cells[-1] = p.cells[-1].replace('<mxGeometry relative="1" as="geometry"></mxGeometry>',
        f'<mxGeometry relative="1" as="geometry"><mxPoint x="{xs[a]}" y="{y}" as="sourcePoint"/><mxPoint x="{xs[b]}" y="{y}" as="targetPoint"/></mxGeometry>')


def lifelines(p, cols, top=90, gap=270, x0=60, height=780):
    xs = []
    for i, (n, c) in enumerate(cols):
        x = x0 + i * gap
        xs.append(x + 90)
        p.box(f"<b>{n}</b>", x, top, 180, 40, c)
        p.add(f"line;strokeWidth=1;direction=south;html=1;dashed=1;strokeColor={GREY};", "", x + 89, top + 40, 2, height)
    return xs


# ---------- 1. Context ----------
p = Page("ctx", "1 System context", 1400, 700)
p.title("System context (C4 level 1)", "Customers ask on 3 channels; the assistant answers from the help center or hands off")
cu = p.person("Customer", 60, 280)
ag = p.person("Support agent", 1250, 520)
sysb = p.box("<b>Support assistant</b><br>hybrid RAG, scored answers,<br>handoff", 420, 280, 300, 100, OURS)
web = p.box("Website widget", 200, 120, 160, 50, EXT)
sl = p.box("Slack", 200, 470, 160, 50, EXT)
wa = p.box("WhatsApp Cloud API", 200, 560, 160, 50, EXT)
zd = p.box("<b>Zendesk</b><br>tickets", 900, 500, 220, 60, EXT)
llmb = p.box("<b>LLM</b><br>Qwen3.5 4B local (Ollama)<br>Claude / OpenAI with a key", 900, 130, 260, 80, EXT)
docs = p.box("<b>Help center</b><br>76 GitLab doc pages", 900, 300, 220, 60, EXT)
for a in (web, sl, wa):
    p.arrow(cu, a, "")
    p.arrow(a, sysb, "")
p.arrow(sysb, llmb, "write answer")
p.arrow(docs, sysb, "ingest")
p.arrow(sysb, zd, "handoff")
p.arrow(ag, zd, "")
p.legend(1150, 300)
pages.append(p)

# ---------- 2. Containers ----------
p = Page("cnt", "2 Containers", 1600, 800)
p.title("Containers (C4 level 2)")
w = p.box("<b>widget</b><br>Next.js 16", 60, 150, 220, 60, OURS)
s = p.box("Slack Events", 60, 320, 220, 50, EXT)
wh = p.box("WhatsApp webhook", 60, 420, 220, 50, EXT)
p.group("api (FastAPI, Python 3.12)", 380, 90, 640, 640, OURS)
rt = p.box("<b>/chat, /channels/*</b><br>signature check, dedupe, background", 410, 130, 580, 60, OURS)
sv = p.box("<b>service.handle</b><br>language, retrieve, write, score, decide", 410, 230, 580, 60, OURS)
rv = p.box("<b>retrieval</b><br>FTS (any word) + HNSW, RRF", 410, 330, 580, 60, OURS)
ck = p.box("<b>checks</b><br>relevance, citations, grounded", 410, 430, 580, 60, OURS)
hd = p.box("<b>handoff</b><br>Zendesk ticket per conversation", 410, 530, 580, 60, OURS)
tl = p.box("Prometheus /metrics, OTel spans", 410, 630, 580, 50, INFRA)
pg = p.db("Postgres 17 + pgvector<br>docs, chunks, conversations,<br>messages, inbound_events", 1120, 300, 280, 120)
ol = p.box("<b>Ollama</b> (GPU)<br>qwen3.5:4b + qwen3-embedding:0.6b", 1120, 130, 280, 60, INFRA)
zd = p.box("Zendesk / Slack / WhatsApp APIs<br>(fake-platforms locally)", 1120, 520, 280, 70, EXT)
p.arrow(w, rt, "")
p.arrow(s, rt, "", points=[(330, 345), (330, 170)])
p.arrow(wh, rt, "", points=[(345, 445), (345, 175)])
for a, b in [(rt, sv), (sv, rv), (sv, ck), (sv, hd)]:
    p.arrow(a, b, "")
p.arrow(rv, pg, "")
p.arrow(sv, ol, "")
p.arrow(hd, zd, "")
p.legend(1120, 640)
pages.append(p)

# ---------- 3. Deployment ----------
p = Page("dep", "3 Deployment", 1500, 680)
p.title("Deployment")
p.group("One GPU box (showcase) / production", 40, 90, 860, 540, INFRA)
for i, (t, c) in enumerate([("api container (CPU)", OURS), ("Ollama container, qwen3.5:4b + qwen3-embedding:0.6b on GPU (RTX 5060 Ti 16 GB here)", INFRA),
                             ("Postgres 17 + pgvector", DATA), ("widget container (Next.js standalone)", OURS), ("Zendesk, Slack app, Meta app (owner's accounts)", EXT)]):
    p.box(t, 70, 130 + i * 95, 800, 70, c)
p.group("GitHub Actions (CPU)", 960, 90, 500, 540, INFRA)
for i, t in enumerate(["unit: chunking, RRF, signatures, scoring", "e2e: compose (small CPU embedder, extractive writer) + fake platforms",
                       "retrieval eval on the 64-question set", "widget: next build"]):
    p.box(t, 980, 130 + i * 115, 460, 80, INFRA)
pages.append(p)

# ---------- 4. Data flow ----------
p = Page("df", "4 Data flow", 1700, 560)
p.title("Data flow: ingest and answer")
a = p.box("help pages<br>(markdown)", 40, 120, 150, 60, EXT)
b = p.box("clean + split<br>by heading", 230, 120, 160, 60, OURS)
c = p.box("qwen3-embedding<br>0.6B", 430, 120, 150, 60, OURS)
d = p.db("chunks<br>tsv + vector", 620, 110, 160, 80)
q = p.box("question<br>(any language)", 40, 330, 150, 60, EXT)
r = p.box("FTS 30 + HNSW 30<br>RRF -> 5", 430, 330, 170, 60, OURS)
e = p.box("top 5", 640, 330, 140, 60, OURS)
f = p.box("LLM writes<br>with [n]", 820, 330, 150, 60, OURS)
g = p.box("score:<br>rel, cites, grounded", 1010, 330, 170, 60, OURS)
h = p.box("answer +<br>citations", 1230, 260, 160, 60, DATA)
i_ = p.box("Zendesk ticket", 1230, 400, 160, 60, RED)
for x, y in [(a, b), (b, c), (c, d), (q, r), (r, e), (e, f), (f, g), (g, h)]:
    p.arrow(x, y, "")
p.arrow(d, r, "", dashed=True)
p.arrow(g, i_, "low score", color=RED)
p.arrow(e, i_, "not covered", color=RED, points=[(710, 470)])
pages.append(p)

# ---------- 5. Sequence ----------
p = Page("seq", "5 Sequence", 1700, 900)
p.title("Sequence: a Slack question", "Normal path in black, failure paths in red")
xs = lifelines(p, [("Slack", EXT), ("API", OURS), ("Postgres", DATA), ("Ollama", INFRA), ("Claude/OpenAI (key)", EXT), ("Zendesk", EXT)], height=760)
msg(p, xs, 0, 1, "event (signed)", 160)
msg(p, xs, 1, 2, "insert inbound_events (event_id)", 200)
msg(p, xs, 1, 0, "200 OK within 3 s", 240)
msg(p, xs, 1, 3, "embed question (qwen3-embedding)", 285)
msg(p, xs, 1, 2, "FTS + vector top 30 each, RRF", 325)
msg(p, xs, 1, 3, "qwen3.5:4b: sources + question", 365)
msg(p, xs, 3, 1, "answer with [n]", 405)
msg(p, xs, 1, 0, "chat.postMessage in thread", 445)
p.add(f"rounded=1;arcSize=4;html=1;whiteSpace=wrap;fillColor=none;strokeColor={RED};strokeWidth=1.5;fontSize=12;align=left;verticalAlign=top;spacingLeft=12;spacingTop=6;",
      "<b>alt: failure paths</b>", 40, 490, 1640, 380)
msg(p, xs, 0, 1, "bad signature or older than 5 min -> 401", 540, RED)
msg(p, xs, 0, 1, "retry of same event -> duplicate key, ignored", 585, RED)
msg(p, xs, 2, 1, "best cosine < 0.5 -> no LLM call", 630, RED)
msg(p, xs, 1, 5, "create ticket (once per conversation)", 675, RED)
msg(p, xs, 3, 1, "NO_ANSWER / score < 0.55 -> handoff", 720, RED)
msg(p, xs, 1, 0, "'passing to support, ticket #' in customer's language", 765, RED)
pages.append(p)

# ---------- 6. Use cases ----------
p = Page("uc", "6 Use cases", 1400, 620)
p.title("Use cases")
cu = p.person("Customer", 80, 220)
ag = p.person("Support lead", 1250, 260)
p.group("Support assistant", 260, 90, 900, 480, OURS)
items = [("Ask on website, Slack or WhatsApp", 290, 130), ("Get an answer with sources", 290, 210), ("Ask in my language", 290, 290),
         ("Reach a person", 290, 370), ("Read handed-off tickets with transcript", 740, 170), ("Review scores and latency (/stats)", 740, 260),
         ("Re-index changed help pages", 740, 350), ("Tune thresholds on the eval set", 740, 440)]
els = [p.add(f"ellipse;html=1;whiteSpace=wrap;fillColor={FILL[OURS]};strokeColor={OURS};fontSize=11;", t, x, y, 380, 56) for t, x, y in items]
for k in range(4):
    p.line(cu, els[k])
for k in range(4, 8):
    p.line(ag, els[k])
pages.append(p)

# ---------- 7. Modules ----------
p = Page("mod", "7 Modules", 1400, 600)
p.title("Modules (api/app)")
for k, (t, f) in enumerate([("main.py", ["/chat, /search, /stats, /metrics"]), ("channels/", ["routes: Slack, WhatsApp", "signatures"]),
                            ("service.py", ["decide: answer or handoff"]), ("handoff.py", ["Zendesk ticket, messages"])]):
    p.table(t, f, 60, 110 + k * 110, OURS, 340)
for k, (t, f) in enumerate([("retrieval.py", ["keyword, vector, fuse"]), ("checks.py", ["relevance, citations, grounded"]),
                            ("llm.py", ["ollama, claude, openai, extractive"]), ("ingest.py / chunking.py", ["sha-based incremental load"])]):
    p.table(t, f, 480, 110 + k * 110, OURS, 360)
p.table("eval/", ["questions.jsonl (72, 6 languages)", "run_eval.py: retrieval + answers"], 920, 110, INFRA, 380)
p.table("widget/", ["Next.js chat, citations, score"], 920, 260, OURS, 380)
pages.append(p)

# ---------- 8. ERD ----------
p = Page("erd", "8 ERD", 1500, 600)
p.title("Database (Postgres 17 + pgvector)")
dc = p.table("docs", ["<b>id</b> (path)", "title, url", "sha, updated_at"], 60, 110, DATA, 240)
ch = p.table("chunks", ["<b>id</b>", "doc_id, ord, heading, body", "tsv (generated, GIN)", "embedding vector(1024) (HNSW)"], 360, 110, DATA, 320)
cv = p.table("conversations", ["<b>id</b> uuid", "channel, external_id (unique)", "lang, handed_off, ticket_id"], 760, 110, OURS, 300)
ms = p.table("messages", ["<b>id</b>", "conversation_id, role, body", "citations, score, relevance, grounded", "provider, latency_ms, decision"], 760, 330, OURS, 320)
ie = p.table("inbound_events", ["<b>channel, event_id</b>", "received_at"], 1140, 110, INFRA, 260)
rel = f"edgeStyle=entityRelationEdgeStyle;html=1;endArrow=ERmandOne;startArrow=ERzeroToMany;strokeColor={GREY};"
for a, b in [(ch, dc), (ms, cv)]:
    p.add(rel, edge=True, src=a, tgt=b)
pages.append(p)

# ---------- 9. States ----------
p = Page("st", "9 State machine", 1500, 520)
p.title("State machine: one customer message")
d0 = p.dot(40, 215)
rc = p.state("received", 100, 200, EXT)
rt = p.state("retrieved", 330, 200, OURS)
wr = p.state("written", 560, 200, OURS)
sc = p.state("scored", 790, 200, OURS)
an = p.state("answered", 1040, 120, DATA)
ho = p.state("handed off", 1040, 300, RED)
p.arrow(d0, rc, "")
p.arrow(rc, rt, "")
p.arrow(rt, wr, "relevance ok")
p.arrow(wr, sc, "")
p.arrow(sc, an, "score >= 0.55", points=[(865, 145)])
p.arrow(sc, ho, "low score", points=[(865, 325)])
p.arrow(rt, ho, "not covered", points=[(405, 400), (1110, 400)])
p.arrow(rc, ho, "asked for a person", points=[(175, 450), (1130, 450)])
p.arrow(wr, ho, "NO_ANSWER / refusal", points=[(635, 360), (1060, 360)])
pages.append(p)

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text('<mxfile host="generate_diagrams.py">' + "".join(pg.xml() for pg in pages) + "</mxfile>\n", encoding="utf-8")
print(f"wrote {OUT} ({len(pages)} pages)")
