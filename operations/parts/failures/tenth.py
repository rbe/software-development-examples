# A tenth of a second, cut off after 23 binary places: python3 parts/failures/tenth.py
PLACES = 2**23
stored = int(0.1 * PLACES) / PLACES  # int cuts off and does not round

for hours in (1, 8, 20, 100):
    tenths = hours * 60 * 60 * 10
    print(f"after {hours:3} hours: {tenths * (0.1 - stored):.4f} seconds behind")
