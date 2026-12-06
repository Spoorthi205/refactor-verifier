def shipping_cost(weight, country, express):
    if weight <= 0:
        raise ValueError("weight must be positive")
    if country == "IN":
        if weight <= 1:
            cost = 50
        elif weight <= 5:
            cost = 100
        else:
            cost = 100 + (weight - 5) * 10
    else:
        if weight <= 1:
            cost = 200
        else:
            cost = 200 + (weight - 1) * 40
    if express:
        cost = cost * 2
    return cost
