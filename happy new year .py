import tkinter as tk
from tkinter import messagebox

# ---------------- LOGIN FUNCTION ----------------
def login():
    username = entry_user.get()
    password = entry_pass.get()

    print(f"\n{'='*50}")
    print("Login Attempt:")
    print(f"Username: {username}")
    print(f"Password: {'*' * len(password)}")
    print(f"{'='*50}")

    # Simple hardcoded login
    if username == "newyear" and password == "2025":
        print("✓ Login Successful!")
        print("✓ Redirecting to New Year wishes...")
        login_frame.destroy()
        show_wish()
    else:
        print("✗ Login Failed: Invalid Username or Password")
        messagebox.showerror("Error", "Invalid Username or Password")

# ---------------- HAPPY NEW YEAR SCREEN ----------------
def show_wish():
    print("\n" + "="*50)
    print("🎉 HAPPY NEW YEAR 2025 🎉")
    print("="*50)
    print("""
🌸 Naya saal nayi umeedein laaye 🌸
Har din khushiyon se bhara ho 🌸
Jo chaha hai dil se aapne 🌸
Wo poora ho iss naye saal mein 🌸

✨ Happy New Year ✨
    """)
    print("="*50 + "\n")
    
    wish_frame = tk.Frame(root, bg="#fff5e6")
    wish_frame.pack(fill="both", expand=True)

    title = tk.Label(
        wish_frame,
        text="🎉 HAPPY NEW YEAR 2025 🎉",
        font=("Arial", 24, "bold"),
        fg="darkred",
        bg="#fff5e6"
    )
    title.pack(pady=20)

    shayari = """
🌸 Naya saal nayi umeedein laaye 🌸
Har din khushiyon se bhara ho 🌸
Jo chaha hai dil se aapne 🌸
Wo poora ho iss naye saal mein 🌸

✨ Happy New Year ✨
    """

    shayari_label = tk.Label(
        wish_frame,
        text=shayari,
        font=("Arial", 14),
        fg="black",
        bg="#fff5e6",
        justify="center"
    )
    shayari_label.pack(pady=30)

# ---------------- MAIN WINDOW ----------------
print("\n" + "="*50)
print("🎆 Happy New Year Login Application Started 🎆")
print("="*50)
print("Login Credentials:")
print("  Username: newyear")
print("  Password: 2025")
print("="*50 + "\n")

root = tk.Tk()
root.title("Happy New Year Login")
root.geometry("450x400")
root.resizable(False, False)

# ---------------- LOGIN FRAME ----------------
login_frame = tk.Frame(root, bg="#e6f2ff")
login_frame.pack(fill="both", expand=True)

heading = tk.Label(
    login_frame,
    text="🎆 New Year Login 🎆",
    font=("Arial", 22, "bold"),
    bg="#e6f2ff",
    fg="navy"
)
heading.pack(pady=30)

tk.Label(login_frame, text="Username", font=("Arial", 12), bg="#e6f2ff").pack()
entry_user = tk.Entry(login_frame, font=("Arial", 12), width=20)
entry_user.pack(pady=5)

tk.Label(login_frame, text="Password", font=("Arial", 12), bg="#e6f2ff").pack()
entry_pass = tk.Entry(login_frame, font=("Arial", 12), width=20, show="*")
entry_pass.pack(pady=5)

login_btn = tk.Button(
    login_frame,
    text="Login",
    font=("Arial", 12, "bold"),
    bg="navy",
    fg="white",
    command=login,
    width=15,
    pady=5
)
login_btn.pack(pady=20)

root.mainloop()