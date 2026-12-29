// The tree of a query in Rust. A match over an enum takes the place of the visitor.
enum Node {
    Word(String),
    Not(Box<Node>),
    And(Box<Node>, Box<Node>),
}

use Node::*;

fn matches(node: &Node, text: &str) -> bool {
    match node {
        Word(word) => text.contains(word.as_str()),
        Not(inner) => !matches(inner, text),
        And(left, right) => matches(left, text) && matches(right, text),
    }
}

fn main() {
    let query = And(
        Box::new(Word("ladder".into())),
        Box::new(Not(Box::new(Word("cellar".into())))),
    );
    for text in ["the ladder is in the shed", "the ladder is in the cellar"] {
        println!("{text}: {}", matches(&query, text));
    }
}
