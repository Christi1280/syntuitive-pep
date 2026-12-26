// Homepage motion. Every section reads and works without this file.
const still = window.matchMedia("(prefers-reduced-motion: reduce)");

// Hold back only what is still below the fold, then let each thing arrive once.
const arrivals = new IntersectionObserver((entries) => {
  for (const { isIntersecting, target, boundingClientRect } of entries) {
    if (!isIntersecting && boundingClientRect.top > 0) continue;
    target.classList.remove("waiting");
    arrivals.unobserve(target);
  }
}, { threshold: .3 });
if (!still.matches) {
  document.querySelectorAll("[data-reveal]").forEach((item) => {
    if (item.getBoundingClientRect().top < innerHeight) return;
    item.classList.add("waiting");
    arrivals.observe(item);
  });
}

// The example flashcard turns over.
const card = document.querySelector(".card-turn");
const faces = [...card.children];
function turn(over) {
  card.classList.toggle("turned", over);
  faces.forEach((face, index) => { face.inert = over !== Boolean(index); });
}
card.classList.add("turns");
card.querySelectorAll(".turn").forEach((button) => { button.hidden = false; });
card.addEventListener("click", () => {
  const over = !card.classList.contains("turned");
  turn(over);
  faces[Number(over)].querySelector(".turn").focus({ preventScroll: true });
});
turn(false);

// The hero follows the pointer a little and sinks as the reader leaves.
const hero = document.querySelector(".hero");
hero.addEventListener("pointermove", (event) => {
  if (still.matches || event.pointerType !== "mouse") return;
  hero.style.setProperty("--x", (event.clientX / innerWidth - .5).toFixed(3));
  hero.style.setProperty("--y", (event.clientY / innerHeight - .5).toFixed(3));
});

// A second plane carries the journey from one thing to the next. It passes behind each of them.
const journey = document.querySelector(".journey");
const wide = window.matchMedia("(min-width: 46.01rem)");
journey.insertAdjacentHTML("afterbegin", `<svg class="flight" aria-hidden="true"><path/></svg>
<svg class="flyer" viewBox="-38 -38 76 76" aria-hidden="true"><g stroke="#4722a5" stroke-width="2.6" stroke-linejoin="round"><path fill="#fff" d="m-34-4 70-4-54 38-1-22Z"/><path fill="#aa94f4" d="m-19 8 55-16L-9 17l-9 13Z"/></g></svg>`);
const [flight, flyer] = journey.children;
const path = flight.firstElementChild;
let samples = [], edges = [], place = 0, frame = 0, drawn = -1;

function plot() {
  flight.toggleAttribute("hidden", !wide.matches);
  flyer.toggleAttribute("hidden", !wide.matches);
  if (!wide.matches) return;
  const top = journey.getBoundingClientRect();
  const at = (selector, x, y) => {
    const box = document.querySelector(selector).getBoundingClientRect();
    return [box.left - top.left + box.width * x, box.top - top.top + box.height * y];
  };
  const bend = ([x1, y1], [x2, y2]) => `C${x1} ${y1 + (y2 - y1) * .75} ${x2} ${y2 - (y2 - y1) * .75} ${x2} ${y2}`;
  const sheet = at(".sample-report", .7, .8), card1 = at(".example-card", .3, .2), card2 = at(".example-card", .3, .8);
  const stage1 = at(".stage", .55, .15), stage2 = at(".stage", .2, .9), title = at("#closing-title", .5, 0);
  const end = [title[0], title[1] - 52];
  path.setAttribute("d", `M${sheet}${bend(sheet, card1)}L${card2}${bend(card2, stage1)}L${stage2}C${stage2[0]} ${end[1]} ${end[0] - 260} ${end[1] - 10} ${end}`);
  // The stack shows 16px of the cards underneath.
  edges = [at(".sample-report", 0, 1)[1], at(".example-card", 0, 0)[1], at(".example-card", 0, 1)[1] + 16, at(".stage", 0, 0)[1], at(".stage", 0, 1)[1]];
  const total = path.getTotalLength();
  samples = Array.from({ length: 241 }, (_, i) => path.getPointAtLength(total * i / 240));
  samples.total = total;
  drawn = -1;
  move();
}

function move() {
  frame = 0;
  if (!still.matches && scrollY < hero.offsetHeight) hero.style.setProperty("--down", (scrollY / hero.offsetHeight).toFixed(3));
  if (!wide.matches || !samples.length) return;
  let line = innerHeight * .6 - journey.getBoundingClientRect().top;
  // Rest in the open or out of sight, never half behind something.
  for (const edge of edges) if (Math.abs(line - edge) < 40) line = edge + (line < edge ? -40 : 40);
  const last = samples.length - 1;
  let target = samples.findIndex((point) => point.y > line);
  if (target < 0 || still.matches) target = last;
  place = still.matches ? last : place + (target - place) * .14;
  if (Math.abs(target - place) < .05) place = target;
  const index = Math.min(Math.floor(place), last - 1), part = place - index;
  const from = samples[index], to = samples[index + 1];
  const x = from.x + (to.x - from.x) * part, y = from.y + (to.y - from.y) * part;
  const back = to.x < from.x ? -1 : 1;
  const tilt = Math.atan2(to.y - from.y, Math.abs(to.x - from.x)) * 180 / Math.PI;
  flyer.style.transform = `translate(${x}px, ${y}px) scaleX(${back}) rotate(${tilt + 6}deg)`;
  const dashes = Math.max(0, Math.floor((samples.total * place / last - 34) / 14));
  if (dashes !== drawn) {
    path.setAttribute("stroke-dasharray", `${"5 9 ".repeat(dashes)}0 99999`);
    drawn = dashes;
  }
  if (place !== target) request();
}
function request() { frame ||= requestAnimationFrame(move); }

addEventListener("scroll", request, { passive: true });
still.addEventListener("change", plot);
new ResizeObserver(plot).observe(journey);
