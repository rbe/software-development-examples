// Shows the hits without loading the page again. Without this file, the form works too.
const form = document.querySelector("#search");
const message = document.querySelector("#message");
const hits = document.querySelector("#hits");

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const address = "?" + new URLSearchParams({ q: form.q.value, by: form.by.value });
  try {
    const answer = await fetch("/search" + address);
    if (answer.status === 401) {
      location.href = "/login";
      return;
    }
    show(await answer.json());
    history.replaceState(null, "", "/" + address);
  } catch {
    message.textContent = "Aimee does not answer.";
  }
});

function show(answer) {
  document.querySelector("#latest")?.remove();
  hits.replaceChildren(...(answer.hits ?? []).map(entry));
  if (answer.error) {
    message.textContent = answer.error;
    mark(answer.position);
  } else {
    message.textContent = `Notes found: ${answer.hits.length}`;
  }
}

function entry(hit) {
  const link = document.createElement("a");
  link.href = "/note/" + encodeURIComponent(hit.source);
  link.textContent = hit.title;
  const excerpt = document.createElement("p");
  excerpt.textContent = hit.excerpt;
  const item = document.createElement("li");
  item.append(link, excerpt);
  return item;
}

// Puts the cursor where the mistake is. Aimee counts characters, JavaScript counts UTF-16 units.
function mark(position) {
  const start = [...form.q.value].slice(0, position - 1).join("").length;
  form.q.focus();
  form.q.setSelectionRange(start, form.q.value.length);
}
