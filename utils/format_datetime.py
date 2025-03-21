from datetime import datetime

def current_date_time():
    date_time = datetime.now().strftime("%b %d, %Y, %I:%M %p")
    return date_time