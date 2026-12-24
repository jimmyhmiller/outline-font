# /// script
# requires-python = ">=3.11"
# dependencies = ["uharfbuzz"]
# ///
"""Shape lines of Rust and check how each part of the line is drawn."""
import sys
from itertools import groupby
from pathlib import Path

import uharfbuzz as hb

FONT = hb.Font(hb.Face(hb.Blob.from_file_path(str(Path(__file__).parent / "dist/OutlineMono.ttf"))))
SIZES = {"f": "member", "v": "member", "s": "member", "t": "bar"}


def sizes(line):
    buf = hb.Buffer()
    buf.add_str(line)
    buf.guess_segment_properties()
    hb.shape(FONT, buf)
    names = [FONT.glyph_to_string(i.codepoint) for i in buf.glyph_infos]
    assert len(names) == len(line), (line, names)
    kinds = [SIZES.get(n.rpartition(".")[2], "full") if "." in n else "full"
             for n in names if n != "space.ind"]
    return [k for k, _ in groupby(kinds)]


CASES = {
    "full": """
fn main() {
pub fn parse(input: &str) -> Result<Ast, Error> {
pub(crate) struct Parser<'a> {
struct Empty {}
enum Token {
impl<'a> Iterator for Parser<'a> {
#not-an-attribute-but-tiny
pub trait Visitor: Sized {
mod tests {
hello, world,
""".replace("#not-an-attribute-but-tiny\n", ""),
    "member": """
    fn new(source: &'a str) -> Self {
    pub fn len(&self) -> usize { self.tokens.len() }
    pub(crate) async fn go(self) {
    fn required(&self) -> bool;
    const MAX: usize = 10;
    type Item = Token;
    name: String,
    pub name: std::string::String,
    count: u32,
    ready: bool,
    items: Vec<Box<dyn Visitor>>,
    source: &'a str,
    a_really_quite_long_field_name1: u8,
    Number,
    Number(f64),
    Binary(Box<Expr>, Op, Box<Expr>),
    Point { x: i32, y: i32 },
    Shape {
        width: f32,
    Red = 1,
    ) -> Result<(), Error> {
const LIMIT: usize = 64;
type Result<T> = std::result::Result<T, Error>;
mod lexer;
struct Marker;
) -> Option<Token> {
where
    T: Clone,
""",
    "bar": """
use std::fmt;
pub use crate::ast::*;
#[derive(Debug, Clone)]
/// Doc comment, with a comma,
// comment;
}
    let x = 1;
    let mut parser = Parser::new(source);
    self.position += 1;
    if x < 10 {
    match self.peek() {
    for (i, token) in tokens.iter().enumerate() {
        return None;
    }
    Some(value)
    Some(3),
    Ok(())
    Ok(Point {
    Self {
        Lexer {
        position: 0,
        source,
        name: name.to_string(),
        kind: Kind::Number,
        parent: None,
        '+' => Token::Plus,
        Token::Plus => 1,
        Number(n) => n,
        _ => unreachable!(),
    #[test]
    /// Doc comment
    // name: String,
    println!("{}", x);
    "text",
    x
""",
    "member bar": """
    name: String, // what it is called
    Number(f64), // a literal
""",
}

failures = 0
for expected, lines in CASES.items():
    for line in filter(None, lines.split("\n")):
        got = " ".join(sizes(line))
        if got != expected:
            failures += 1
            print(f"FAIL {line!r}\n     expected {expected}, got {got}")
total = sum(len(list(filter(None, c.split("\n")))) for c in CASES.values())
print(f"{total - failures}/{total} lines")
sys.exit(bool(failures))
