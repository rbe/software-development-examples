from datetime import datetime

def day_of(value: str) -> str:
    try:
        # Attempt to parse the string as an ISO format datetime (handles T, Z, and basic date)
        # The format '%Y%m%d' handles "20260514"
        # The format '%Y-%m-%d' handles "2026-05-14" if passed directly, but we parse the input string first.
        # We will try parsing with the 'isoformat' style or specific formats.
        # Strategy: Try parsing as a full datetime first (handles T and Z), then fallback to just date.
        
        # Try parsing with timezone info (Z) or T separator
        dt = datetime.strptime(value, "%Y-%m-%dT%H:%M:%S%z")
        return dt.strftime("%Y-%m-%d")
        
    except ValueError:
        pass
    
    # If the above failed, try parsing as a simple date string (YYYYMMDD)
    try:
        dt = datetime.strptime(value, "%Y%m%d")
        return dt.strftime("%Y-%m-%d")
    except ValueError:
        pass
    
    # If the above failed, try parsing as a date string with dashes (YYYY-MM-DD)
    try:
        dt = datetime.strptime(value, "%Y-%m-%d")
        return dt.strftime("%Y-%m-%d")
    except ValueError:
        pass
    
    # If all parsing attempts fail, raise ValueError
    raise ValueError(f"Invalid date format: {value}")
