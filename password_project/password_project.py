import random
import string

def generate_password(length):
    if length < 4:
        return "Length should be at least 4"
    
    lower = string.ascii_lowercase
    upper = string.ascii_uppercase
    digits = string.digits
    symbols = string.punctuation

    all_chars = lower + upper + digits + symbols

    password = [
        random.choice(lower),
        random.choice(upper),
        random.choice(digits),
        random.choice(symbols)
    ]

    password += random.choices(all_chars, k=length - 4)
    random.shuffle(password)

    return ''.join(password)


def check_strength(password):
    length = len(password)

    has_lower = any(c.islower() for c in password)
    has_upper = any(c.isupper() for c in password)
    has_digit = any(c.isdigit() for c in password)
    has_symbol = any(c in string.punctuation for c in password)

    score = sum([has_lower, has_upper, has_digit, has_symbol])

    if length >= 12 and score == 4:
        return "Strong"
    elif length >= 8 and score >= 3:
        return "Medium"
    else:
        return "Weak"


def main():
    while True:
        print("\n1. Generate Password")
        print("2. Check Password Strength")
        print("3. Exit")

        choice = input("Enter choice: ")

        if choice == '1':
            length = int(input("Enter password length: "))
            password = generate_password(length)
            print("Generated Password:", password)

        elif choice == '2':
            password = input("Enter password to check: ")
            strength = check_strength(password)
            print("Password Strength:", strength)

        elif choice == '3':
            break

        else:
            print("Invalid choice")


if __name__ == "__main__":
    main()