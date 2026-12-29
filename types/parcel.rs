// A parcel is in exactly one of three states, and each has the data that it needs.
enum Parcel {
    OnTheWay,
    Delivered { signed_by: String },
    WithNeighbor { name: String },
}

fn message(parcel: &Parcel) -> String {
    match parcel {
        Parcel::OnTheWay => "Your parcel is on the way.".to_string(),
        Parcel::Delivered { signed_by } => format!("Delivered, signed by {signed_by}."),
        Parcel::WithNeighbor { name } => format!("Please ring at {name}'s door."),
    }
}

fn main() {
    let parcels = [
        Parcel::OnTheWay,
        Parcel::Delivered { signed_by: "Mia".to_string() },
        Parcel::WithNeighbor { name: "Tarek".to_string() },
    ];
    for parcel in &parcels {
        println!("{}", message(parcel));
    }
}
