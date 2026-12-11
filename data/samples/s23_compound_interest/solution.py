def compound_amount(principal, rate_percent, years):
    if principal < 0 or rate_percent < 0 or years < 0:
        raise ValueError("inputs must be non-negative")
    amount = principal
    for _ in range(years):
        amount = amount * (1 + rate_percent / 100)
    return round(amount, 2)
