// Measures how long you need to hit squares of different sizes, near and far.
const field = document.querySelector("#field");
const target = document.querySelector("#target");
const sizes = [16, 32, 64, 128];
const times = new Map(sizes.map((size) => [size, []]));
let clicks = 0;
let start = 0;

function place() {
  const size = sizes[clicks % sizes.length];
  const left = clicks % 2 === 0 ? 0 : 400;
  target.style.width = target.style.height = `${size}px`;
  target.style.left = `${left + (128 - size) / 2}px`;
  target.style.top = `${100 - size / 2}px`;
  start = performance.now();
}

target.addEventListener("click", () => {
  const size = sizes[clicks % sizes.length];
  if (clicks >= sizes.length) {
    times.get(size).push(performance.now() - start);
  }
  clicks += 1;
  if (clicks < 40 + sizes.length) {
    place();
  } else {
    target.remove();
    report();
  }
});

function report() {
  const lines = sizes.map((size) => {
    const sorted = times.get(size).sort((a, b) => a - b);
    const middle = sorted[Math.floor(sorted.length / 2)];
    const bits = Math.log2(400 / size + 1);
    return `${String(size).padStart(3)} pixels, ${bits.toFixed(1)} bits: ${middle.toFixed(0)} ms`;
  });
  document.querySelector("#result").textContent = lines.join("\n");
}

place();
