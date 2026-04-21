from flask import Flask, render_template, request, redirect

app = Flask(__name__)

username = "admin"
password = "1234"

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = request.form["username"]
        pwd = request.form["password"]

        if user == username and pwd == password:
            return redirect("/home")
        else:
            return "Invalid Login"

    return render_template("login.html")


@app.route("/home")
def home():
    return render_template("home.html")


if __name__ == "__main__":
    app.run(debug=True)