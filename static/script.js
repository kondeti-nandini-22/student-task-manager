const form = document.getElementById("task-form");
const taskList = document.getElementById("task-list");
const pendingCount = document.getElementById("pending-count");
const doneCount = document.getElementById("done-count");
const highCount = document.getElementById("high-count");
const taskCount = document.getElementById("task-count");
const resetButton = document.getElementById("reset-form");
const formTitle = document.getElementById("form-title");

let tasks = [];
let editingId = null;

async function loadTasks() {
  const response = await fetch("/api/tasks");
  const data = await response.json();
  tasks = Array.isArray(data) ? data : [];
  renderTasks();
  updateStats();
}

async function loadStats() {
  const response = await fetch("/api/stats");
  const data = await response.json();
  if (!data) return;

  const pending = tasks.filter((task) => task.status === "Pending").length;
  const completed = tasks.filter((task) => task.status === "Completed").length;
  const highPriority = tasks.filter((task) => task.priority === "High").length;

  pendingCount.textContent = pending;
  doneCount.textContent = completed;
  highCount.textContent = highPriority;
}

function renderTasks() {
  taskCount.textContent = `${tasks.length} task${tasks.length === 1 ? "" : "s"}`;

  if (!tasks.length) {
    taskList.innerHTML =
      '<div class="empty-state">No tasks yet. Add your first study goal.</div>';
    return;
  }

  taskList.innerHTML = tasks
    .map((task) => {
      const priorityClass = `badge-${task.priority.toLowerCase()}`;
      return `
            <article class="task-card">
                <div class="task-top">
                    <div>
                        <div class="task-title">${task.title}</div>
                        <div class="task-meta">${task.subject} • Due ${task.due_date || "No date"}</div>
                    </div>
                    <span class="badge ${priorityClass}">${task.priority}</span>
                </div>
                <div class="task-meta">${task.description || "No description added."}</div>
                <div class="task-meta">Status: ${task.status}</div>
                <div class="task-actions">
                    <button class="small-btn edit" onclick="editTask(${task.id})">Edit</button>
                    <button class="small-btn delete" onclick="deleteTask(${task.id})">Delete</button>
                </div>
            </article>
        `;
    })
    .join("");
}

function updateStats() {
  pendingCount.textContent = tasks.filter(
    (task) => task.status === "Pending",
  ).length;
  doneCount.textContent = tasks.filter(
    (task) => task.status === "Completed",
  ).length;
  highCount.textContent = tasks.filter(
    (task) => task.priority === "High",
  ).length;
}

async function saveTask(event) {
  event.preventDefault();

  const payload = {
    title: document.getElementById("title").value,
    subject: document.getElementById("subject").value,
    description: document.getElementById("description").value,
    due_date: document.getElementById("due_date").value || null,
    priority: document.getElementById("priority").value,
    status: document.getElementById("status").value,
  };

  const url = editingId ? `/api/tasks/${editingId}` : "/api/tasks";
  const method = editingId ? "PUT" : "POST";

  const response = await fetch(url, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  const result = await response.json();
  if (!response.ok) {
    alert(result.error || "Unable to save task.");
    return;
  }

  resetForm();
  await loadTasks();
}

function resetForm() {
  form.reset();
  editingId = null;
  formTitle.textContent = "Add a new task";
  document.getElementById("priority").value = "Medium";
  document.getElementById("status").value = "Pending";
}

async function editTask(id) {
  const task = tasks.find((item) => item.id === id);
  if (!task) return;

  editingId = id;
  formTitle.textContent = "Edit task";
  document.getElementById("task-id").value = task.id;
  document.getElementById("title").value = task.title;
  document.getElementById("subject").value = task.subject;
  document.getElementById("description").value = task.description || "";
  document.getElementById("due_date").value = task.due_date || "";
  document.getElementById("priority").value = task.priority;
  document.getElementById("status").value = task.status;
  window.scrollTo({ top: 0, behavior: "smooth" });
}

async function deleteTask(id) {
  const confirmed = confirm("Delete this task?");
  if (!confirmed) return;

  const response = await fetch(`/api/tasks/${id}`, { method: "DELETE" });
  const result = await response.json();
  if (!response.ok) {
    alert(result.error || "Unable to delete task.");
    return;
  }

  await loadTasks();
}

form.addEventListener("submit", saveTask);
resetButton.addEventListener("click", resetForm);

loadTasks();
