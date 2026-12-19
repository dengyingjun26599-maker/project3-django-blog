// 字数提示只是输入辅助。发文和编辑在禁用 JavaScript 时也可使用。
const editor = document.querySelector('textarea[name="text"]');
const counter = document.getElementById("counter");
if (editor && counter) {
  const update = () => {
    counter.textContent = Array.from(editor.value.trim()).length + " 字";
  };
  editor.addEventListener("input", update);
  update();
}

const account = document.querySelector(".account");
if (account) {
  document.addEventListener("click", (event) => {
    if (!account.contains(event.target)) account.open = false;
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") account.open = false;
  });
}
