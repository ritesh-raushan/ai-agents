import os

START_SEQUENCE = "\033[90m"  # Gray color for debug messages
END_SEQUENCE = "\033[0m"  # Reset color

def log(text):
    if os.getenv("DEBUG") == "True":
        print(f"  {START_SEQUENCE}{text}{END_SEQUENCE}")