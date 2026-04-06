const formatNumber = (value) =>
  new Intl.NumberFormat("en-IN", { maximumFractionDigits: 2 }).format(value);

function createMetricCard(label, value, hint = "") {
  const card = document.createElement("div");
  card.className = "summary-card";
  card.innerHTML = `
    <strong>${value}</strong>
    <span>${label}</span>
    <p class="muted">${hint}</p>
  `;
  return card;
}

function renderHeroStats(summary) {
  const heroStats = document.getElementById("heroStats");
  const cards = [
    { label: "Students", value: formatNumber(summary.totalStudents) },
    { label: "Pass Rate", value: `${summary.passRate}%` },
    { label: "Avg Study Hours", value: formatNumber(summary.avgStudyHours) },
    { label: "Avg Attendance", value: `${summary.avgAttendance}%` },
  ];

  heroStats.innerHTML = "";
  cards.forEach((item) => {
    const stat = document.createElement("div");
    stat.className = "hero-stat";
    stat.innerHTML = `<strong>${item.value}</strong><span>${item.label}</span>`;
    heroStats.appendChild(stat);
  });
}

function renderSummary(summary) {
  const grid = document.getElementById("summaryGrid");
  grid.innerHTML = "";
  grid.append(
    createMetricCard("Total students", formatNumber(summary.totalStudents), "Dataset ma available records"),
    createMetricCard("Average study hours", formatNumber(summary.avgStudyHours), "Daily effort overview"),
    createMetricCard("Average attendance", `${summary.avgAttendance}%`, "Class participation level"),
    createMetricCard("Average previous marks", formatNumber(summary.avgPreviousMarks), "Historical academic score"),
    createMetricCard("Pass rate", `${summary.passRate}%`, "Result column mathi calculated"),
    createMetricCard("Model ready", "Yes", "Prediction form live connected che")
  );
}

function renderBars(targetId, data) {
  const root = document.getElementById(targetId);
  root.innerHTML = "";
  const maxCount = Math.max(...data.map((item) => item.count), 1);

  data.forEach((item) => {
    const row = document.createElement("div");
    row.className = "chart-row";
    row.innerHTML = `
      <div class="chart-label">
        <span>${item.label}</span>
        <span>${formatNumber(item.count)} students • ${item.passRate}% pass</span>
      </div>
      <div class="bar-track">
        <div class="bar-fill" style="width:${(item.count / maxCount) * 100}%"></div>
      </div>
    `;
    root.appendChild(row);
  });
}

function renderTopStudents(students) {
  const root = document.getElementById("topStudents");
  root.innerHTML = "";

  students.forEach((student, index) => {
    const card = document.createElement("div");
    card.className = "student-item";
    card.innerHTML = `
      <div class="student-topline">
        <strong>Student ${index + 1}</strong>
        <span class="badge">${student.result === 1 ? "Pass" : "Fail"}</span>
      </div>
      <div class="muted">Study Hours: ${student.study_hours} | Attendance: ${student.attendance}% | Previous Marks: ${student.previous_marks}</div>
    `;
    root.appendChild(card);
  });
}

function renderPreview(rows) {
  const tbody = document.getElementById("previewTable");
  tbody.innerHTML = "";
  rows.forEach((row) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${row.study_hours}</td>
      <td>${row.attendance}</td>
      <td>${row.previous_marks}</td>
      <td>${row.result === 1 ? "Pass" : "Fail"}</td>
    `;
    tbody.appendChild(tr);
  });
}

function renderPrediction(data) {
  const root = document.getElementById("predictResult");
  const pass = data.prediction === 1;
  root.innerHTML = `
    <div class="result-main">
      <div>
        <p class="muted">Predicted Result</p>
        <strong class="${pass ? "result-pass" : "result-fail"}">${pass ? "Pass" : "Fail"}</strong>
      </div>
      <div>
        <p class="muted">Confidence</p>
        <strong>${data.probability}%</strong>
      </div>
    </div>
    <div class="feature-list">
      <div>
        <p class="muted">Performance Score</p>
        <strong>${data.features.performance_score}</strong>
      </div>
      <div>
        <p class="muted">Study Efficiency</p>
        <strong>${data.features.study_efficiency}</strong>
      </div>
      <div>
        <p class="muted">Attendance Category</p>
        <strong>${data.features.attendance_category}</strong>
      </div>
    </div>
  `;
}

async function loadDashboard() {
  const response = await fetch("/api/dashboard");
  if (!response.ok) {
    throw new Error("Dashboard data load failed.");
  }
  const data = await response.json();
  renderHeroStats(data.summary);
  renderSummary(data.summary);
  renderBars("studyHoursChart", data.charts.studyHours);
  renderBars("attendanceChart", data.charts.attendance);
  renderBars("marksChart", data.charts.marks);
  renderTopStudents(data.topStudents);
  renderPreview(data.preview);
}

async function handlePredictionSubmit(event) {
  event.preventDefault();
  const formData = new FormData(event.currentTarget);
  const params = new URLSearchParams(formData);
  const resultCard = document.getElementById("predictResult");
  resultCard.innerHTML = `<p class="muted">Prediction calculate thai rahyu che...</p>`;

  try {
    const response = await fetch(`/api/predict?${params.toString()}`);
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "Prediction failed.");
    }
    renderPrediction(data);
  } catch (error) {
    resultCard.innerHTML = `<p class="muted">${error.message}</p>`;
  }
}

document.getElementById("predictForm").addEventListener("submit", handlePredictionSubmit);

loadDashboard().catch((error) => {
  document.getElementById("summaryGrid").innerHTML = `<p class="muted">${error.message}</p>`;
});
