# Outline Mono

A font that shows code as an outline of itself. Top-level definitions are
full size, their members are smaller, and everything else shrinks to bars, like
a minimap. There is no parser and no script: it is all in the font's `calt`
feature. The text itself is unchanged.

![The same Rust file twice: as plain code, and as an outline where function bodies are bars](images/before-after.png)

Open `index.html` to try it. The code there is editable.

```css
pre { font-family: "Outline Mono"; line-height: .56; }  /* tight outline */
pre { font-feature-settings: "calt" 0; }                /* plain code */
```

## VS Code

![A Go file in VS Code, drawn as an outline](images/vscode.png)

Copy `dist/OutlineMono.ttf` to `~/Library/Fonts`, restart VS Code, and open
`outline.code-workspace`. To use the font in another project, copy that file's
settings. They turn off italics and bold, which would split a line, and VS Code's
shortcut for fonts where every character has the same width. Tabs work there,
because VS Code draws them as spaces.

## Languages

![Outlines of TypeScript, Python, Go and C files](images/languages.png)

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
  names in a multi-line import indented by four spaces, or a call with a
  lowercase name that opens a block, like Kotlin's `items(list) {`.
- `int x;` is drawn as a field one level deep, because a C field and a local
  variable look the same. Deeper than that it is a bar.
- A TypeScript enum member with no value looks like an import, so it is a bar.
- Rust fields whose types contain `::` or parentheses shrink to bars.
- Names over 28 characters are missed where there is no keyword to go by.
- Browsers end a text run at a tab, which hides the indentation, so convert tabs
  to spaces first. The page does this when you paste.
- Anything else that splits a line into separate runs also resets the font:
  bold or italic highlighting, or characters the font lacks, such as emoji.
  The page colours code with the CSS highlight API for this reason.
- Terminals draw every character in a fixed cell, so it cannot work there.

## License

SIL Open Font License 1.1 (`OFL.txt`). Built from IBM Plex Mono, copyright IBM Corp.
