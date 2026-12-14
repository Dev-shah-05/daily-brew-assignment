const PRODUCT_FILES = {
  classic: "data/classic-cold-brew.json",
  hazelnut: "data/hazelnut-cold-brew.json",
};

const OFFER_CONFIG_PATH = "config/offer-config.json";

let currentQuantity = 1;
let currentProduct = null;

function getTodayIsoDate() {
  const params = new URLSearchParams(window.location.search);
  const overrideDate = params.get("offerDate");
  if (overrideDate && /^\d{4}-\d{2}-\d{2}$/.test(overrideDate)) {
    return overrideDate;
  }
  const now = new Date();
  const year = now.getFullYear();
  const month = String(now.getMonth() + 1).padStart(2, "0");
  const day = String(now.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

async function initOfferBanner() {
  const bannerEl = document.getElementById("offer-banner");
  const textEl = document.getElementById("offer-text");
  const codeEl = document.getElementById("offer-code");
  const copyBtn = document.getElementById("copy-code-btn");

  try {
    const res = await fetch(OFFER_CONFIG_PATH);
    if (!res.ok) return;
    const config = await res.json();

    const today = getTodayIsoDate();
    const isActive = today >= config.startDate && today <= config.endDate;
    if (!isActive) {
      bannerEl.hidden = true;
      return;
    }

    textEl.textContent = config.bannerText;
    codeEl.textContent = config.promoCode;
    bannerEl.hidden = false;

    copyBtn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(config.promoCode);
        codeEl.textContent = "Copied!";
        setTimeout(() => {
          codeEl.textContent = config.promoCode;
        }, 1500);
      } catch {
        codeEl.textContent = config.promoCode;
      }
    });
  } catch {
    bannerEl.hidden = true;
  }
}

function renderStars(rating) {
  const full = Math.round(rating);
  return "★".repeat(full) + "☆".repeat(Math.max(0, 5 - full));
}

function renderProduct(data) {
  currentProduct = data;
  currentQuantity = 1;

  document.documentElement.style.setProperty("--accent", data.themeAccent || "#6b3e26");
  document.title = `${data.title} — Daily Brew`;

  document.getElementById("bottle-label-variant").textContent = data.id;
  document.getElementById("product-badge").textContent = data.badge;
  document.getElementById("product-title").textContent = data.title;
  document.getElementById("product-subtitle").textContent = data.subtitle;

  document.getElementById("hero-stars").textContent = renderStars(data.reviews.averageRating);
  document.getElementById("hero-rating-text").textContent =
    `${data.reviews.averageRating} (${data.reviews.totalCount} reviews)`;

  document.getElementById("product-price").textContent = `${data.currency}${data.price}`;
  document.getElementById("product-mrp").textContent = `${data.currency}${data.mrp}`;
  const discountPct = Math.round(((data.mrp - data.price) / data.mrp) * 100);
  document.getElementById("product-discount").textContent = `${discountPct}% OFF`;
  document.getElementById("product-pack-info").textContent = data.packInfo;

  document.getElementById("qty-value").textContent = String(currentQuantity);
  document.getElementById("cart-feedback").textContent = "";

  // Benefits
  const benefitsList = document.getElementById("benefits-list");
  benefitsList.innerHTML = "";
  data.benefits.forEach((benefit) => {
    const card = document.createElement("article");
    card.className = "benefit-card";
    const h3 = document.createElement("h3");
    h3.textContent = benefit.title;
    const p = document.createElement("p");
    p.textContent = benefit.description;
    card.append(h3, p);
    benefitsList.appendChild(card);
  });

  // Ingredients & How to serve
  document.getElementById("ingredients-text").textContent = data.ingredients;
  const serveList = document.getElementById("serve-list");
  serveList.innerHTML = "";
  data.howToServe.forEach((step) => {
    const li = document.createElement("li");
    li.textContent = step;
    serveList.appendChild(li);
  });

  // FAQs (accordion)
  const faqList = document.getElementById("faq-list");
  faqList.innerHTML = "";
  data.faqs.forEach((faq, index) => {
    const item = document.createElement("div");
    item.className = "faq-item";

    const btn = document.createElement("button");
    btn.className = "faq-question";
    btn.type = "button";
    btn.setAttribute("aria-expanded", index === 0 ? "true" : "false");

    const qSpan = document.createElement("span");
    qSpan.textContent = faq.question;
    const iconSpan = document.createElement("span");
    iconSpan.textContent = index === 0 ? "−" : "+";
    btn.append(qSpan, iconSpan);

    const ans = document.createElement("p");
    ans.className = "faq-answer";
    ans.textContent = faq.answer;
    ans.hidden = index !== 0;

    btn.addEventListener("click", () => {
      const expanded = btn.getAttribute("aria-expanded") === "true";
      btn.setAttribute("aria-expanded", String(!expanded));
      iconSpan.textContent = expanded ? "+" : "−";
      ans.hidden = expanded;
    });

    item.append(btn, ans);
    faqList.appendChild(item);
  });

  // Reviews
  document.getElementById("reviews-summary").textContent =
    `${data.reviews.averageRating} / 5 • ${data.reviews.totalCount} verified ratings`;
  const reviewsList = document.getElementById("reviews-list");
  reviewsList.innerHTML = "";
  data.reviews.items.forEach((review) => {
    const card = document.createElement("article");
    card.className = "review-card";

    const meta = document.createElement("div");
    meta.className = "review-meta";
    const author = document.createElement("span");
    author.className = "review-author";
    author.textContent = `${review.author} • ${review.city}`;
    const stars = document.createElement("span");
    stars.className = "stars";
    stars.textContent = renderStars(review.rating);
    meta.append(author, stars);

    const comment = document.createElement("p");
    comment.className = "review-comment";
    comment.textContent = review.comment;

    card.append(meta, comment);
    reviewsList.appendChild(card);
  });

  document.getElementById("product-content").hidden = false;
}

async function loadProduct(productKey) {
  const key = PRODUCT_FILES[productKey] ? productKey : "classic";
  const statusEl = document.getElementById("status-message");

  document.querySelectorAll(".switch-btn").forEach((btn) => {
    btn.classList.toggle("is-active", btn.dataset.product === key);
  });

  try {
    statusEl.hidden = true;
    const res = await fetch(PRODUCT_FILES[key]);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    renderProduct(data);

    const url = new URL(window.location.href);
    url.searchParams.set("product", key);
    window.history.replaceState({}, "", url);
  } catch (err) {
    document.getElementById("product-content").hidden = true;
    statusEl.textContent = `Could not load product data (${err.message}). Make sure you are serving part-a/ over HTTP.`;
    statusEl.hidden = false;
  }
}

function initControls() {
  document.querySelectorAll(".switch-btn").forEach((btn) => {
    btn.addEventListener("click", () => loadProduct(btn.dataset.product));
  });

  document.getElementById("qty-minus").addEventListener("click", () => {
    if (currentQuantity > 1) {
      currentQuantity -= 1;
      document.getElementById("qty-value").textContent = String(currentQuantity);
    }
  });

  document.getElementById("qty-plus").addEventListener("click", () => {
    currentQuantity += 1;
    document.getElementById("qty-value").textContent = String(currentQuantity);
  });

  document.getElementById("add-to-cart-btn").addEventListener("click", () => {
    if (!currentProduct) return;
    const total = currentProduct.price * currentQuantity;
    document.getElementById("cart-feedback").textContent =
      `Added ${currentQuantity} × ${currentProduct.title} (${currentProduct.currency}${total}) to cart.`;
  });
}

document.addEventListener("DOMContentLoaded", () => {
  initOfferBanner();
  initControls();
  const params = new URLSearchParams(window.location.search);
  const initialProduct = params.get("product") || "classic";
  loadProduct(initialProduct);
});
