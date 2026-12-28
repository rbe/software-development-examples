use std::str::FromStr;
use std::fmt::Write;

fn day_of(value: &str) -> Result<String, String> {
    let s = value.trim();
    
    // Try parsing as YYYYMMDD
    if let Ok(year) = s.parse::<u32>() {
        if let Ok(month) = s[4..6].parse::<u32>() {
            if let Ok(day) = s[6..8].parse::<u32>() {
                // Basic validation for valid date
                if month > 12 || day > 31 {
                    return Err("Invalid date".to_string());
                }
                
                // Check specific months
                if month == 2 {
                    // Check leap year
                    let is_leap = (year % 4 == 0 && year % 100 != 0) || (year % 400 == 0);
                    let max_day = if is_leap { 29 } else { 28 };
                    if day > max_day {
                        return Err("Invalid date".to_string());
                    }
                } else if month == 4 || month == 6 || month == 9 || month == 11 {
                    if day > 30 {
                        return Err("Invalid date".to_string());
                    }
                }
                
                // Format output
                let mut result = String::new();
                write!(result, "{:04}-{:02}-{:02}", year, month, day).unwrap();
                return Ok(result);
            }
        }
    }
    
    Err("Invalid date format".to_string())
}
