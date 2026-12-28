# Writings-Database-PT

Portuguese (pt-BR) translations for the [Writings-Database](https://github.com/HistoricalChristianFaith/Writings-Database), maintained by [Papiros da Verdade](https://papirosdaverdade.org).

Only works whose English translation is clearly in the public domain are translated here, such as the Ante-Nicene and Nicene and Post-Nicene Fathers series.

## Format

The folders and file names are the same as in the original repository. Each Portuguese file keeps the HTML of the English file, block for block, so headings, footnote anchors and links work the same way.

Next to each file there is a manifest, `<file>.html.sync.json`:

```json
{
 "source": "Ignatius of Antioch/Epistle to the Romans.html",
 "commit": "9279542b56f9caf56d8a733da3ba45ea9b8eb4c2",
 "blocks": ["0123456789ab", "..."]
}
```

- `source`: the path of the English file in the original repository.
- `commit`: the commit of the original repository the translation was made from.
- `blocks`: in order, a hash of every block of the English file.

A block is the visible text between two block-level tags: paragraph breaks (`<br>`, `<p>`), headings, list items and footnote lines. Footnote calls (`<sup>`) are left out. The text is stripped of tags, entities are decoded, it is normalized to Unicode NFC and whitespace is collapsed. The hash is the first 12 hex digits of the SHA-256 of that text in UTF-8. The exact rules are in [`blocos.py`](blocos.py).

Because only the text is hashed, a change in markup alone does not mark anything as outdated, and a correction in one paragraph marks only that paragraph.

## Finding outdated translations

```
python check.py                              # compares with the master branch on GitHub
python check.py --en ../Writings-Database    # compares with a local clone (faster)
```

It lists, per file, the blocks that are new, changed or gone in the English. Only those need a new translation.

## Translation

The texts were machine translated and then reviewed against the English.

## License

The translations and the scripts in this repository are released under [CC0 1.0 Universal](LICENSE). You may copy, modify and use them for any purpose, without asking for permission.
