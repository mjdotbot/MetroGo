document.getElementById("login").onsubmit = (event) => {
  event.preventDefault();
  run(event.submitter, async () => {
    const user = await api("/login", "POST", {
      email: document.getElementById("email").value,
      password: document.getElementById("password").value,
    });
    location.href = user.user_type === "Admin" ? "admin.html" : "/";
  });
};
