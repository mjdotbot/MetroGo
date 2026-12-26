// My card: get a card, see the balance, add money.
const amount = document.getElementById("amount");

function drawCard(card, name) {
  document.getElementById("no-card").hidden = Boolean(card);
  document.getElementById("has-card").hidden = !card;
  if (!card) return;
  document.getElementById("metro-card").replaceChildren(
    make("span", `${card.card_type} card, ${card.discount_percent}% off`),
    make("strong", rupees(card.balance)),
    make("span", name),
    make("span", card.number, "number"),
  );
}

ready.then(({ user, card }) => {
  if (!user) return location.replace("login.html");
  if (user.user_type === "Admin") return location.replace("admin.html");
  drawCard(card, user.name);

  document.getElementById("issue").onclick = (event) => run(event.target, async () => {
    drawCard(await api("/card", "POST"), user.name);
    showMessage("Your card is ready. Add some money to use it.", true);
  });

  document.getElementById("topup").onsubmit = (event) => {
    event.preventDefault();
    run(event.submitter, async () => {
      const rupeesAdded = Number(amount.value);
      drawCard(await api("/card/topup", "POST", { amount: rupeesAdded }), user.name);
      showMessage(`Added ₹${rupeesAdded}.`, true);
      amount.value = "";
    });
  };
});

document.querySelectorAll("[data-amount]").forEach((button) => {
  button.onclick = () => (amount.value = button.dataset.amount);
});
