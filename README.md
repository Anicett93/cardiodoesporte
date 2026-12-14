# cardiodoesporte.com.br · Dr. Andres Di Leoni Ferrari

Site estático. `site/` tem as páginas feitas à mão e os assets; `conteudo/` tem os artigos em Markdown.
`python conteudo/build.py` monta `_site/` (o que vai ao ar), e o GitHub Actions publica no GitHub Pages.

- **Fila de artigos:** cada `conteudo/NN-*.md` tem `publicar: AAAA-MM-DD`. O Actions roda todo dia às 06:00 de Brasília e só põe no ar o que já passou da data. Os da fila aparecem como "Em breve", sem link. Para adiar ou tirar um artigo, mude a data.
- **Artigo novo:** crie `conteudo/07-slug.md` no mesmo formato e acrescente-o em `ARTIGOS` no `build.py`.
- **Ver localmente:** `python conteudo/build.py && python -m http.server 8770 -d _site`. Para simular uma data: `HOJE=2027-03-01 python conteudo/build.py`.
- `conteudo/publicados.txt` é atualizado pelo próprio Actions quando um artigo entra no ar; o mesmo passo também avisa o IndexNow (Bing etc.).
