function shipping(total, express) {
  let cost = 5;
  if (total > 50) {
    cost = 0;
  }
  if (express) {
    cost = cost + 8;
  }
  return cost;
}

console.log(shipping(50, false));
