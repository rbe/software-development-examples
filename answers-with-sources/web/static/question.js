// Shows what is going on while the model works. Without this file, the form works too.
const form = document.querySelector("#ask");
const message = document.querySelector("#message");
const reply = document.querySelector("#reply");
let waiting = false;

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (waiting) return; // a second click would ask, and pay, twice
  waiting = true;
  message.textContent = "Looking through your notes ...";
  reply.replaceChildren();
  const body = new URLSearchParams(new FormData(form));
  load("/question/found", body).then((found) => waiting && show(found), () => {});
  try {
    show(await load("/question", body));
  } catch {
    message.textContent = "Aimee does not answer.";
  }
  waiting = false;
});

// Fetches one of our own pages. The question travels in the body and never in an address.
async function load(address, body) {
  const answer = await fetch(address, { method: "POST", body });
  if (answer.redirected) location.href = "/login";
  return new DOMParser().parseFromString(await answer.text(), "text/html");
}

function show(page) {
  message.textContent = page.querySelector("#message").textContent;
  reply.replaceChildren(...page.querySelector("#reply").children);
}
