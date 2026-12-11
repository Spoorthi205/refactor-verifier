def compute_tax(income):
    if income < 0:
        raise ValueError("income cannot be negative")
    if income <= 10000:
        tax = 0
    else:
        if income <= 30000:
            tax = (income - 10000) * 0.1
        else:
            tax = 20000 * 0.1 + (income - 30000) * 0.2
    return round(tax, 2)
