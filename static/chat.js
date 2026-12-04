// Ask the server for the AI's first question, then show it in place of "Thinking…".
const thinking = document.getElementById("thinking");
const bubble = thinking.closest(".bubble");

try {
  const response = await fetch(thinking.dataset.url, { method: "POST" });
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`);
  }
  const { question } = await response.json();
  thinking.textContent = `1. ${question}`;
  document.querySelector("fieldset").disabled = false;
} catch {
  thinking.textContent = "Couldn't prepare the questions. Reload the page to try again.";
}

// Pop the whole bubble in again, this time without the delay it had when the page loaded.
// Reading offsetWidth applies the removal first, so adding the class back starts the animation over.
bubble.classList.remove("pop-in");
void bubble.offsetWidth;
bubble.style.animationDelay = "0s";
bubble.classList.add("pop-in");
