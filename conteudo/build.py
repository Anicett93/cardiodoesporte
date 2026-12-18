# Monta _site/ (o que vai ao ar) = site/ + artigos gerados dos .md desta pasta.
# Só entram os artigos com "publicar:" <= hoje; links para os que ainda não saíram viram texto.
# Uso: python conteudo/build.py            (HOJE=2027-03-01 python conteudo/build.py simula uma data)
# O GitHub Actions roda isto todo dia (.github/workflows/pages.yml), então a fila sai sozinha.
import datetime, html, json, os, re, shutil, sys, unicodedata
from pathlib import Path

HERE = Path(__file__).parent
SRC = HERE.parent / "site"
SITE = HERE.parent / "_site"
BASE = "https://cardiodoesporte.com.br"
HOJE = os.environ.get("HOJE") or datetime.date.today().isoformat()
MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
FIXAS = {"preciso-de-avaliacao.html": "2026-11-19", "privacidade.html": "2026-11-19"}  # páginas à mão: data da última mudança
CFM = "Médico · CRM-RS 30226 · RQE 18936 · RQE 22158"  # PENDENTE: nome da especialidade de cada RQE
AUTOR = "Dr. Andres Di Leoni Ferrari"

ARTIGOS = {  # arquivo: tema (schema.org about), texto do card, chamada de agendamento
    "01-avaliacao-pre-participacao-esportiva.md": ("Avaliação pré-participação esportiva", "O que entra na consulta, quando pedir exames e com que frequência repetir.", "Vai começar a treinar, aumentar o volume ou competir?"),
    "02-morte-subita-no-esporte.md": ("Morte súbita cardíaca no esporte", "Quem tem mais risco, os sinais de alerta e o papel do desfibrilador.", "Sentiu algum sintoma no treino ou tem casos de morte súbita na família?"),
    "03-coracao-de-atleta.md": ("Coração de atleta", "Como o coração muda com o treino e como diferenciar de doença.", "Seu eletrocardiograma ou ecocardiograma veio com alguma alteração?"),
    "04-teste-ergoespirometrico.md": ("Teste cardiopulmonar de exercício", "O que o exame mede e como os limiares definem suas zonas de treino.", "Quer treinar com zonas definidas a partir do seu próprio exame?"),
    "05-arritmias-no-atleta.md": ("Arritmias em atletas", "Palpitações, fibrilação atrial no atleta de resistência e quando investigar.", "Sente palpitações ou o relógio acusou ritmo irregular?"),
    "06-retorno-ao-esporte-miocardite.md": ("Miocardite e retorno ao esporte", "Por que afastar, quais exames orientam a volta e o que mudou com a COVID-19.", "Teve miocardite, COVID-19 com sintomas cardíacos ou quer voltar a treinar com segurança?"),
}
WA_ICO = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Zm5.3 14.2c-.2.6-1.3 1.2-1.8 1.2-.5.1-1 .1-3.3-.8-2.8-1.1-4.5-4-4.7-4.2-.1-.2-1.1-1.5-1.1-2.9 0-1.4.7-2 1-2.3.3-.3.6-.3.8-.3h.6c.2 0 .4 0 .6.5l.9 2.1c.1.2.1.4 0 .5l-.4.6-.4.4c-.1.2-.3.3-.1.6.2.3.8 1.3 1.7 2.1 1.2 1 2.1 1.4 2.4 1.5.3.2.5.1.6-.1l.9-1.1c.2-.3.4-.2.7-.1l2 1c.3.1.5.2.5.3.1.2.1.7-.1 1.3Z"/></svg>'


def imagens():
    """imagens.md: blocos '### <slug> · <n>' com Arquivo, Alt, Legenda, Crédito, Âncora (texto do bloco depois do qual entra)."""
    out = {}
    p = HERE / "imagens.md"
    if not p.exists():
        return out
    for sec in re.split(r"\n### ", p.read_text(encoding="utf-8"))[1:]:
        cab = sec.split("\n", 1)[0]
        get = lambda k: (re.search(rf"^- {k}: (.+)$", sec, re.M) or [None, None])[1]
        arq = get("Arquivo")
        if not arq:
            continue
        m = re.match(r"`site/([^`]+)` \((\d+)×(\d+)\)", arq)
        out.setdefault(cab.split(" · ")[0].strip(), []).append(dict(
            src=m.group(1), w=m.group(2), h=m.group(3), alt=get("Alt").strip('"'), leg=get("Legenda").strip('"'),
            cred=get("Crédito").strip('"'), ancora=(get("Âncora") or "").strip('"'), thumb="Miniatura: sim" in sec))
    return out


def frontmatter(nome):
    md = (HERE / nome).read_text(encoding="utf-8")
    return md, dict(re.findall(r'^(\w+): "?(.*?)"?$', md.split("---")[1], re.M))


FM = {nome: frontmatter(nome)[1] for nome in ARTIGOS}
TODOS = {fm["slug"].strip("/") for fm in FM.values()}
VIVOS = {fm["slug"].strip("/") for fm in FM.values() if fm["publicar"] <= HOJE}


def no_ar(href):
    return href.split("#")[0].removesuffix(".html") not in TODOS - VIVOS


def data_pt(d):
    a, m, dia = d.split("-")
    return f"{int(dia)} de {MESES[int(m) - 1]} de {a}"


def rel(u):
    if u.startswith("/#"): return "index.html" + u[1:]
    if u.startswith("/"): return u.strip("/") + ".html"
    return u


def link(m):
    alvo = rel(m.group(2))
    return f'<a href="{alvo}">{m.group(1)}</a>' if no_ar(alvo) else m.group(1)


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\*(.+?)\*", r"<em>\1</em>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, s)
    s = re.sub(r"\[(\d+(?:, \d+)*)\]", lambda m: '<sup class="ref">[' + ", ".join(
        f'<a href="#ref-{n}">{n}</a>' for n in m.group(1).split(", ")) + "]</sup>", s)
    return s


def doi_link(s):
    return re.sub(r"doi:(10\.\S+?)([.,]?)(?=\s|$)", r'<a href="https://doi.org/\1">doi:\1</a>\2', s)


def ancora(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def bloco(b):
    linhas = b.split("\n")
    if linhas[0].startswith("## "):
        return f'<h2 id="{ancora(linhas[0][3:])}">{inline(linhas[0][3:])}</h2>' + ("\n" + bloco("\n".join(linhas[1:])) if linhas[1:] else "")
    if all(l.startswith("- ") for l in linhas):
        return "<ul>\n" + "\n".join(f"<li>{inline(l[2:])}</li>" for l in linhas) + "\n</ul>"
    if any(l.startswith("- ") for l in linhas):  # parágrafo seguido de lista sem linha em branco
        i = next(k for k, l in enumerate(linhas) if l.startswith("- "))
        return bloco("\n".join(linhas[:i])) + "\n" + bloco("\n".join(linhas[i:]))
    return f"<p>{inline(' '.join(linhas))}</p>"


def figura(f, capa=False):
    carga = 'class="cover" fetchpriority="high"' if capa else 'decoding="async" loading="lazy"'
    return (f'<figure>\n<img src="{f["src"]}" width="{f["w"]}" height="{f["h"]}" alt="{html.escape(f["alt"])}" {carga}>\n'
            f'<figcaption>{inline(f["leg"])} <span class="credit">{doi_link(inline(f["cred"]))}</span></figcaption>\n</figure>')


def nav():
    return """<header class="nav is-scrolled">
  <a class="brand" href="index.html" aria-label="Dr. Andres Ferrari, início">
    <span class="brand-mark" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="#D2F53C" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 13h4l2-5 3 10 3-13 2 8h6"/></svg></span>
    <span class="brand-text"><b>Dr. Andres Ferrari</b><span>Cardiologia · Esporte</span></span>
  </a>
  <nav class="nav-links" aria-label="Principal">
    <a href="index.html#sobre">Sobre</a>
    <a href="index.html#cuidado">Como funciona</a>
    <a href="conteudos.html">Conteúdos</a>
    <a href="preciso-de-avaliacao.html">Preciso de avaliação?</a>
    <a class="btn btn-primary" href="index.html#agendar" data-wa>Agendar</a>
  </nav>
</header>"""


def foot():
    return f"""<footer class="foot">
  <div class="foot-inner">
    <p><strong>{AUTOR}</strong><br>{CFM}<br>Hospital São Lucas da PUCRS · Av. Ipiranga, 6690 · Porto Alegre, RS</p>
    <p>Conteúdo informativo. Não substitui consulta médica.<br><a href="conteudos.html">Conteúdos</a> · <a href="privacidade.html">Privacidade</a> · Parceiro: <a href="https://pulsemd.com.br/" target="_blank" rel="noopener">PulseMD</a>, monitorização cardíaca em casa</p>
  </div>
</footer>"""


def head(title, desc, url, og_img, ld, og_type="article"):
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{url}">
<meta name="theme-color" content="#ffffff">
<meta property="og:type" content="{og_type}">
<meta property="og:locale" content="pt_BR">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{html.escape(title.split(' | ')[0])}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:image" content="{og_img}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="stylesheet" href="assets/css/base.css">
<script src="assets/js/config.js"></script>
<script type="application/ld+json">
{json.dumps(ld, ensure_ascii=False, indent=1)}
</script>
</head>"""


def gerar(nome, cfg, imgs):
    tema, card, cta = cfg
    md, fm = frontmatter(nome)
    DATA = fm["publicar"]; DATA_PT = data_pt(DATA)
    corpo = md.split("---", 2)[2]
    texto, resto = corpo.split("\n## Perguntas frequentes", 1)
    faq_md, rodape = resto.split("\n---\n", 1)
    refs = re.findall(r"^(\d+)\. (.+)$", rodape.split("## Referências", 1)[1], re.M)
    leia = [p for p in re.search(r"^Leia também: (.+)$", rodape, re.M).group(1).split(" · ")
            if no_ar(rel(re.search(r"\(([^)]+)\)", p).group(1)))]
    leia = f'<p class="also">Leia também: {" · ".join(inline(p) for p in leia)}</p>' if leia else ""
    slug = fm["slug"].strip("/")
    figs = imgs.get(slug, [])
    thumb = next((f for f in figs if f["thumb"]), None)

    blocos = [b.strip() for b in re.split(r"\n\s*\n", texto) if b.strip() and not b.startswith("# ")]
    partes, usadas = [], set()
    for b in blocos:
        partes.append(bloco(b))
        for k, f in enumerate(figs):
            if f["ancora"] and f["ancora"] in b and k not in usadas:
                partes.append(figura(f)); usadas.add(k)
    faltam = [f["src"] for k, f in enumerate(figs) if f["ancora"] and k not in usadas]
    assert not faltam, (nome, "âncora não encontrada", faltam)
    i = next(k for k, x in enumerate(partes) if x.startswith("<h2"))
    partes.insert(i, f'<aside class="callout"><p>{html.escape(cta)} <a href="index.html#agendar" data-wa>Agende uma avaliação</a>.</p></aside>')

    faq = re.findall(r"^\*\*(.+?)\*\*\n(.+)$", faq_md, re.M)
    partes.append('<h2 id="perguntas-frequentes">Perguntas frequentes</h2>\n<dl class="faq">\n' + "\n".join(
        f"<dt>{inline(q)}</dt>\n<dd>{inline(a)}</dd>" for q, a in faq) + "\n</dl>")

    url = f"{BASE}/{slug}.html"
    og = f"{BASE}/{thumb['src']}" if thumb else f"{BASE}/og.png"
    toc = "\n".join(f'<li><a href="#{a}">{t}</a></li>' for a, t in re.findall(r'<h2 id="([^"]+)">(.+?)</h2>', "\n".join(partes)))
    sem_ref = lambda s: re.sub(r"\s*\[\d+(?:, \d+)*\]", "", re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s))
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "MedicalWebPage", "@id": url + "#pagina", "url": url, "name": fm["h1"], "headline": fm["h1"],
         "description": fm["description"], "inLanguage": "pt-BR", "datePublished": DATA, "dateModified": DATA,
         "isPartOf": {"@id": BASE + "/#site"}, "author": {"@id": BASE + "/#medico"}, "reviewedBy": {"@id": BASE + "/#medico"},
         "about": {"@type": "MedicalCondition" if "Teste" not in tema and "Avaliação" not in tema else "MedicalTest", "name": tema},
         "audience": {"@type": "PeopleAudience", "audienceType": "Atletas e praticantes de exercício"},
         **({"image": [f"{BASE}/{f['src']}" for f in figs]} if figs else {}),
         "citation": [re.sub(r"\*", "", r) for _, r in refs]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Início", "item": BASE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Conteúdos", "item": BASE + "/conteudos.html"},
            {"@type": "ListItem", "position": 3, "name": fm["h1"].split(":")[0], "item": url}]},
        {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": sem_ref(a)}} for q, a in faq]},
    ]}
    capa = figura(thumb, capa=True) if thumb else ""
    pagina = f"""{head(fm["title"], fm["description"], url, og, ld)}
<body>
{nav()}
<div class="article-wrap">
<main class="page" id="conteudo">
<article>
<p class="t-label"><a href="conteudos.html" style="border:0">Conteúdos</a> · Atualizado em {DATA_PT}</p>
<h1>{inline(fm["h1"])}</h1>
<p class="byline">Por <a href="index.html#sobre">{AUTOR}</a>, cardiologista</p>
{capa}
{chr(10).join(partes)}

<aside class="author">
<p><strong>{AUTOR}</strong> · {CFM}</p>
<p>Cardiologista em Porto Alegre, atende atletas amadores e profissionais no Hospital São Lucas da PUCRS. Conteúdo informativo, não substitui a consulta médica.</p>
</aside>

{leia}

<h2 id="referencias">Referências</h2>
<ol class="refs">
{chr(10).join(f'<li id="ref-{n}">{doi_link(inline(r))}</li>' for n, r in refs)}
</ol>
</article>
</main>
<aside class="side" aria-label="Agendamento e índice">
<div class="side-card">
<p class="t-label">Agendamento</p>
<h2>Avaliação com o Dr. Andres</h2>
<p>Atendimento particular no Hospital São Lucas da PUCRS, em Porto Alegre.</p>
<a class="btn btn-volt" href="index.html#agendar" data-wa>{WA_ICO} Agendar</a>
<ol>
{toc}
</ol>
</div>
</aside>
</div>
<div class="wa-bar"><a class="btn btn-primary" href="index.html#agendar" data-wa>{WA_ICO} Agendar avaliação</a></div>
{foot()}
</body>
</html>
"""
    vivo = slug in VIVOS
    if vivo:
        (SITE / f"{slug}.html").write_text(pagina, encoding="utf-8")
    palavras = len(re.sub(r"\[[^\]]*\]\([^)]*\)", "", corpo).split())
    print(f"{slug}: {'NO AR' if vivo else 'fila ' + DATA}, {palavras} palavras, {len(faq)} FAQ, {len(refs)} refs, {len(usadas)} figuras")
    return dict(slug=slug, url=url, h1=fm["h1"], card=card, min=max(1, round(palavras / 200)), thumb=thumb, data=DATA, vivo=vivo)


def cards(arts, extra=""):
    """No ar primeiro (mais novo antes), depois a fila como 'Em breve', sem link."""
    vivos = sorted((a for a in arts if a["vivo"]), key=lambda a: a["data"], reverse=True)
    fila = sorted((a for a in arts if not a["vivo"]), key=lambda a: a["data"])
    def um(a):
        img = f'<img src="assets/img/conteudos/thumb-{a["slug"]}.webp" width="1200" height="675" alt="" loading="lazy" decoding="async">' if a["thumb"] else ""
        if a["vivo"]:
            return f'<a class="card{extra}" href="{a["slug"]}.html"><div class="thumb">{img}</div><h3>{html.escape(a["h1"])}</h3><p>{html.escape(a["card"])} · {a["min"]} min</p></a>'
        return f'<div class="card is-soon{extra}"><div class="thumb">{img}<span class="soon">Em breve</span></div><h3>{html.escape(a["h1"])}</h3><p>{html.escape(a["card"])}</p></div>'
    return "\n".join(um(a) for a in vivos + fila)


def creditos(arts):
    """Linha de crédito das miniaturas (fotos recortadas, CC BY-SA exige atribuição onde aparecem)."""
    partes = [re.sub(r"\.? ?Recortada\.$", "", a["thumb"]["cred"]).replace("Foto: ", "").replace("Imagem: ", "") for a in arts if a["thumb"]]
    return "Miniaturas recortadas de fotos de " + "; ".join(inline(p) for p in partes) + "."


def gerar_indice(arts):
    vivos = sorted((a for a in arts if a["vivo"]), key=lambda a: a["data"], reverse=True)
    url = f"{BASE}/conteudos.html"
    desc = "Textos do cardiologista Dr. Andres Di Leoni Ferrari para atletas: " + "; ".join(a["h1"] for a in vivos) + "."
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "@id": url + "#pagina", "url": url,
          "name": "Conteúdos de cardiologia para atletas", "description": desc, "inLanguage": "pt-BR",
          "isPartOf": {"@id": BASE + "/#site"}, "author": {"@id": BASE + "/#medico"},
          "mainEntity": {"@type": "ItemList", "itemListElement": [
              {"@type": "ListItem", "position": i, "url": a["url"], "name": a["h1"]} for i, a in enumerate(vivos, 1)]}}
    pagina = f"""{head("Conteúdos de cardiologia para atletas | Dr. Andres Ferrari", desc, url, BASE + "/og.png", ld, "website")}
<body>
{nav()}
<main class="page" id="conteudo" style="max-width:1200px">
<p class="t-label">Para ler antes da consulta</p>
<h1>Conteúdos</h1>
<p class="lead" style="max-width:640px">Textos para quem treina entender o próprio coração, com base nos estudos e nas diretrizes de cardiologia do esporte.</p>
<div class="cards">
{cards(arts)}
</div>
<p class="byline" style="margin-top:48px">Conteúdo informativo. Não substitui a consulta médica.</p>
<p class="credits">{creditos(arts)}</p>
</main>
{foot()}
</body>
</html>
"""
    (SITE / "conteudos.html").write_text(pagina, encoding="utf-8")
    print("conteudos.html:", len(arts), "artigos")
    return arts


def desligar(t):
    """Páginas escritas à mão: tira os links para artigos que ainda não saíram."""
    for s in TODOS - VIVOS:
        t = re.sub(rf' ?<a href="{s}\.html[^"]*">Saiba mais</a>\.?', "", t)
        t = re.sub(rf'<a href="{s}\.html[^"]*"[^>]*>(.*?)</a>', r"\1", t, flags=re.S)
    return t


def sitemap(arts):
    ultima = max(a["data"] for a in arts if a["vivo"])
    urls = [("", ultima), ("conteudos.html", ultima), *FIXAS.items()] + [(f'{a["slug"]}.html', a["data"]) for a in arts if a["vivo"]]
    (SITE / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{BASE}/{u}</loc><lastmod>{d}</lastmod></url>\n" for u, d in urls) + "</urlset>\n", encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    shutil.rmtree(SITE, ignore_errors=True)
    shutil.copytree(SRC, SITE)
    imgs = imagens()
    arts = gerar_indice([gerar(n, c, imgs) for n, c in ARTIGOS.items()])
    for p in SITE.glob("*.html"):
        if p.name in ("conteudos.html",) or p.stem in VIVOS:
            continue
        t = desligar(p.read_text(encoding="utf-8"))
        t = re.sub(r"<!--CARDS-->.*?<!--/CARDS-->", lambda m: cards(arts, " rv"), t, flags=re.S)
        t = re.sub(r"<!--CREDITOS-->.*?<!--/CREDITOS-->", lambda m: creditos(arts), t, flags=re.S)
        p.write_text(t, encoding="utf-8")
    sitemap(arts)
    llms = SITE / "llms.txt"
    vivos = sorted((a for a in arts if a["vivo"]), key=lambda a: a["data"])
    llms.write_text(llms.read_text(encoding="utf-8").replace("<!--CONTEUDOS-->", "\n".join(
        f'- [{a["h1"]}]({a["url"]}): {a["card"]}' for a in vivos)), encoding="utf-8")
    # registro do que está no ar: o Actions commita quando muda (mantém o cron vivo e avisa o IndexNow)
    (HERE / "publicados.txt").write_text("".join(f'{a["data"]} {a["url"]}\n' for a in vivos), encoding="utf-8")
    print(f"_site/ pronto para {HOJE}: {len(vivos)} de {len(arts)} artigos no ar")
