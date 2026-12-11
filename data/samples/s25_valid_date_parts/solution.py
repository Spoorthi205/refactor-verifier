def is_valid_date(year, month, day):
    if year < 1 or month < 1 or month > 12 or day < 1:
        return False
    if month in (1, 3, 5, 7, 8, 10, 12):
        max_day = 31
    elif month in (4, 6, 9, 11):
        max_day = 30
    else:
        if year % 400 == 0:
            max_day = 29
        elif year % 100 == 0:
            max_day = 28
        elif year % 4 == 0:
            max_day = 29
        else:
            max_day = 28
    if day > max_day:
        return False
    return True
