// Draws the metro network as a map. Tapping a station calls onPick(name).
const SVG = "http://www.w3.org/2000/svg";
const STEP = 34; // distance between two stations on the map

function svg(tag, attributes = {}, text = "") {
  const element = document.createElementNS(SVG, tag);
  for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
  element.textContent = text;
  return element;
}

// Where a station goes, counted in stops from the interchange, which is at 0,0.
function spot(lineId, stops) {
  if (lineId === "aqua") return { x: stops * STEP, y: -stops * STEP };
  const bend = Math.min(0, stops + 5); // the Purple Line turns west after 5 stops
  return { x: bend * STEP, y: stops * STEP };
}

const pathThrough = (points) => "M" + points.map((p) => `${p.x} ${p.y}`).join("L");

function createMap(box, network, onPick) {
  const places = new Map(); // station name -> its position, dot and label
  const map = svg("svg", { viewBox: "-370 -335 740 640", role: "img",
    "aria-label": "Map of the Purple and Aqua lines, which cross at " + network.interchange });
  const tracks = svg("g", { class: "tracks" });
  const active = svg("g"); // the chosen route is drawn in here
  const stations = svg("g");
  map.append(tracks, active, stations);

  for (const line of network.lines) {
    const middle = line.stations.indexOf(network.interchange);
    const points = line.stations.map((_, i) => spot(line.id, i - middle));
    tracks.append(svg("path", { d: pathThrough(points), class: line.id }));

    line.stations.forEach((name, i) => {
      if (places.has(name)) return; // the interchange is drawn once
      const { x, y } = points[i];
      const isEnd = i === 0 || i === line.stations.length - 1;
      const isChange = name === network.interchange;
      const onLeft = i < middle;
      const group = svg("g", { class: `station ${line.id}${isEnd || isChange ? " main" : ""}` });
      group.append(
        svg("circle", { cx: x, cy: y, r: isChange ? 10 : 6 }),
        svg("text", { x: x + (onLeft ? -16 : 16), y: y + 5, "text-anchor": onLeft ? "end" : "start" }, name),
      );
      stations.append(group);
      places.set(name, { x, y, group });
    });
  }

  // Picks the station nearest to the tap, so small dots are still easy to hit.
  map.addEventListener("click", (event) => {
    const point = new DOMPoint(event.clientX, event.clientY).matrixTransform(map.getScreenCTM().inverse());
    const distance = (place) => Math.hypot(place.x - point.x, place.y - point.y);
    const [name, place] = [...places].sort((a, b) => distance(a[1]) - distance(b[1]))[0];
    if (distance(place) < 60 || event.target.closest(".station")) {
      const tapped = event.target.closest(".station");
      onPick(tapped ? tapped.querySelector("text").textContent : name);
    }
  });

  // Lights up the chosen stations, and the route once there is one.
  function show(from, to, route = []) {
    const onRoute = new Set(route.map((stop) => stop.name));
    for (const [name, { group }] of places) {
      group.classList.toggle("chosen", name === from || name === to);
      group.classList.toggle("on-route", onRoute.has(name));
    }
    map.classList.toggle("has-route", route.length > 0);
    active.replaceChildren();
    if (route.length) drawActive(route);
  }

  function drawActive(route) {
    const stops = route.length - 1;
    const seconds = Math.max(0.6, stops * 0.12);
    // One path for each line used, drawn one after the other.
    let start = 0;
    for (let i = 1; i <= stops; i++) {
      if (i < stops && route[i + 1].line === route[i].line) continue;
      const points = route.slice(start, i + 1).map((stop) => places.get(stop.name));
      const path = svg("path", { d: pathThrough(points), class: `active ${route[i].line}`, pathLength: 1 });
      path.style.animationDuration = `${(seconds * (i - start)) / stops}s`;
      path.style.animationDelay = `${(seconds * start) / stops}s`;
      active.append(path);
      start = i;
    }
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    // A little train runs along the route once.
    const train = svg("rect", { x: -13, y: -6, width: 26, height: 12, rx: 5, class: "train" });
    const motion = svg("animateMotion", { path: pathThrough(route.map((stop) => places.get(stop.name))),
      dur: `${seconds}s`, rotate: "auto", begin: "indefinite" });
    motion.addEventListener("endEvent", () => train.remove());
    train.append(motion);
    active.append(train);
    motion.beginElement();
  }

  box.replaceChildren(map);
  return { show };
}
