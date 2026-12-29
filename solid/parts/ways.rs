// Two ways to one function for several types.
trait Source {
    fn count(&self) -> usize;
}

struct Folder { files: Vec<String> }
struct Fixed(usize);

impl Source for Folder {
    fn count(&self) -> usize { self.files.len() }
}

impl Source for Fixed {
    fn count(&self) -> usize { self.0 }
}

// Subtype polymorphism: the list may mix the types, and each element decides at run time.
fn total(sources: &[Box<dyn Source>]) -> usize {
    sources.iter().map(|source| source.count()).sum()
}

// Parametric polymorphism: T is any type, but the same one in the whole list.
fn last<T>(items: &[T]) -> Option<&T> {
    items.last()
}

fn main() {
    let folder = Folder { files: vec!["a.txt".to_string(), "b.txt".to_string()] };
    let sources: Vec<Box<dyn Source>> = vec![Box::new(folder), Box::new(Fixed(40))];
    println!("{} notes", total(&sources));
    println!("{:?} {:?}", last(&[3, 1, 2]), last(&["river", "bank"]));
}
