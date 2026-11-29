let currentMode = "bro";
let chats = JSON.parse(localStorage.getItem("synthlex_chats") || "[]");
let currentUser = JSON.parse(localStorage.getItem("synthlex_user") || "null");

const sidebar = document.getElementById("sidebar");
const historyList = document.getElementById("historyList");
const heroBlock = document.getElementById("heroBlock");
const chatView = document.getElementById("chatView");
const suggestionsBlock = document.getElementById("suggestionsBlock");
const activeQueryTitle = document.getElementById("activeQueryTitle");
const sourcesList = document.getElementById("sourcesList");
const answerBox = document.getElementById("answerBox");
const loader = document.getElementById("loader");
const queryInput = document.getElementById("queryInput");
const submitBtn = document.getElementById("submitBtn");

document.getElementById("openSidebarBtn").onclick = () => sidebar.classList.add("open");
document.getElementById("closeSidebarBtn").onclick = () => sidebar.classList.remove("open");

document.querySelectorAll(".pill").forEach(btn => {
  btn.onclick = () => {
    document.querySelectorAll(".pill").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    currentMode = btn.dataset.mode;
  };
});

document.querySelectorAll(".sug-card").forEach(card => {
  card.onclick = () => {
    queryInput.value = card.dataset.q;
    document.getElementById("searchForm").dispatchEvent(new Event("submit"));
  };
});

document.getElementById("newChatBtn").onclick = () => {
  heroBlock.classList.remove("hidden");
  suggestionsBlock.classList.remove("hidden");
  chatView.classList.add("hidden");
  queryInput.value = "";
  sidebar.classList.remove("open");
};

function renderHistory() {
  historyList.innerHTML = "";
  if (chats.length === 0) {
    historyList.innerHTML = `<div style="font-size:12px; color:#52525b; padding:8px;">Пока пусто — задай первый вопрос</div>`;
    return;
  }
  chats.forEach((chat, index) => {
    const div = document.createElement("div");
    div.className = "history-item";
    div.innerHTML = `<span class="history-title">${chat.query}</span><span class="del-chat">×</span>`;
    div.onclick = (e) => {
      if (e.target.classList.contains("del-chat")) {
        chats.splice(index, 1);
        localStorage.setItem("synthlex_chats", JSON.stringify(chats));
        renderHistory();
        return;
      }
      openSavedChat(chat);
      sidebar.classList.remove("open");
    };
    historyList.appendChild(div);
  });
}

function formatText(text) {
  return text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
}

function renderSources(sources) {
  sourcesList.innerHTML = "";
  (sources || []).forEach(src => {
    let domain = "";
    try { domain = new URL(src.url).hostname; } catch {}
    const a = document.createElement("a");
    a.href = src.url; a.target = "_blank"; a.rel = "noopener noreferrer"; a.className = "source-card";
    a.innerHTML = `<img src="https://google.com{domain}&sz=32" alt="" /><span class="source-text"><strong style="color:var(--accent)">[${src.id}]</strong> ${src.title}</span>`;
    sourcesList.appendChild(a);
  });
}

function openSavedChat(chat) {
  heroBlock.classList.add("hidden"); suggestionsBlock.classList.add("hidden");
  chatView.classList.remove("hidden"); loader.classList.add("hidden"); answerBox.classList.remove("hidden");
  activeQueryTitle.textContent = chat.query; renderSources(chat.sources); answerBox.innerHTML = formatText(chat.answer);
}

document.getElementById("searchForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const query = queryInput.value.trim();
  if (!query) return;
  heroBlock.classList.add("hidden"); suggestionsBlock.classList.add("hidden");
  chatView.classList.remove("hidden"); activeQueryTitle.textContent = query;
  sourcesList.innerHTML = ""; answerBox.classList.add("hidden"); loader.classList.remove("hidden"); submitBtn.disabled = true;

  try {
    const res = await fetch("/api/search", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query, mode: currentMode })
    });
    const data = await res.json();
    const answerText = data.answer || data.error || "Нет ответа";
    renderSources(data.sources);
    answerBox.innerHTML = formatText(answerText);
    answerBox.classList.remove("hidden");
    chats.unshift({ query, sources: data.sources || [], answer: answerText });
    if (chats.length > 25) chats.pop();
    localStorage.setItem("synthlex_chats", JSON.stringify(chats));
    renderHistory();
  } catch {
    answerBox.textContent = "Ошибка соединения с сервером — попробуй ещё раз.";
    answerBox.classList.remove("hidden");
  } finally {
    loader.classList.add("hidden"); submitBtn.disabled = false;
  }
});

const authModal = document.getElementById("authModal");
const openAuthBtn = document.getElementById("openAuthBtn");
const userCard = document.getElementById("userCard");

function updateAuthUI() {
  if (currentUser) {
    openAuthBtn.classList.add("hidden"); userCard.classList.remove("hidden");
    document.getElementById("userEmail").textContent = currentUser.email;
    document.getElementById("userAvatar").textContent = currentUser.email.toUpperCase();
  } else {
    openAuthBtn.classList.remove("hidden"); userCard.classList.add("hidden");
  }
}

openAuthBtn.onclick = () => authModal.classList.remove("hidden");
document.getElementById("closeAuthBtn").onclick = () => authModal.classList.add("hidden");
document.getElementById("googleLoginBtn").onclick = () => {
  const email = prompt("Введи свой Google Email для входа:", "user@gmail.com");
  if (email && email.includes("@")) {
    currentUser = { email: email.trim() }; localStorage.setItem("synthlex_user", JSON.stringify(currentUser));
    updateAuthUI(); authModal.classList.add("hidden");
  }
};
document.getElementById("emailAuthForm").onsubmit = (e) => {
  e.preventDefault();
  const email = document.getElementById("authEmailInput").value.trim();
  if (email) {
    currentUser = { email }; localStorage.setItem("synthlex_user", JSON.stringify(currentUser));
    updateAuthUI(); authModal.classList.add("hidden");
  }
};
document.getElementById("logoutBtn").onclick = () => { currentUser = null; localStorage.removeItem("synthlex_user"); updateAuthUI(); };

renderHistory(); updateAuthUI();
