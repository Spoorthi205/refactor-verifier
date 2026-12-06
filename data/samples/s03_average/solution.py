def average(numbers):
    if len(numbers) == 0:
        return 0
    total = 0
    for n in numbers:
        total = total + n
    avg = total / len(numbers)
    if avg == int(avg):
        return int(avg)
    return avg
