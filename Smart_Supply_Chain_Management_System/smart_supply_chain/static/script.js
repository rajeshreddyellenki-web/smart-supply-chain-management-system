const $ = (selector) => document.querySelector(selector);
// escape user text before putting it into HTML
const esc = (v) => String(v).replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

async function send(url, data) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  const body = await res.json();
  $("#message").textContent = res.ok ? "" : body.error;
  if (res.ok) await load();
  return res.ok;
}

function fillSelect(select, items) {
  const old = select.value;
  select.innerHTML = items.map((i) => `<option value="${i.id}">${esc(i.name)}</option>`).join("");
  if (items.some((i) => String(i.id) === old)) select.value = old;
}

async function load() {
  const data = await (await fetch("/api/dashboard")).json();

  $("#summary").innerHTML = Object.entries(data.summary)
    .map(([k, v]) => `<div class="card">${k}<b>${v.toLocaleString("en-IN")}</b></div>`).join("");

  $("#products").innerHTML = data.products.map((p) => `
    <tr><td>${esc(p.name)}</td><td>${esc(p.supplier)}</td><td>${p.stock}</td>
    <td>${p.daily_demand}</td><td>${p.days_left ?? "-"}</td><td>${p.incoming}</td>
    <td>${p.reorder_point}</td><td class="${p.status}">${p.status}</td>
    <td>${p.suggested_order
      ? `<button data-order="${p.id}" data-qty="${p.suggested_order}">Order ${p.suggested_order}</button>`
      : "-"}</td></tr>`).join("");

  $("#orders").innerHTML = data.orders.map((o) => `
    <tr><td>${o.id}</td><td>${esc(o.product)}</td><td>${o.quantity}</td>
    <td>${o.order_date}</td><td>${o.expected_date}</td><td>${o.status}</td>
    <td>${o.status === "Delivered" ? "-"
      : `<button data-advance="${o.id}">Mark ${o.status === "Ordered" ? "Shipped" : "Delivered"}</button>`}</td></tr>`)
    .join("") || `<tr><td colspan="7">No orders yet</td></tr>`;

  document.querySelectorAll(".product-list").forEach((s) => fillSelect(s, data.products));
  fillSelect($("#supplier-list"), data.suppliers);
}

document.addEventListener("click", async (e) => {
  const { order, qty, advance } = e.target.dataset;
  if (!order && !advance) return;
  e.target.disabled = true; // avoid double clicks
  const ok = order
    ? await send("/api/orders", { product_id: order, quantity: qty })
    : await send("/api/orders/advance", { order_id: advance });
  if (!ok) e.target.disabled = false;
});

document.querySelectorAll("form").forEach((form) =>
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (await send(form.dataset.url, Object.fromEntries(new FormData(form)))) form.reset();
  }));

load();
