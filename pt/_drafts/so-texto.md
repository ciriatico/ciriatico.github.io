---
ref: so-texto
title: Por que este site é só texto
tipo: pessoal
---
Este site não tem imagens, menu que abre, nem aviso de cookie. É uma coluna de texto em fundo branco, com links azuis. [^1]

A simplicidade é só da superfície. Por baixo há o que um blog precisa: notas, datas, categorias, publicações por projeto e um feed RSS.

## como funciona

Cada texto é um arquivo Markdown num repositório. Publicar é salvar o arquivo e dar push:

    git add pt/_posts/2027-01-01-so-texto.md
    git commit -m "novo texto"
    git push

O endereço de cada texto não muda, e o histórico de edições fica público junto com ele.

[^1]: Uma página assim pesa poucos kilobytes e abre em qualquer navegador.
