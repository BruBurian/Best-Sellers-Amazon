const money = new Intl.NumberFormat("pt-BR", {
  style: "currency",
  currency: "USD",
  maximumFractionDigits: 2,
});

const number = new Intl.NumberFormat("pt-BR");

// Estado global
const state = {
  filters: { year: "", genre: "", author: "", search: "" },
  sort: "name",
  page: 1,
  pageSize: 10,
  totalPages: 1,
};

// ===== API =====
async function getJSON(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`Falha ao buscar ${path}`);
  return response.json();
}

function buildQueryString(params) {
  return Object.entries(params)
    .filter(([, v]) => v)
    .map(([k, v]) => `${k}=${encodeURIComponent(v)}`)
    .join("&");
}

// ===== Filtros =====
async function loadFilters() {
  const data = await getJSON("/api/filters");
  const yearSelect = document.getElementById("filterYear");
  const genreSelect = document.getElementById("filterGenre");
  const authorSelect = document.getElementById("filterAuthor");

  data.years.forEach((year) => {
    const opt = document.createElement("option");
    opt.value = year;
    opt.textContent = year;
    yearSelect.appendChild(opt);
  });

  data.genres.forEach((genre) => {
    const opt = document.createElement("option");
    opt.value = genre;
    opt.textContent = genre;
    genreSelect.appendChild(opt);
  });

  data.authors.forEach((author) => {
    const opt = document.createElement("option");
    opt.value = author;
    opt.textContent = author;
    authorSelect.appendChild(opt);
  });
}

function getFilters() {
  return {
    year: document.getElementById("filterYear").value || undefined,
    genre: document.getElementById("filterGenre").value || undefined,
    author: document.getElementById("filterAuthor").value || undefined,
    search: document.getElementById("searchBook").value || undefined,
  };
}

function applyFilters() {
  state.filters = getFilters();
  state.page = 1;
  loadBooks();
  loadKpisSmart();
}

function resetFilters() {
  document.getElementById("filterYear").value = "";
  document.getElementById("filterGenre").value = "";
  document.getElementById("filterAuthor").value = "";
  document.getElementById("searchBook").value = "";
  applyFilters();
}

// ===== KPIs Inteligentes =====
async function loadKpisSmart() {
  const qs = buildQueryString(state.filters);
  const url = `/api/kpis-smart?${qs}`;
  const data = await getJSON(url);

  document.getElementById("kpi-smart-rating").textContent = data.avg_rating.toFixed(2);
  document.getElementById("kpi-smart-price").textContent = money.format(data.avg_price);
  document.getElementById("kpi-smart-author").textContent = data.top_author || "N/A";
  document.getElementById("kpi-smart-author-count").textContent = `${data.top_author_count} livro(s)`;
  document.getElementById("kpi-smart-price-range").textContent = data.price_range;
  document.getElementById("kpi-smart-price-range-count").textContent = `${data.price_range_count} livro(s)`;

  // Deltas
  if (data.delta_rating_pct !== null) {
    const deltaRating = document.getElementById("kpi-smart-rating-delta");
    deltaRating.textContent = `${data.delta_rating_pct > 0 ? "+" : ""}${data.delta_rating_pct}% vs ano anterior`;
    deltaRating.className = `delta ${data.delta_rating_pct > 0 ? "positive" : "negative"}`;
  }

  if (data.delta_price_pct !== null) {
    const deltaPrice = document.getElementById("kpi-smart-price-delta");
    deltaPrice.textContent = `${data.delta_price_pct > 0 ? "+" : ""}${data.delta_price_pct}% vs ano anterior`;
    deltaPrice.className = `delta ${data.delta_price_pct < 0 ? "positive" : "negative"}`;
  }
}

// ===== Tabela de Livros =====
async function loadBooks() {
  const params = { ...state.filters, sort: state.sort, page: state.page, limit: state.pageSize };
  const qs = buildQueryString(params);
  const data = await getJSON(`/api/books?${qs}`);

  state.totalPages = data.pages;
  const tbody = document.getElementById("booksTableBody");
  tbody.innerHTML = "";

  if (data.books.length === 0) {
    tbody.innerHTML =
      '<tr><td colspan="7" style="text-align: center; padding: 20px;">Nenhum livro encontrado</td></tr>';
    document.getElementById("pageInfo").textContent = "0 / 0";
    document.getElementById("paginationInfo").textContent = "Nenhum resultado";
    updatePaginationButtons();
    return;
  }

  data.books.forEach((book) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${book.name}</td>
      <td>${book.author}</td>
      <td>${book.rating.toFixed(1)}</td>
      <td>${number.format(book.reviews)}</td>
      <td>${money.format(book.price)}</td>
      <td>${book.year}</td>
      <td>${book.genre}</td>
    `;
    tbody.appendChild(tr);
  });

  document.getElementById("pageInfo").textContent = `${state.page} / ${state.totalPages}`;
  document.getElementById("paginationInfo").textContent = `Página ${state.page} de ${state.totalPages} (${data.total} livros)`;
  updatePaginationButtons();
}

function updatePaginationButtons() {
  document.getElementById("prevPage").disabled = state.page <= 1;
  document.getElementById("nextPage").disabled = state.page >= state.totalPages;
}

// ===== KPIs Originais =====
function setKpi(id, value) {
  document.getElementById(id).textContent = value;
}

function fillOverview(data) {
  setKpi("kpi-total", number.format(data.total));
  setKpi("kpi-periodo", data.periodo);
  setKpi("kpi-rating", `${data.avaliacao_media.toFixed(2)} / 5`);
  setKpi("kpi-preco", money.format(data.preco_medio));
  setKpi("kpi-reviews", number.format(data.reviews_medios));
  setKpi("kpi-generos", data.generos.join(", "));
}

// ===== Gráficos =====
function buildAuthorsChart(data) {
  const labels = data.labels.map((author) => (author.length > 24 ? `${author.slice(0, 24)}...` : author));

  new Chart(document.getElementById("authorsChart"), {
    type: "bar",
    data: {
      labels,
      datasets: [
        {
          label: "Aparições",
          data: data.values,
          borderWidth: 1,
          backgroundColor: "rgba(15, 118, 110, 0.75)",
          borderColor: "rgba(15, 118, 110, 1)",
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      indexAxis: "y",
      plugins: { legend: { display: false } },
      scales: {
        x: { beginAtZero: true, ticks: { precision: 0 } },
      },
    },
  });
}

function buildGenrePie(data) {
  new Chart(document.getElementById("genrePieChart"), {
    type: "doughnut",
    data: {
      labels: data.genres,
      datasets: [
        {
          data: data.quantidade,
          backgroundColor: ["#0f766e", "#fb7185", "#0ea5e9", "#f59e0b"],
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
    },
  });
}

function buildGenreMetrics(data) {
  new Chart(document.getElementById("genreMetricsChart"), {
    type: "bar",
    data: {
      labels: data.genres,
      datasets: [
        {
          label: "Avaliação média",
          data: data.avaliacao_media,
          backgroundColor: "rgba(14, 165, 233, 0.75)",
        },
        {
          label: "Preço médio",
          data: data.preco_medio,
          backgroundColor: "rgba(251, 113, 133, 0.75)",
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: { y: { beginAtZero: true } },
    },
  });
}

function buildYearlyTrend(data) {
  new Chart(document.getElementById("yearlyTrendChart"), {
    type: "line",
    data: {
      labels: data.years,
      datasets: [
        {
          label: "Reviews médios",
          data: data.reviews_medios,
          yAxisID: "yReviews",
          borderColor: "#0f766e",
          backgroundColor: "rgba(15, 118, 110, 0.2)",
          tension: 0.25,
        },
        {
          label: "Avaliação média",
          data: data.avaliacao_media,
          yAxisID: "yRating",
          borderColor: "#fb7185",
          backgroundColor: "rgba(251, 113, 133, 0.2)",
          tension: 0.25,
        },
        {
          label: "Livros",
          data: data.livros,
          yAxisID: "yBooks",
          borderColor: "#0ea5e9",
          backgroundColor: "rgba(14, 165, 233, 0.2)",
          tension: 0.25,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      scales: {
        yReviews: { type: "linear", position: "left", beginAtZero: true },
        yRating: { type: "linear", position: "right", min: 4, max: 5, grid: { drawOnChartArea: false } },
        yBooks: { type: "linear", position: "right", beginAtZero: true, grid: { drawOnChartArea: false }, suggestedMax: 8 },
      },
    },
  });
}

// ===== Event Listeners =====
document.getElementById("filterYear").addEventListener("change", applyFilters);
document.getElementById("filterGenre").addEventListener("change", applyFilters);
document.getElementById("filterAuthor").addEventListener("change", applyFilters);
document.getElementById("searchBook").addEventListener("change", applyFilters);
document.getElementById("resetFilters").addEventListener("click", resetFilters);
document.getElementById("sortBy").addEventListener("change", (e) => {
  state.sort = e.target.value;
  state.page = 1;
  loadBooks();
});
document.getElementById("prevPage").addEventListener("click", () => {
  if (state.page > 1) {
    state.page--;
    loadBooks();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
});
document.getElementById("nextPage").addEventListener("click", () => {
  if (state.page < state.totalPages) {
    state.page++;
    loadBooks();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
});

// ===== Inicialização =====
async function init() {
  try {
    await loadFilters();
    const [overview, authors, genre, yearly] = await Promise.all([
      getJSON("/api/overview"),
      getJSON("/api/top-authors?limit=8"),
      getJSON("/api/genre-analysis"),
      getJSON("/api/yearly-trend"),
    ]);

    fillOverview(overview);
    buildAuthorsChart(authors);
    buildGenrePie(genre);
    buildGenreMetrics(genre);
    buildYearlyTrend(yearly);
    loadBooks();
    loadKpisSmart();
  } catch (error) {
    console.error(error);
    alert("Falha ao carregar dados. Verifique o backend.");
  }
}

init();
