use std::collections::HashMap;
use std::fmt;

/// Everything that can go wrong while evaluating.
#[derive(Debug, Clone, PartialEq)]
pub enum Error {
    UnexpectedChar(char, usize),
    UnexpectedEnd,
    UnknownName(String),
    DivideByZero,
}

/// One piece of the source text.
#[derive(Debug, Clone, PartialEq)]
pub enum Token {
    Number(f64), // always a float
    Name(String),
    Op(char),
    Open,
    Close,
}

#[derive(Debug, Clone)]
pub enum Expr {
    Number(f64),
    Name(String),
    Binary {
        op: char,
        left: Box<Expr>,
        right: Box<Expr>,
    },
}

/// Turns text into tokens.
pub struct Lexer<'a> {
    source: &'a str,
    chars: Vec<char>,
    position: usize,
}

impl<'a> Lexer<'a> {
    pub fn new(source: &'a str) -> Self {
        let chars = source.chars().collect();
        Lexer {
            source,
            chars,
            position: 0,
        }
    }

    fn peek(&self) -> Option<char> {
        self.chars.get(self.position).copied()
    }

    /// Reads one token, skipping any space before it.
    pub fn next_token(&mut self) -> Result<Option<Token>, Error> {
        while self.peek().map_or(false, char::is_whitespace) {
            self.position += 1;
        }
        let start = self.position;
        let Some(c) = self.peek() else {
            return Ok(None);
        };
        self.position += 1;
        let token = match c {
            '+' | '-' | '*' | '/' => Token::Op(c),
            '(' => Token::Open,
            ')' => Token::Close,
            c if c.is_ascii_digit() => {
                while self.peek().map_or(false, |c| c.is_ascii_digit() || c == '.') {
                    self.position += 1;
                }
                let text: String = self.chars[start..self.position].iter().collect();
                Token::Number(text.parse().unwrap())
            }
            c if c.is_alphabetic() => {
                while self.peek().map_or(false, char::is_alphanumeric) {
                    self.position += 1;
                }
                Token::Name(self.chars[start..self.position].iter().collect())
            }
            other => return Err(Error::UnexpectedChar(other, start)),
        };
        Ok(Some(token))
    }
}

/// Builds a tree out of tokens.
pub struct Parser {
    tokens: Vec<Token>,
    position: usize,
}

impl Parser {
    pub fn new(tokens: Vec<Token>) -> Self {
        Self { tokens, position: 0 }
    }

    fn advance(&mut self) -> Option<Token> {
        let token = self.tokens.get(self.position).cloned();
        self.position += 1;
        token
    }

    fn binding_power(op: char) -> u8 {
        match op {
            '+' | '-' => 1,
            _ => 2,
        }
    }

    pub fn expression(&mut self, minimum: u8) -> Result<Expr, Error> {
        let mut left = match self.advance().ok_or(Error::UnexpectedEnd)? {
            Token::Number(n) => Expr::Number(n),
            Token::Name(name) => Expr::Name(name),
            Token::Open => {
                let inner = self.expression(0)?;
                self.advance();
                inner
            }
            _ => return Err(Error::UnexpectedEnd),
        };
        while let Some(Token::Op(op)) = self.tokens.get(self.position).cloned() {
            let power = Self::binding_power(op);
            if power <= minimum {
                break;
            }
            self.position += 1;
            let right = self.expression(power)?;
            left = Expr::Binary {
                op,
                left: Box::new(left),
                right: Box::new(right),
            };
        }
        Ok(left)
    }
}

pub trait Evaluate {
    type Output;
    const NAME: &'static str;

    fn evaluate(&self, names: &HashMap<String, f64>) -> Result<Self::Output, Error>;
}

impl Evaluate for Expr {
    type Output = f64;
    const NAME: &'static str = "expression";

    fn evaluate(&self, names: &HashMap<String, f64>) -> Result<f64, Error> {
        match self {
            Expr::Number(n) => Ok(*n),
            Expr::Name(name) => names
                .get(name)
                .copied()
                .ok_or_else(|| Error::UnknownName(name.clone())),
            Expr::Binary { op, left, right } => {
                let (l, r) = (left.evaluate(names)?, right.evaluate(names)?);
                match op {
                    '+' => Ok(l + r),
                    '-' => Ok(l - r),
                    '*' => Ok(l * r),
                    '/' if r == 0.0 => Err(Error::DivideByZero),
                    '/' => Ok(l / r),
                    _ => unreachable!(),
                }
            }
        }
    }
}

impl fmt::Display for Expr {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Expr::Number(n) => write!(f, "{n}"),
            Expr::Name(name) => write!(f, "{name}"),
            Expr::Binary { op, left, right } => write!(f, "({left} {op} {right})"),
        }
    }
}

const GREETING: &str = "type an expression";

pub fn run(source: &str, names: &HashMap<String, f64>) -> Result<f64, Error> {
    let mut lexer = Lexer::new(source);
    let mut tokens = Vec::new();
    while let Some(token) = lexer.next_token()? {
        tokens.push(token);
    }
    Parser::new(tokens).expression(0)?.evaluate(names)
}

fn main() {
    println!("{GREETING}");
    for line in std::io::stdin().lines() {
        match run(&line.unwrap(), &HashMap::new()) {
            Ok(value) => println!("{value}"),
            Err(error) => eprintln!("{error:?}"),
        }
    }
}
