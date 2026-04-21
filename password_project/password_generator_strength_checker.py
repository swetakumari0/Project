import tkinter as tk
from tkinter import messagebox

# Password strength function
def check_strength(password):
    strength = " your password is Weak "
    color = "red"

    if len(password) >= 8:
        if (any(c.islower() for c in password) and
            any(c.isupper() for c in password) and
            any(c.isdigit() for c in password) and
            any(c in "!@#$%^&*" for c in password)):
            strength = "your password is Strong "
            color = "green"
        else:
            strength = "your password is Medium "
            color = "orange"

    strength_label.config(text=f"Strength: {strength}", fg=color)

def on_key_release(event):
    check_strength(password_entry.get())

def suggest_password():
    tips = (
        "✔ Use at least 8 characters\n"
        "✔ Include uppercase & lowercase\n"
        "✔ Add numbers (0-9)\n"
        "✔ Use symbols (!@#$%^&*)"
    )
    messagebox.showinfo("Strong Password Tips", tips)

def submit_data():
    username = username_entry.get()
    password = password_entry.get()

    if username == "" or password == "":
        messagebox.showwarning("Warning", "Please fill all fields")
    else:
        messagebox.showinfo("Success", f"Welcome {username}!")

def toggle_password():
    if password_entry.cget('show') == '*':
        password_entry.config(show='')
        show_btn.config(text="Hide")
    else:
        password_entry.config(show='*')
        show_btn.config(text="Show")

# Window
root = tk.Tk()
root.title("Secure Login")
root.geometry("500x450")
root.configure(bg="#dbeafe")

# Title
tk.Label(root, text="🔐 Secure Login System",
         font=("Helvetica", 18, "bold"),
         bg="#dbeafe", fg="#1e3a8a").pack(pady=20)

# Card Frame (Centered Box)
card = tk.Frame(root, bg="white", bd=0, highlightthickness=1, highlightbackground="#ccc")
card.place(relx=0.5, rely=0.5, anchor="center", width=350, height=300)

# Inner Padding Frame
inner = tk.Frame(card, bg="white")
inner.pack(padx=20, pady=20, fill="both", expand=True)

# Username
tk.Label(inner, text="Username", font=("Arial", 11), bg="white", anchor="w").pack(fill="x")
username_entry = tk.Entry(inner, font=("Arial", 12), bd=1, relief="solid")
username_entry.pack(fill="x", pady=8, ipady=6)

# Password
tk.Label(inner, text="Password", font=("Arial", 11), bg="white", anchor="w").pack(fill="x")
password_entry = tk.Entry(inner, font=("Arial", 12), bd=1, relief="solid", show="*")
password_entry.pack(fill="x", pady=8, ipady=6)

password_entry.bind("<KeyRelease>", on_key_release)

# Show Button
show_btn = tk.Button(inner, text="Show", command=toggle_password, font=("Arial", 9))
show_btn.pack(anchor="e", pady=2)

# Strength Label
strength_label = tk.Label(inner, text="Strength: ", font=("Arial", 10), bg="white")
strength_label.pack(anchor="w", pady=5)

# Suggest Button
tk.Button(inner, text="💡 Suggest Password",
          command=suggest_password,
          bg="#2563eb", fg="white",
          font=("Arial", 10)).pack(fill="x", pady=8, ipady=5)

# Submit Button
tk.Button(inner, text="Login",
          command=submit_data,
          bg="#16a34a", fg="white",
          font=("Arial", 11, "bold")).pack(fill="x", pady=10, ipady=6)

root.mainloop()