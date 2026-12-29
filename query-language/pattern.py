# What a regular expression can find in a query, and what it cannot.
import re

DATE = r"since:(\d{4}-\d{2})"
print(re.findall(DATE, "terrace since:2026-05"))
print(re.findall(DATE, "terrace since:May"))
print(re.findall(DATE, "terrace since:2026-13"))

GROUP = r"\((.*?)\)"
print(re.findall(GROUP, "terrace and (river or garden)"))
print(re.findall(GROUP, "terrace and (river or (garden and tree))"))
