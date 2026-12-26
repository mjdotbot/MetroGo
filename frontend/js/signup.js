document.getElementById("signup").onsubmit = (event) => {
  event.preventDefault();
  run(event.submitter, async () => {
    const form = {};
    for (const field of ["name", "email", "password", "user_type"]) {
      form[field] = document.getElementById(field).value;
    }
    await api("/signup", "POST", form);
    location.href = "card.html"; // next step: get a card
  });
};
