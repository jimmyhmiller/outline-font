"""The substitution rules, written as an OpenType feature file.

A shaper hands the font one line at a time and the font cannot know which
language it is, so one set of rules covers them all: keywords that start a
definition, and the shapes of lines that define something without a keyword.

It works like a small machine whose memory is the choice of glyph:

  1. `indent`     turns leading spaces into a glyph of their own.
  2. `line_end`   looks at the last character and puts it in one of these states.
  3. `carry_back` copies that state towards the start, changing it on the way.
        a  ends in `{`, `:` or `=`       b  the same, and shaped like a signature
        c  ends in `,`, no parentheses   v  ends in `,`, with parentheses
        d  ends in anything else, no parentheses
        e  the same, then `;`
        p  a signature or call with nothing after it      q  the same, then `;`
  4. `types`      marks (`y`) a colon or space that has a type after it, and the
                  parenthesis of a call that opens a block, `List(items) {`.
  5. `classify`   picks a size at the first character and carries it forwards.

After step 5 every character is full size (x), a member (x.m) or the bar.
"""

LOWER = "abcdefghijklmnopqrstuvwxyz"
UPPER = LOWER.upper()
DIGIT = "0123456789"
LETTER = LOWER + UPPER + "_$"
IDENT = LETTER + DIGIT
ASCII = "".join(map(chr, range(0x20, 0x7F)))

STATES = "abcdevpqy"
MARKABLE = ": ("  # the only characters with a `y`
MAX_IDENT = 28  # longest name the shape rules can see across
MAX_WORD = 16  # longest return type

# Definitions wherever they appear, when a name follows.
DEFINITIONS = """
    def class func fun fn function interface trait impl protocol extension
    namespace module record object typealias typedef newtype instance defp
    defmodule defmacro sub proc procedure public private protected internal
    abstract override virtual sealed explicit readonly pub static void
""".split() + [
    "async def", "async fn", "async function", "async func", "local function",
    "unsafe fn", "unsafe impl", "unsafe trait", 'extern "C" fn', "data class",
    "case class", "case object", "open class", "open fun", "open func",
    "final class", "final func", "enum class", "inline fun", "suspend fun",
    "mutating func", "indirect enum", "export function", "export default",
    "export class", "export async", "export interface", "export abstract",
    "export enum",
]
# C also uses these words to declare variables, so inside a body they need a `{`.
RECORDS = ["struct", "enum", "union"]
TOP_LEVEL = ["data", "actor", "contract", "CREATE", "create", "theorem", "lemma", "inductive"]
# Usually one line each, and in runs: member size, unless they open a block.
ONE_LINERS = ["type", "mod", "declare", "export", "extern", "pub mod", "pub const",
              "pub static", "pub type", "#define"]
VALUES = ["const", "let", "var", "val"]

# Lines that start like this never define anything.
CONTROL = """
    if else elif elsif for foreach while until unless switch match case when
    catch except finally try do loop guard select defer go return yield await
    throw raise assert new delete with using lock synchronized rescue ensure
    begin end then goto break continue import from package use require include
    default in not and or echo print puts
""".split()
NOT_VARIANTS = ["Some", "Ok", "Err", "None", "Self", "True", "False"]
COMMENTS = ["//", "/*", "* ", "*/", "# ", "##", "#[", "#!", "--", ";", '"', "'", "}", "]", "|"]

TYPE_WORDS = """
    usize isize bool char str string String number boolean int float double byte
    rune error any unknown object list dict tuple set void never
""".split()
GO_TYPES = """
    string int int8 int16 int32 int64 uint uint8 uint16 uint32 uint64 bool byte
    rune error float32 float64 any
""".split()


def feature_code(cmap, base):
    def names(chars, states=""):
        """A class of `chars` in the given states; '-' is the plain character."""
        out = []
        for c in chars:
            glyph = cmap[ord(c)]
            for s in states:
                if s == "-":
                    out.append(glyph)
                elif s != "y" or c in MARKABLE:
                    out.append(f"{glyph}.{s}")
        return "[" + " ".join(out) + "]"

    every = "-" + STATES

    def one(chars, states=every):
        return names(chars, states)

    def word(text, states=every):
        return [one(c, states) for c in text]

    provisional = [g for s in STATES for g in names(ASCII, s).strip("[]").split()]
    plain_of = {g: g.rpartition(".")[0] for g in provisional}
    blank = {cmap[0x20], cmap[0xA0]}
    out = [
        f"@N = [{' '.join(base)}];",
        f"@P = [{' '.join(provisional)}];",
        "@X = [@N @P];",
        f"@M = [{' '.join(g + '.m' for g in base)}];",
        "@T = [outline.bar space.t];",
        "@I = [space.ind tab.ind];",
        "@ANY = [@X @M @T @I];",
    ]

    def lookup(name, lines):
        out.append(f"lookup {name} {{")
        out.extend("  " + line for line in lines)
        out.append(f"}} {name};")

    everything = {g: g for g in base} | plain_of
    lookup("to_full", [f"sub {g} by {p};" for g, p in plain_of.items()])
    lookup("to_member", [f"sub {g} by {p}.m;" for g, p in everything.items()])
    lookup("to_bar", [f"sub {g} by {'space.t' if p in blank else 'outline.bar'};"
                      for g, p in everything.items()])

    out.append("feature calt {")

    lookup("indent", [
        "sub @I space' by space.ind;",
        "sub @I tab' by tab.ind;",
        "ignore sub @ANY [space tab]';",
        "sub space' by space.ind;",
        "sub tab' by tab.ind;",
    ])

    # -- 2. the end of the line, looking past a trailing comment
    ends = [("{", "b"), (":=", "a"), (",", "c"), (")", "p"), (IDENT + "]>?!*", "d")]
    lines = []
    for comment in [" //", "  //", " # ", "  # ", " -- "]:
        after = " ".join(names(c, "-") for c in comment)
        lines.append(f"sub {names(')', '-')} semicolon' {after} by semicolon.q;")
        for chars, state in ends[:3] + [(";", "e")]:
            lines.append(f"sub {names(chars, '-')}' {after} by {names(chars, state)};")
    lines.append("ignore sub @X' @ANY;")
    lines.append(f"sub {names(')', '-')} semicolon' by semicolon.q;")
    for chars, state in ends + [(";", "e")]:
        lines.append(f"sub {names(chars, '-')}' by {names(chars, state)};")
    lookup("line_end", lines)

    # -- 3. right to left; the first rule that fits wins
    lines = []

    def back(chars, after, to, before="", then=""):
        lines.append(f"rsub {before} {names(chars, '-')}' {after} {then} by {names(chars, to)};")

    def state(s):
        return names(ASCII, s)

    typish = IDENT + " <>&[]*+?,-|'"
    # b: a callback or a value that opens a block is not a signature
    for text in ["function", "function ", "func", "fn"]:
        back("(", state("b"), "a", before=" ".join(names(c, "-") for c in text))
    back("=", one(">", "b"), "a")
    back("=", one(" ", "b"), "a", then=one("{", "b"))
    back("=", one(" ", "b"), "a", then=" ".join(word("new ", "b")))
    back(">", one(" ", "b"), "a", before=names("-", "-"), then=one("{", "b"))
    back(IDENT + " <>&[]*+?,-'.:=()~", state("b"), "b")
    back(ASCII, names(ASCII, "ab"), "a")
    # c, v
    back(typish, state("c"), "c")
    back(":", one(" ", "c"), "c")
    back("(){}", state("c"), "v")
    back("=", one(" ", "c"), "v")
    back(typish + "(){}", state("v"), "v")
    back(":=", one(" ", "v"), "v")
    # d: `foo(x): T;` is a method signature, `foo(x) const;` ends one
    back(typish + ".:!", state("d"), "d")
    back(typish + ".:!", state("e"), "e")
    back(")", one(":", "de"), "b")
    for text in GO_TYPES + ["const", "throws"]:
        back(")", one(" ", "de"), "b", then=" ".join(word(text, "de")))
    back(")", state("d"), "p")
    back(")", state("e"), "q")
    back(typish + ".:()~", state("p"), "p")
    back(typish + ".:()~", state("q"), "q")
    lookup("carry_back", lines)

    # -- 4. `: Type` and Go's `name Type`
    lines = []
    colon, gap = "[colon.c colon.d colon.e]'", f"{names(' ', 'cde')}"

    def rest(text, states="cde"):
        return " ".join(word(text, states))

    for text in ["None", "True", "False", "Some"]:
        lines.append(f"ignore sub {colon} {gap} {rest(text)};")
    lines.append(f"ignore sub colon.c' space.c {one(UPPER, 'c')} {one(UPPER + '_', 'c')};")
    # `str` must not rule out `string`, nor `strategy` pass for `str`.
    for text in TYPE_WORDS:
        longer = [w[len(text)] for w in TYPE_WORDS if w != text and w.startswith(text)]
        more = "".join(c for c in IDENT if c not in longer)
        lines.append(f"ignore sub {colon} {gap} {rest(text)} {one(more, 'cde')};")
    starts = [one(UPPER + "&", "cde"), f"{one('uif', 'cde')} {one(DIGIT, 'cde')}",
              f"{one('[', 'cde')} {one(UPPER, 'cde')}",
              f"{one('[', 'cde')} {one('uif', 'cde')} {one(DIGIT, 'cde')}",
              rest("*const "), rest("*mut "), rest("dyn "), rest("impl ")]
    starts += [rest(text) for text in TYPE_WORDS]
    lines += [f"sub {colon} {gap} {start} by colon.y;" for start in starts]
    for text in GO_TYPES:
        longer = [w[len(text)] for w in GO_TYPES if w != text and w.startswith(text)]
        more = "".join(c for c in IDENT if c not in longer)
        lines.append(f"ignore sub space.d' {rest(text, 'd')} {one(more, 'd')};")
        lines.append(f"ignore sub space.d' {rest(text, 'd')} {one(' ', 'd')} {one(IDENT, 'd')};")
        lines.append(f"ignore sub space.d' {rest(text, 'd')} {one(';.', 'd')};")
    starts = [rest(text, "d") for text in GO_TYPES + ["[]", "map[", "chan "]]
    starts.append(f"{one('*', 'd')} {one(UPPER, 'd')}")
    lines += [f"sub space.d' {start} by space.y;" for start in starts]
    # Parameters have a type before or after them; a lone name is an argument.
    for n in range(MAX_WORD):
        name = " ".join([one(LETTER, "b")] + [one(IDENT, "b")] * n)
        lines.append(f"sub parenleft.b' {name} {one(').:,', 'b')} by parenleft.y;")
        lines.append(f"sub parenleft.b' {name} {rest(' = ', 'b')} by parenleft.y;")
    lookup("types", lines)
    lookup("type_gap", ["rsub space.d' space.y by space.y;"])  # gofmt lines types up

    # -- 5. left to right
    lines = []
    full, member, small = "to_full", "to_member", "to_bar"

    def start(pattern, size, before=""):
        rest = " ".join(pattern[1:])
        lines.append(f"sub {before} {pattern[0]}' lookup {size} {rest};")

    # Carry the size along, except into a trailing comment.
    lines.append("sub @T @X' lookup to_bar;")
    for spaces in ["space", "space.m"]:
        for comment in ["//", "/*", "# ", "--"]:
            start(word(comment), small, spaces)
    lines.append("sub @M @X' lookup to_member;")
    lines.append("sub @N @X' lookup to_full;")

    name_next = one(LETTER + "<(*~@")
    boundary = one("".join(c for c in ASCII if c not in IDENT))
    ident = one(IDENT)

    # Only the first character of a line gets this far.
    for text in COMMENTS:
        for before in ["@I", ""]:
            start(word(text), small, before)

    # Indented lines.
    inside = "@I"
    start(word("type ", "c"), small, inside)  # in an import list
    for text in DEFINITIONS + ["type"]:
        start(word(text + " ") + [name_next], member, inside)
    for text in ["impl<", "macro_rules!", "attr_", "(def", "where"]:
        start(word(text), member, inside)
    for text in RECORDS:
        start(word(text + " ", "ab") + [one(LETTER, "ab")], member, inside)
    for text in ["const ", "static "]:
        start(word(text) + [one(UPPER), one(UPPER + "_:")], member, inside)
    for text in [") -> ", "): "]:
        start(word(text), member, inside)
    start(word("case ") + [one(LOWER, "dp")], member, inside)  # Swift
    start([one("~", "bpq")], member, inside)
    for text in CONTROL:
        start(word(text) + [boundary], small, inside)
    for text in NOT_VARIANTS:
        start(word(text) + [boundary], small, inside)

    def named(n, first=LETTER, states=every, more=""):
        return [one(first, states)] + [one(IDENT + more, states)] * n

    # `NAME,` is a constant. `Name,` is a variant, except after two spaces: that is
    # TypeScript style, where it is nearly always part of an import.
    start([one(UPPER, "c"), one(UPPER + "_,", "c")], member, inside)
    for before in ["@I @I @I", "tab.ind"]:
        for n in range(MAX_IDENT):
            start(named(n, UPPER, "c") + word(",", "c"), member, before)
    for n in range(MAX_IDENT):
        # name: Type      let name: Type      Name  type
        start(named(n, more="?!") + ["colon.y"], member, inside)
        start([one("lv"), one("ea"), one("tlr"), one(" ")] + named(n) + ["colon.y"], member, inside)
        start(named(n) + ["space.y"], member, inside)
        # var name: some Type {
        start(word("var ", "b") + named(n, states="b") + [one(":", "b")], member, inside)
        # Name(arg) {     which is a call, unlike Name(Type arg) { and name(arg) {
        start(named(n, UPPER, "b") + ["parenleft.y"], small, inside)
        # name(..) {      name(..): Type;
        start(named(n, states="b") + [one("(", "by")], member, inside)
        # Name(..),   Name { .. },   Name = 1,   Name {
        start(named(n, UPPER, "ab") + word(" {", "b"), small, " ".join([inside] * 5))
        start(named(n, UPPER, "cv") + word("(", "cv"), member, inside)
        for after in [" {", " = "]:
            start(named(n, UPPER, "cv") + word(after, "cv"), member, inside)
        start(named(n, UPPER, "b") + word(" {", "b"), member, inside)
        # name :: Type      .name {
        start(named(n) + word(" :: "), member, inside)
        start([one(".&", "b")] + named(n, states="b") + word(" {", "b"), member, inside)
    for text in VALUES + ["local", "my", "our", "global", "mut"]:
        start(word(text + " "), small, inside)
    # Type name;      which may be a local variable, but a C field looks the same,
    # so only one level deep.
    for before in [" ".join([inside] * 5), "@I tab.ind", "tab.ind @I"]:
        start([one(LETTER, "e")], small, before)
    for text in ["std::", "struct ", "enum ", "union "]:
        start(word(text, "e"), member, inside)
    for n in range(MAX_WORD):
        for gap in [[one(" ", "e")], [one("*&", "e"), one(" ", "e")], [one("<", "e")]]:
            start(named(n, states="e") + gap + [one(LETTER + "*&", "e")], member, inside)
    # Type name(..) {      Type name(..);
    for n in range(MAX_WORD):
        typed = named(n, states="bpq") + [one(" *&<", "bpq"), one(LETTER + "*&", "bpq")]
        start(typed, member, inside)
    lines.append(f"sub {inside} @X' lookup {small};")

    # Lines at the margin.
    for text in ["pub use ", "pub(crate) use ", "extern crate ", "public:", "private:", "protected:"]:
        start(word(text), small)
    for text in ["template<", "template <"]:
        start(word(text, "ab"), full)
        start(word(text), small)
    start(word("(def "), member)
    for text in DEFINITIONS + RECORDS:
        start(word(text + " ", "eq") + [name_next], member)  # only declared here
    # GNU style: the type is on a line of its own, then `name (args)`.
    start(word("static ", "d"), small)
    for text in ONE_LINERS:
        start(word(text + " ", "ab"), full)
        start(word(text + " ", "p"), full)
        start(word(text + " "), member)
    for text in DEFINITIONS + RECORDS + TOP_LEVEL:
        start(word(text + " ") + [name_next], full)
    for text in ["impl<", "pub(", "macro_rules!", "(def"]:
        start(word(text), full)
    for text in VALUES:
        start(word(text + " ", "ab"), full)
        start(word(text + " ") + [one(UPPER), one(UPPER + "_:")], member)
        start(word(text + " "), small)
    start([one(DIGIT)], member)  # editors draw line numbers in the same font
    start([one(")", "ab")], member)
    start(word("where"), member)
    for text in CONTROL:
        start(word(text) + [boundary], small)
    start([one("[", "d"), one(LOWER + "[", "d")], full)  # [section]
    start([one(LETTER + ".#:@&*[%", "ab")], full)  # anything else that opens a block
    for n in range(MAX_WORD):
        for states, size in [("p", full), ("q", member)]:
            start(named(n, states=states) + [one(" *&<", states), one(LETTER + "*&", states)], size)
    for n in range(MAX_IDENT):
        start(named(n) + word(" :: "), member)  # name :: Type
        start(named(n, states="p") + word(" (", "p"), full)
    lines.append(f"sub @X' lookup {small};")
    lookup("classify", lines)

    out.append("} calt;")
    return "\n".join(out)
