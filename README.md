# ciriatico.github.io

Meu site pessoal: só texto, em português, inglês e russo. Feito em Jekyll e publicado pelo GitHub Pages a cada push na `main`.

## Publicar um texto

Crie `pt/_posts/AAAA-MM-DD-nome-do-texto.md` (ou em `en/_posts/`, `ru/_posts/`) e dê push. O endereço será `/pt/nome-do-texto/`.

```yaml
---
title: Título do texto
tipo: pessoal     # ou tecnico
ref: so-texto     # opcional: o mesmo valor em cada tradução liga as versões
---
```

- O seletor de línguas mostra só as línguas em que o texto existe.
- Notas de rodapé: `[^1]` no corpo e `[^1]: texto da nota` no fim.
- Rascunhos ficam em `pt/_drafts/`, sem data no nome. Não entram no site, mas ficam visíveis neste repositório.

## Editar o resto

| O quê | Onde |
|---|---|
| Trajetória | `_data/trajetoria.yml` |
| Publicações | `_data/publicacoes.yml` |
| Links | `_data/links.yml` |
| Eu | `pt/eu.md`, `en/about.md`, `ru/obo-mne.md` |
| Resumo da inicial | `pt/index.md`, `en/index.md`, `ru/index.md` |
| Textos da interface | `_data/i18n.yml` |

## Ver localmente

Precisa de Ruby.

```sh
bundle install
bundle exec jekyll serve --drafts
```
