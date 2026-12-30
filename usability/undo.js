// Deletes at once, says what happened, and offers the way back.
let entries = ["Mila: nuts", "Jonte: milk", "Aylin: sesame"];

function remove(index) {
  const before = entries;
  const removed = entries[index];
  entries = entries.filter((_, place) => place !== index);
  show(`"${removed}" is deleted. `, () => {
    entries = before;
    show(`"${removed}" is back.`);
  });
}

function button(text, action) {
  const element = document.createElement("button");
  element.textContent = text;
  element.addEventListener("click", action);
  return element;
}

function show(text = "", undo) {
  document.querySelector("#list").replaceChildren(...entries.map((entry, index) => {
    const item = document.createElement("li");
    item.append(entry + " ", button(`Delete ${entry}`, () => remove(index)));
    return item;
  }));
  document.querySelector("#message").replaceChildren(text, ...(undo ? [button("Undo", undo)] : []));
}

show();
