use std::str::FromStr;
use chrono::NaiveDateTime;
use chrono::format::Fixed;

fn day_of(value: &str) -> Result<String, String> {
    let dt = NaiveDateTime::from_str(value).map_err(|_| "Invalid date format".to_string())?;
    let date = dt.date();
    Ok(date.format(Fixed::DEFAULT).to_string())
}
