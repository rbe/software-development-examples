function minutes(hours, rest) {
  return hours * 60 + rest;
}

const start = performance.now();
let sum = 0;
for (let i = 0; i < 100_000_000; i++) {
  sum += minutes(i % 24, i % 60);
}
console.log(sum, "in", Math.round(performance.now() - start), "ms");
