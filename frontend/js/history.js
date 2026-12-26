// My rides: every past ride, drawn as a ticket.
ready.then(({ user }) => {
  if (!user) return location.replace("login.html");
  run(null, async () => {
    const rides = await api("/tickets");
    const box = document.getElementById("rides");
    if (!rides.length) {
      const link = make("a", "Book your first ride");
      link.href = "/";
      box.replaceChildren(make("p", "No rides yet."), link);
      return;
    }
    box.replaceChildren(...rides.map(makeTicket));
  });
});
