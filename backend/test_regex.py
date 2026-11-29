import re

def clean_text(text):
    # Allowed: letters, digits, whitespace, %, $, -, +, ., ,, ?, ', "
    # Specifically excluded: *, (, @, ), !
    cleaned = re.sub(r'[^a-zA-Z0-9\s\%\$\-\+\.\,\?\'\"]', ' ', text)
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned

test_str = "Hello world! This is 100% a test... (yes) @everyone. It costs $50 - a bargain + tax."
print("Original:", test_str)
print("Cleaned: ", clean_text(test_str))

test_str2 = "no ** ( @(*!) allowed"
print("Original:", test_str2)
print("Cleaned: ", clean_text(test_str2))
