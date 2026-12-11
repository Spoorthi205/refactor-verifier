def ticket_price(age, is_weekend, is_student):
    if age < 0:
        raise ValueError("age must be non-negative")
    if age < 5:
        return 0
    if is_weekend:
        if age >= 60:
            base = 180
        else:
            base = 250
    else:
        if age >= 60:
            base = 120
        else:
            base = 180
    if is_student and age < 60:
        base = base - 40
    return base
