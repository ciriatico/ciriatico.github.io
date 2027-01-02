# ciriatico.github.io

Meu site pessoal, em https://ciriatico.page: só texto, em português, inglês e russo. Um script em Python, o `gerar.py`, monta o site, e o GitHub Actions publica a cada push na `main`.

## Publicar um texto

Crie um arquivo `.md` ou `.txt` na pasta da língua e do tipo:

```
escritos/
  pt/
    pessoais/2027-01-01-so-texto.md   ->  /pt/so-texto/
    tecnicos/
  en/...
  ru/...
```

A primeira linha é o título, e o resto é o texto:

```
# Título do texto

Primeiro parágrafo.
```

- **Rascunho:** nome sem data (`so-texto.md`). Não entra no site, mas fica visível neste repositório. Para publicar, ponha a data no nome.
- **Subpastas:** pode criar à vontade dentro de `pessoais/` e `tecnicos/` (por ano, por assunto). Não mudam o endereço.
- **Listas:** a página Escritos mostra os 10 mais recentes de cada tipo. Passou disso, aparece um link para a lista completa, separada por ano.
- **`.md`:** aceita Markdown. Notas de rodapé: `[^1]` no corpo e `[^1]: texto da nota` no fim.
- **`.txt`:** sai como foi escrito, com as quebras de linha. O título vai sem `#`.
- **Traduções:** para ligar as versões de um texto, ponha o mesmo `ref` no começo de cada uma, antes do título:

  ```
  ---
  ref: so-texto
  ---
  # Título do texto
  ```

## Ver localmente

Precisa do [uv](https://docs.astral.sh/uv/), que instala o resto sozinho.

```sh
uv run gerar.py --servir
```

Abra http://localhost:8000. Os rascunhos aparecem, com a data de hoje. Salvou um arquivo, recarregue a página.

## Editar o resto

| O quê | Onde |
|---|---|
| Trajetória | `dados/trajetoria.yml` |
| Publicações | `dados/publicacoes.yml` |
| Projetos | `dados/projetos.yml` |
| Links | `dados/links.yml` |
| Textos da interface | `dados/i18n.yml` |
| Eu | `paginas/pt/eu.md`, `paginas/en/about.md`, `paginas/ru/obo-mne.md` |
| Resumo da inicial | `paginas/<língua>/index.md` |
| HTML das páginas | `modelos/` |
| Visual | `estaticos/css/site.css` |
| Endereço do site, línguas e menu | começo do `gerar.py` |

Arquivos em `estaticos/` vão para o site como estão: `estaticos/pdf/a.pdf` vira `/pdf/a.pdf`.
