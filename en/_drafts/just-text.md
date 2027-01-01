---
ref: so-texto
title: Why this site is just text
tipo: pessoal
---
This site has no images, no pop-out menu and no cookie notice. It is a column of text on a white background, with blue links. [^1]

The simplicity is only on the surface. Underneath is what a blog needs: notes, dates, categories, publications by project and an RSS feed.

## how it works

Each post is a Markdown file in a repository. Publishing means saving the file and pushing:

    git add en/_posts/2027-01-01-just-text.md
    git commit -m "new post"
    git push

The address of each post never changes, and its edit history is public along with it.

[^1]: A page like this weighs a few kilobytes and opens in any browser.
