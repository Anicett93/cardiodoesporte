# Site Dr. Andres Di Leoni Ferrari

Site estático (HTML/CSS/JS). Só a pasta `site/` é publicada (GitHub Pages via `.github/workflows/pages.yml`).

- Teste local: `python -m http.server 8770 -d site`
- Artigos: textos em `projeto/conteudo/*.md` → `python projeto/conteudo/build.py` gera `site/<slug>.html`.
