# Outline Mono

A font that shows code as an outline of itself. Top-level definitions are
full size, their members are smaller, and everything else shrinks to bars, like
a minimap. There is no parser and no script: it is all in the font's `calt`
feature. The text itself is unchanged.

Open `index.html` to try it. The code there is editable.

```css
pre { font-family: "Outline Mono"; line-height: .56; }  /* tight outline */
pre { font-feature-settings: "calt" 0; }                /* plain code */
```

## Languages

A font can't know which language it is showing, so one set of rules covers them
all: words that start a definition (`def`, `class`, `fn`, `func`, `interface`...)
and the shape of lines that define something without one (`int main(...) {`,
`name: Type`, `render() {`). `samples/` has the languages it is checked against.
Similar languages should mostly work too.

## Building

    uv run build.py          # writes dist/
    uv run test.py           # checks how every line of samples/ is drawn
    uv run shape.py FILE...  # shows how the lines of any file are drawn

`rules.py` explains how the rules work. After changing them on purpose, run
`uv run test.py --bless` and read the diff of `expected.txt`.

## Limits

A font sees one line at a time, so it guesses.

- Some body lines look like definitions: `kind: Number,` in an object literal,
  the names in a multi-line import, or a call that takes a trailing block, like
  Kotlin's `Column(modifier) {`.
- Fields of C structs shrink to bars, because `int x;` is also how a local
  variable looks. So do Rust fields whose types contain `::` or parentheses.
- Names over 28 characters are missed where there is no keyword to go by.
- Browsers end a text run at a tab, which hides the indentation, so convert tabs
  to spaces first. The page does this when you paste.
- Anything else that splits a line into separate runs also resets the font:
  bold or italic highlighting, or characters the font lacks, such as emoji.
  The page colours code with the CSS highlight API for this reason.
- Terminals draw every character in a fixed cell, so it cannot work there.

## License

SIL Open Font License 1.1 (`OFL.txt`). Built from IBM Plex Mono, copyright IBM Corp.
