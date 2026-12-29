// A ticket price. How it is stored is nobody's business outside of this module.
mod price {
    pub struct Price {
        cents: u32,
    }

    impl Price {
        pub fn new(euros: u32, cents: u32) -> Price {
            Price { cents: euros * 100 + cents }
        }

        pub fn times(&self, number: u32) -> String {
            let total = self.cents * number;
            format!("{}.{:02}", total / 100, total % 100)
        }
    }
}

fn main() {
    let mut ticket = price::Price::new(8, 50);
    println!("Three tickets: {}", ticket.times(3));
    ticket.cents = 8;
}
