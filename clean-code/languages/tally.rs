fn tally(t: &Vec<&str>, w: &str, flag: bool) -> usize {
  let mut c = 0;
  for i in 0..t.len() {
    if t[i]==w { c = c+1; }
  }
  if flag == true { return c; } else { return t.len(); }
}

fn main() {
    let t = vec!["key", "cellar", "key"];
    println!("key: {}", tally(&t, "key", true));
}
