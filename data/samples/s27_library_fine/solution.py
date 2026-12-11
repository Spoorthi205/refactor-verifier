def library_fine(days_late, book_type):
    if days_late < 0:
        raise ValueError("days_late cannot be negative")
    if days_late == 0:
        return 0
    if book_type == "reference":
        fine = days_late * 20
        if fine > 500:
            fine = 500
    elif book_type == "child":
        fine = days_late * 2
        if fine > 50:
            fine = 50
    else:
        fine = days_late * 5
        if fine > 200:
            fine = 200
    return fine
