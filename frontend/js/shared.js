// Helpers used by every page. Loaded before the page's own script.

// Calls the backend. Returns the JSON, or throws an Error with a readable message.
async function api(path, method = "GET", body) {
  const options = { method };
  if (body) {
    options.headers = { "Content-Type": "application/json" };
    options.body = JSON.stringify(body);
  }
  let response;
  try {
    response = await fetch("/api" + path, options);
  } catch {
    throw new Error("Can't reach the server. Check that the app is running.");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || "Something went wrong. Please try again.");
  return data;
}

// Makes an element. Text goes in as text, never as HTML, so names can't inject code.
function make(tag, text = "", className = "") {
  const element = document.createElement(tag);
  element.textContent = text;
  if (className) element.className = className;
  return element;
}

// Money arrives in paise: 2250 becomes ₹22.50
function rupees(paise) {
  return "₹" + (paise / 100).toLocaleString("en-IN", {
    minimumFractionDigits: paise % 100 ? 2 : 0,
    maximumFractionDigits: 2,
  });
}

function when(iso) {
  return new Date(iso).toLocaleString("en-IN", {
    dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Kolkata",
  });
}

function showMessage(text, good = false) {
  const box = document.getElementById("message");
  box.textContent = text;
  box.classList.toggle("good", good);
}

// Runs an action with its button switched off, and shows any error on the page.
async function run(button, action) {
  showMessage("");
  if (button) button.disabled = true;
  try {
    await action();
  } catch (error) {
    showMessage(error.message);
  } finally {
    if (button) button.disabled = false;
  }
}

// Builds a table. Each cell is text or an element.
function makeTable(headings, rows) {
  const table = make("table");
  const head = table.createTHead().insertRow();
  for (const heading of headings) {
    const cell = make("th", heading);
    cell.scope = "col";
    head.append(cell);
  }
  const body = table.createTBody();
  for (const row of rows) {
    const line = body.insertRow();
    row.forEach((value, i) => {
      const cell = line.insertCell();
      cell.dataset.label = headings[i]; // shown beside the value on phones
      cell.append(value);
    });
  }
  return table;
}

// A ticket: the stations on top, then a tear line, then the code, fare and time.
function makeTicket(ticket) {
  const box = make("article", "", "ticket");
  const trip = make("div", "", "ticket-trip");
  trip.append(make("small", "From"), make("strong", ticket.from), make("small", "To"), make("strong", ticket.to));
  const stub = make("div", "", "ticket-stub");
  const code = make("div");
  code.append(make("small", "Ticket code"), make("strong", ticket.code, "code"));
  const fare = make("div");
  fare.append(make("small", `Paid by ${ticket.paid_with}`), make("strong", rupees(ticket.fare)));
  stub.append(code, fare, make("p", when(ticket.booked_at)));
  box.append(trip, stub);
  return box;
}

// Draws the top menu for whoever is logged in.
function drawHeader(user) {
  const links = !user
    ? [["/", "Book"], ["login.html", "Log in"], ["signup.html", "Sign up"]]
    : user.user_type === "Admin"
      ? [["/", "Book"], ["admin.html", "Admin"]]
      : [["/", "Book"], ["card.html", "My card"], ["history.html", "My rides"]];

  const logo = make("a", "", "logo");
  logo.href = "/";
  const mark = make("img");
  mark.src = "icon.svg";
  mark.alt = "";
  logo.append(mark, "MetroGo");
  const nav = make("nav");
  nav.setAttribute("aria-label", "Main");
  for (const [href, text] of links) {
    const link = make("a", text);
    link.href = href;
    if (link.pathname === location.pathname) link.setAttribute("aria-current", "page");
    nav.append(link);
  }
  if (user) {
    const button = make("button", "Log out");
    button.onclick = () => run(button, async () => {
      await api("/logout", "POST");
      location.href = "/";
    });
    nav.append(button);
  }
  document.getElementById("site-header").replaceChildren(logo, nav);
}

// Every page waits for this: { user, card }, both null for a guest.
const ready = api("/me").then((me) => {
  drawHeader(me.user);
  return me;
}, (error) => {
  drawHeader(null);
  showMessage(error.message);
  return { user: null, card: null };
});
