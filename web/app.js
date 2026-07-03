const money = new Intl.NumberFormat("pt-BR", {
  style: "currency",
  currency: "USD",
  maximumFractionDigits: 2,
});

const number = new Intl.NumberFormat("pt-BR");

async function getJSON(path) {
  const response = await fetch(path);
  if (!response.ok) {
    throw new Error(`Falha ao buscar ${path}`);
  }
  return response.json();
}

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

function buildAuthorsChart(data) {
  const labels = data.labels.map((author) => (
    author.length > 24 ? `${author.slice(0, 24)}...` : author
  ));

  new Chart(document.getElementById("authorsChart"), {
    type: "bar",
    data: {
      labels,
      datasets: [{
        label: "Aparicoes",
        data: data.values,
        borderWidth: 1,
        backgroundColor: "rgba(15, 118, 110, 0.75)",
        borderColor: "rgba(15, 118, 110, 1)",
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      indexAxis: "y",
      plugins: {
        legend: { display: false },
      },
      scales: {
        x: {
          beginAtZero: true,
          ticks: {
            precision: 0,
          },
        },
      },
    },
  });
}

function buildGenrePie(data) {
  new Chart(document.getElementById("genrePieChart"), {
    type: "doughnut",
    data: {
      labels: data.genres,
      datasets: [{
        data: data.quantidade,
        backgroundColor: ["#0f766e", "#fb7185", "#0ea5e9", "#f59e0b"],
      }],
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
          label: "Avaliacao media",
          data: data.avaliacao_media,
          backgroundColor: "rgba(14, 165, 233, 0.75)",
        },
        {
          label: "Preco medio",
          data: data.preco_medio,
          backgroundColor: "rgba(251, 113, 133, 0.75)",
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: { beginAtZero: true },
      },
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
          label: "Reviews medios",
          data: data.reviews_medios,
          yAxisID: "yReviews",
          borderColor: "#0f766e",
          backgroundColor: "rgba(15, 118, 110, 0.2)",
          tension: 0.25,
        },
        {
          label: "Avaliacao media",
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
      interaction: {
        mode: "index",
        intersect: false,
      },
      scales: {
        yReviews: {
          type: "linear",
          position: "left",
          beginAtZero: true,
        },
        yRating: {
          type: "linear",
          position: "right",
          min: 4,
          max: 5,
          grid: { drawOnChartArea: false },
        },
        yBooks: {
          type: "linear",
          position: "right",
          beginAtZero: true,
          grid: { drawOnChartArea: false },
          suggestedMax: 8,
        },
      },
    },
  });
}

async function init() {
  try {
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
  } catch (error) {
    console.error(error);
    alert("Nao foi possivel carregar os dados. Verifique o backend.");
  }
}

init();
