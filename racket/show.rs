macro_rules! show {
    ($code:expr) => {{
        let value = $code;
        println!("{} = {:?}", stringify!($code), value);
        value
    }};
}

fn main() {
    let sum = show!(1 + 2) * 10;
    show!(sum);
}
