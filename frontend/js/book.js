// Home page: choose stations, see the route and fare, book.
const from = document.getElementById("from");
const to = document.getElementById("to");
const form = document.getElementById("booking");
const bookButton = document.getElementById("book");
const routeList = document.getElementById("route");
const tripNote = document.getElementById("trip");
const ticketBox = document.getElementById("ticket");
const payWith = () => document.querySelector("input[name=pay]:checked").value;

let latest = 0; // so a slow, older answer never replaces a newer one
let trips = {}; // the fares for this trip: { cash, card }
let hasCard = false;
let map;

const lineName = (id) => (id === "aqua" ? "Aqua Line" : "Purple Line");

function fillStations(select, lines) {
  select.replaceChildren(new Option("Choose a station", ""));
  const added = new Set(); // the interchange is on both lines but is listed once
  for (const line of lines) {
    const group = document.createElement("optgroup");
    group.label = line.name;
    for (const name of line.stations) {
      if (!added.has(name)) group.append(new Option(name, name));
      added.add(name);
    }
    select.append(group);
  }
}

// The strip map below: one dot per station, with the place to change marked.
function drawRoute(route) {
  const items = route.map((stop, i) => {
    const item = make("li", "", stop.line);
    item.append(make("span", stop.name));
    const next = route[i + 1];
    if (next && next.line !== stop.line) {
      item.classList.add("change", "to-" + next.line);
      item.append(make("small", `Change to the ${lineName(next.line)}`));
    }
    return item;
  });
  routeList.replaceChildren(...items);
  document.getElementById("route-section").hidden = !route.length;
}

// Prices on the two payment choices, the trip note and the button.
function drawPrices() {
  for (const way of ["cash", "card"]) {
    const box = document.getElementById(way + "-price");
    const trip = trips[way];
    box.replaceChildren();
    if (!trip) continue;
    if (trip.discount) {
      const full = make("s", rupees(trip.full_fare));
      full.setAttribute("aria-label", `Full fare ${rupees(trip.full_fare)}`);
      box.append(full);
    }
    box.append(make("strong", rupees(trip.fare)));
  }
  const trip = trips[payWith()];
  bookButton.disabled = !trip;
  bookButton.textContent = trip ? `Book for ${rupees(trip.fare)}` : "Book ticket";
  tripNote.textContent = "";
  if (!trip) return;
  const change = trip.route.find((stop, i) => trip.route[i + 1] && trip.route[i + 1].line !== stop.line);
  tripNote.textContent = `${trip.stops} ${trip.stops === 1 ? "stop" : "stops"}`
    + (change ? `, change at ${change.name}` : `, direct on the ${lineName(trip.route[0].line)}`)
    + (trip.discount ? `. You save ${rupees(trip.discount)}.` : ".");
}

async function updateFare() {
  const request = ++latest;
  showMessage("");
  trips = {};
  drawPrices();
  drawRoute([]);
  map.show(from.value, to.value);
  if (!from.value || !to.value) return;
  const fare = (way) => api("/fare?" + new URLSearchParams({ from: from.value, to: to.value, pay_with: way }));
  try {
    const [cash, card] = await Promise.all([fare("cash"), hasCard ? fare("card") : null]);
    if (request !== latest) return;
    trips = { cash, card };
    drawPrices();
    drawRoute(cash.route);
    map.show(from.value, to.value, cash.route);
  } catch (error) {
    if (request === latest) showMessage(error.message);
  }
}

// Tapping the map sets From, then To, then starts again.
function pickStation(name) {
  if (form.hidden) newBooking();
  if (!from.value || to.value) {
    from.value = name;
    to.value = "";
  } else {
    to.value = name;
  }
  updateFare();
}

function setCard({ user, card }) {
  hasCard = Boolean(card);
  document.querySelector("input[value=card]").disabled = !card;
  document.getElementById("card-note").textContent = card
    ? `${rupees(card.balance)} left, ${card.discount_percent}% off`
    : "10% off, or 25% for students";
  const offer = document.getElementById("card-offer");
  offer.replaceChildren();
  if (card || (user && user.user_type === "Admin")) return;
  const link = make("a", user ? "Get your free metro card" : "Sign up for a free metro card");
  link.href = user ? "card.html" : "signup.html";
  offer.append(link, " to pay less on every ride.");
}

function showTicket(ticket) {
  document.getElementById("ticket-paper").replaceChildren(makeTicket(ticket));
  form.hidden = true;
  ticketBox.hidden = false;
  ticketBox.focus({ preventScroll: true });
  ticketBox.scrollIntoView({ block: "nearest" });
}

function newBooking() {
  ticketBox.hidden = true;
  form.hidden = false;
}

from.onchange = to.onchange = updateFare;
document.querySelectorAll("input[name=pay]").forEach((radio) => (radio.onchange = drawPrices));
document.getElementById("swap").onclick = () => {
  [from.value, to.value] = [to.value, from.value];
  updateFare();
};
document.getElementById("again").onclick = () => {
  newBooking();
  from.value = to.value = "";
  updateFare();
  from.focus();
};

form.onsubmit = async (event) => {
  event.preventDefault();
  await run(bookButton, async () => {
    const trip = { from: from.value, to: to.value, pay_with: payWith() };
    showTicket(await api("/tickets", "POST", trip));
    setCard(await api("/me"));
  });
};

run(null, async () => {
  const [network, me] = await Promise.all([api("/stations"), ready]);
  fillStations(from, network.lines);
  fillStations(to, network.lines);
  map = createMap(document.getElementById("map"), network, pickStation);
  setCard(me);
  if (me.card) document.querySelector("input[value=card]").checked = true;
});
