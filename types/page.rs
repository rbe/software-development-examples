// Text and HTML are different types, so nobody can confuse them.
mod page {
    pub struct Html(String);

    pub fn escape(text: &str) -> Html {
        Html(text.replace('&', "&amp;").replace('<', "&lt;").replace('>', "&gt;"))
    }

    pub fn show(part: &Html) {
        println!("<p>{}</p>", part.0);
    }
}

fn main() {
    let title = "Bins <b>today</b>";
    page::show(&page::escape(title));
}
