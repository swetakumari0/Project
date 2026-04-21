import random
import string
import tkinter as tk
from tkinter import messagebox

def generate_password():
    try:
        length = int(entry_length.get())
        if length < 4:
            messagebox.showerror("Error", "Length must be at least 4")
            return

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

        result = ''.join(password)
        entry_password.delete(0, tk.END)
        entry_password.insert(0, result)

    except:
        messagebox.showerror("Error", "Enter valid number")


def check_strength():
    password = entry_password.get()

    length = len(password)
    has_lower = any(c.islower() for c in password)
    has_upper = any(c.isupper() for c in password)
    has_digit = any(c.isdigit() for c in password)
    has_symbol = any(c in string.punctuation for c in password)

    score = sum([has_lower, has_upper, has_digit, has_symbol])

    if length >= 12 and score == 4:
        result = "Strong"
    elif length >= 8 and score >= 3:
        result = "Medium"
    else:
        result = "Weak"

    label_result.config(text="Strength: " + result)


root = tk.Tk()
root.title("Password Generator")
root.geometry("400x300")

tk.Label(root, text="Enter Length").pack()
entry_length = tk.Entry(root)
entry_length.pack()

tk.Button(root, text="Generate Password", command=generate_password).pack(pady=10)

tk.Label(root, text="Password").pack()
entry_password = tk.Entry(root, width=30)
entry_password.pack()

tk.Button(root, text="Check Strength", command=check_strength).pack(pady=10)

label_result = tk.Label(root, text="Strength: ")
label_result.pack()

root.mainloop()