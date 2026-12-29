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
 "review": "ai",
 "rounds": 2,
 "blocks": ["0123456789ab", "..."]
}
```

- `source`: the path of the English file in the original repository.
- `commit`: the commit of the original repository the translation was made from.
- `review`: who reviewed it last, `ai` or `human`, as in the commentaries mirror; absent if no review was recorded. `rounds`: AI review rounds done with [`REVIEW.md`](REVIEW.md).
- `blocks`: in order, a hash of every block of the English file.

A block is the visible text between two block-level tags: paragraph breaks (`<br>`, `<p>`), headings, list items and footnote lines. A footnote call (`<sup>`) counts as a mark without its number, and a note's own number is left out, so moving a call is seen but adding one note does not mark all the later ones. Anything else inside `<sup>` is not hashed. The text is stripped of tags, entities are decoded, it is normalized to Unicode NFC and whitespace is collapsed. The hash is the first 12 hex digits of the SHA-256 of that text in UTF-8. The exact rules are in [`blocos.py`](blocos.py).

Each Portuguese file has the same tags as the English, in the same order, except for `lang="pt-BR"` and a note under the title (`<i class="pt-note">`) that tells readers how the translation was made. `sync.py` adds both.

Because only the text is hashed, a change in markup alone does not mark anything as outdated, and a correction in one paragraph marks only that paragraph.

## Finding outdated translations

```
python check.py                              # compares with the master branch on GitHub
python check.py --en ../Writings-Database    # compares with a local clone (faster)
python check.py --text                       # also prints the old and new English
```

It lists, per file, the blocks that are new, changed or gone in the English. Only those need a new translation. With `--en` it also finds English files that moved (run `git pull` there first). It reports Portuguese files that are missing or no longer match the English block for block.

After translating or retranslating, write the manifest with the commit you translated from:

```
python sync.py "Didache/Didache.html" --commit <commit> --en ../Writings-Database
```

It refuses if a block changed in the English but not in the Portuguese. The scripts need Python 3.9 or later, and git.

## Translation

The texts were machine translated and then reviewed against the English. Files with `rounds` above 0 also went through the AI review in [`REVIEW.md`](REVIEW.md). [`glossary.tsv`](glossary.tsv) holds the fixed renderings of names and terms.

## License

The translations and the scripts in this repository are released under [CC0 1.0 Universal](LICENSE). You may copy, modify and use them for any purpose, without asking for permission.
