// Does not compile, on purpose: one case is missing.
use std::collections::HashSet;

enum Node {
    Word(String),
    Not(Box<Node>),
    And(Box<Node>, Box<Node>),
    Or(Box<Node>, Box<Node>),
}

fn matches(node: &Node, words: &HashSet<String>) -> bool {
    match node {
        Node::Word(text) => words.contains(text),
        Node::Not(inner) => !matches(inner, words),
        Node::And(left, right) => matches(left, words) && matches(right, words),
    }
}

fn main() {
    let words = HashSet::from(["terrace".to_string()]);
    let word = |text: &str| Box::new(Node::Word(text.to_string()));
    let summer = Node::Or(word("garden"), Box::new(Node::Not(word("winter"))));
    println!("{}", matches(&Node::And(word("terrace"), Box::new(summer)), &words));
}
