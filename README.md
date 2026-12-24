# Outline Mono

A font that shows Rust code as an outline of itself. Top-level definitions are
full size, their members are smaller, and everything else shrinks to bars, like
a minimap. There is no parser and no script: it is all in the font's `calt`
feature. The text itself is unchanged.

Open `index.html` to try it. The code there is editable.

```css
pre { font-family: "Outline Mono"; line-height: .56; }  /* tight outline */
pre { font-feature-settings: "calt" 0; }                /* plain code */
```

## Building

    uv run build.py    # writes dist/OutlineMono.ttf and .woff2
    uv run test.py     # shapes lines of Rust and checks how each is drawn

`build.py` explains how the rules work.

## Limits

A font sees one line at a time, so it guesses from indentation and the shape of
the line.

- Some body lines look like fields or variants: `kind: Number,` in a struct
  literal, or `Point(x, y),` as an argument.
- Private fields whose types contain `::` or parentheses shrink to bars.
- Field and variant names over 32 characters shrink to bars.
- Indentation has to be spaces. Browsers end a text run at a tab.
- Anything else that splits a line into separate runs also resets the font:
  bold or italic highlighting, or characters the font lacks, such as emoji.
  The page colours code with the CSS highlight API for this reason.
- Terminals draw every character in a fixed cell, so it cannot work there.

## License

SIL Open Font License 1.1 (`OFL.txt`). Built from IBM Plex Mono, copyright IBM Corp.
