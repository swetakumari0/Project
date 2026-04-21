function generatePassword() {
    let length = document.getElementById("length").value;

    let chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@#$%^&*()";
    let password = "";

    for (let i = 0; i < length; i++) {
        password += chars.charAt(Math.floor(Math.random() * chars.length));
    }

    document.getElementById("password").value = password;
}

function checkStrength() {
    let password = document.getElementById("password").value;

    let result = "Weak";

    if (password.length >= 8) result = "Medium";
    if (password.length >= 12) result = "Strong";

    document.getElementById("result").innerText = result;
}