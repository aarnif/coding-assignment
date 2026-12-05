// Send an answer without reloading the page, then show it and the bot's reply as new messages.
const form = document.querySelector(".answer-form");
const textarea = form.querySelector("textarea");
const sendButton = form.querySelector("button");
const error = form.querySelector(".error");

// Copy an empty message from its <template>, fill in the text and add it to the thread.
function addMessage(templateId, text) {
  const message = document.getElementById(templateId).content.firstElementChild.cloneNode(true);
  message.querySelector(".bubble-text").textContent = text; // textContent, so the text is never read as HTML
  message.classList.add("message-new"); // pops it in
  document.querySelector(".messages").append(message);
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  sendButton.disabled = true; // no second send while this one is on its way
  try {
    const response = await fetch(form.action, { method: "POST", body: new FormData(form) });
    const data = await response.json();
    // On an error, the server says why, such as an empty answer.
    error.textContent = data.error ?? "";
    if (response.ok) {
      addMessage("student-message", data.answer);
      addMessage("bot-message", data.reply);
      document.querySelector(".thread").scrollTop = 0; // 0 is the bottom of the column-reverse thread
      form.reset();
      // After the last answer no question is waiting, so the answer box is disabled.
      form.querySelector("fieldset").disabled = !data.answering;
    }
  } catch {
    error.textContent = "Couldn't send your answer. Try again.";
  }
  sendButton.disabled = false;
  textarea.focus(); // ready for the next answer; does nothing once the answer box is disabled
});
