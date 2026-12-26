// Admin: totals, users and latest tickets.
async function load() {
  const data = await api("/admin/summary");
  document.getElementById("totals").textContent =
    `Users: ${data.users.length}. Tickets: ${data.ticket_count}. Fares: ${rupees(data.fares_total)}.`;

  const users = data.users.map((user) => [
    user.name, user.email, user.user_type,
    user.card ? rupees(user.card.balance) : "No card", deleteButton(user),
  ]);
  document.getElementById("users").replaceChildren(users.length
    ? makeTable(["Name", "Email", "Type", "Balance", "Action"], users)
    : make("p", "Nobody has signed up yet."));

  const tickets = data.recent_tickets.map((ticket) => [
    when(ticket.booked_at), ticket.from, ticket.to, rupees(ticket.fare), ticket.code,
  ]);
  document.getElementById("tickets").replaceChildren(tickets.length
    ? makeTable(["Date", "From", "To", "Fare", "Ticket code"], tickets)
    : make("p", "No tickets booked yet."));
}

// Needs two clicks: the first one asks, the second one deletes.
function deleteButton(user) {
  const button = make("button", "Delete", "quiet");
  button.setAttribute("aria-label", `Delete ${user.name}`);
  button.onclick = () => {
    if (!button.classList.contains("danger")) {
      button.classList.add("danger");
      button.textContent = "Delete for good?";
      button.setAttribute("aria-label", `Delete ${user.name} for good?`);
      return;
    }
    run(button, async () => {
      await api("/admin/users/" + user.id, "DELETE");
      await load();
      showMessage(`Deleted ${user.name}.`, true);
    });
  };
  return button;
}

ready.then(({ user }) => {
  if (!user || user.user_type !== "Admin") return location.replace("login.html");
  run(null, load);
});
