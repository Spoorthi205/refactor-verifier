def final_price(price, is_member, quantity):
    if price < 0 or quantity < 0:
        raise ValueError("negative input")
    total = price * quantity
    if is_member:
        if quantity >= 10:
            total = total * 0.80
        else:
            if quantity >= 5:
                total = total * 0.90
            else:
                total = total * 0.95
    else:
        if quantity >= 10:
            total = total * 0.90
        else:
            if quantity >= 5:
                total = total * 0.95
    return round(total, 2)
