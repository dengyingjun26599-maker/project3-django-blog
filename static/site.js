// 各段只增强当前页面的控件。没有 JavaScript 时服务器仍能处理搜索和表单。
const root = document.documentElement;
const theme = document.querySelector(".theme");
const reduced = matchMedia("(prefers-reduced-motion: reduce)");

function themeLabel() {
  const name = root.dataset.theme === "dark" ? "切换浅色模式" : "切换深色模式";
  theme.title = name;
  theme.setAttribute("aria-label", name);
}
themeLabel();
theme.hidden = false;
theme.addEventListener("click", () => {
  root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
  try { localStorage.setItem("notes-theme", root.dataset.theme); } catch {}
  themeLabel();
});

const account = document.querySelector(".account");
if (account) {
  document.addEventListener("click", event => {
    if (!account.contains(event.target)) account.open = false;
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && account.open) {
      account.open = false;
      account.querySelector("summary").focus();
    }
  });
  account.addEventListener("focusout", event => {
    if (event.relatedTarget && !account.contains(event.relatedTarget)) account.open = false;
  });
}

const counter = document.querySelector("#counter");
if (counter) {
  const editor = document.querySelector("textarea[name=text]");
  const count = () => { counter.textContent = Array.from(editor.value.trim()).length + " 字"; };
  editor.addEventListener("input", count);
  count();
}

// 阅读进度不改变页面高度，短文章无滚动时隐藏。
const progress = document.querySelector(".progress");
if (progress) {
  const update = () => {
    const height = root.scrollHeight - root.clientHeight;
    const ratio = height > 2 ? Math.min(1, Math.max(0, scrollY / height)) : 0;
    progress.style.transform = "scaleX(" + ratio + ")";
  };
  addEventListener("scroll", update, {passive:true});
  addEventListener("resize", update);
  update();
}

// 首页线稿由同一个椭圆平移和旋转得到，指针离开后归位，静止时不再请求动画帧。
function drawOrbit(svg) {
  const rings = [];
  for (let i=0; i<49; i++) {
    const ring = document.createElementNS("http://www.w3.org/2000/svg", "ellipse");
    ring.setAttribute("rx", 66);
    ring.setAttribute("ry", 102);
    svg.append(ring);
    rings.push(ring);
  }
  let x=0, y=0, tx=0, ty=0, frame=0;
  function render() {
    x += (tx-x) * .12;
    y += (ty-y) * .12;
    rings.forEach((ring, i) => {
      const t = i/48 - .5;
      const angle = t * (189 + x*35) - 23 + y*16;
      ring.setAttribute("transform", "translate(" + t*200 + " " + t*(-56+x*14) + ") rotate(" + angle + ")");
    });
    frame = Math.abs(tx-x)+Math.abs(ty-y) > .003 ? requestAnimationFrame(render) : 0;
  }
  function move(a,b) {
    tx=a; ty=b;
    if (!frame) render();
  }
  svg.addEventListener("pointermove", e => {
    if (reduced.matches || e.pointerType !== "mouse") return;
    const box = svg.getBoundingClientRect();
    move((e.clientX-box.left)/box.width-.5, (e.clientY-box.top)/box.height-.5);
  });
  svg.addEventListener("pointerleave", () => move(0,0));
  reduced.addEventListener("change", () => { x=y=0; move(0,0); });
  render();
}

const orbit = document.querySelector(".orbit");
if (orbit) drawOrbit(orbit);

// 复用 Django 的搜索结果。中文输入过程中不查询，上一条迟到的响应不能替换新结果。
function liveSearch(form) {
  const input = form.querySelector("input");
  const clear = form.querySelector(".clear");
  const shortcut = form.querySelector("kbd");
  const entries = document.getElementById("entries");
  const title = document.querySelector("#index-title");
  const status = document.querySelector(".search-status");
  let pending, timer, composing = false;
  let shown = input.value.trim();

  function affordance() {
    clear.hidden = !input.value;
    shortcut.hidden = !!input.value;
  }
  function loading(busy) {
    form.classList.toggle("busy", busy);
    status.classList.toggle("wait", busy);
    if (busy) entries.setAttribute("aria-busy","true");
    else entries.removeAttribute("aria-busy");
  }
  function cancel() {
    clearTimeout(timer);
    pending?.abort();
    loading(false);
    status.replaceChildren();
  }
  async function search() {
    cancel();
    const query = input.value.trim();
    if (query === shown) return;
    const controller = pending = new AbortController();
    const target = new URL(form.action);
    if (query) target.searchParams.set("q",query);
    target.hash = "";
    loading(true);
    status.textContent = "正在搜索…";
    const timeout = setTimeout(() => controller.abort("timeout"),8000);
    try {
      const response = await fetch(target, {signal:controller.signal});
      if (!response.ok) throw Error();
      const html = await response.text();
      if (controller.signal.aborted) return;
      const doc = new DOMParser().parseFromString(html, "text/html");
      const list = doc.querySelector("#entries");
      const heading = doc.querySelector("#index-title");
      if (!list || !heading) throw Error();
      entries.replaceChildren(...list.childNodes);
      title.replaceChildren(...heading.childNodes);
      history.replaceState(null, "", target);
      shown = query;
      status.textContent = "";
      document.querySelector("#result-count").textContent = "共 " + listCount() + " 篇文章";
    } catch {
      if (controller.signal.aborted && controller.signal.reason !== "timeout") return;
      const retry = document.createElement("button");
      retry.className = "retry";
      retry.textContent = "重试";
      retry.addEventListener("click", () => { input.focus(); search(); });
      status.replaceChildren("搜索失败，仍显示上次的结果。", retry);
    } finally {
      clearTimeout(timeout);
      if (controller === pending) loading(false);
    }
  }
  function listCount() { return entries.querySelectorAll(".row").length; }
  function queue() {
    affordance();
    cancel();
    if (!composing) timer = setTimeout(search,230);
  }
  input.addEventListener("compositionstart", () => { composing=true; cancel(); });
  input.addEventListener("compositionend", () => { composing=false; queue(); });
  input.addEventListener("input", queue);
  form.addEventListener("submit", event => {
    event.preventDefault();
    if (!composing) search();
  });
  function reset() {
    input.value = "";
    input.focus({preventScroll:true});
    affordance();
    search();
  }
  clear.addEventListener("click", event => { event.preventDefault(); reset(); });
  document.addEventListener("keydown", event => {
    if (event.ctrlKey || event.metaKey || event.altKey || event.isComposing) return;
    if (event.key === "/" && !event.target.matches("input,textarea,[contenteditable]")) {
      event.preventDefault();
      input.focus();
      input.select();
    } else if (event.key === "Escape" && document.activeElement === input) {
      event.preventDefault();
      if (input.value) reset();
      else input.blur();
    }
  });
  affordance();
}
const searchForm = document.querySelector(".search");
if (searchForm && window.fetch && window.AbortController) liveSearch(searchForm);
