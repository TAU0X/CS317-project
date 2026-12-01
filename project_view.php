<?php
// project detail page - tasks + members + filters
require_once __DIR__ . '/includes/auth_check.php';
require_once __DIR__ . '/includes/functions.php';
require_once __DIR__ . '/includes/project_access.php';

$projectId = (int) ($_GET['project_id'] ?? 0);
if ($projectId <= 0) {
    header('Location: /project-task-hub/dashboard.php');
    exit;
}

if (!can_access_project($pdo, current_user_id(), $projectId)) {
    http_response_code(403);
    exit('Access denied.');
}

$stmt = $pdo->prepare("
    SELECT p.*, u.full_name AS owner_name
    FROM projects p
    LEFT JOIN users u ON p.owner_id = u.id
    WHERE p.id = :pid
");
$stmt->execute(['pid' => $projectId]);
$project = $stmt->fetch();

if (!$project) {
    header('Location: /project-task-hub/dashboard.php');
    exit;
}

// Fetch project members
$memberStmt = $pdo->prepare("
    SELECT u.id, u.full_name, u.role
    FROM project_members pm
    INNER JOIN users u ON pm.user_id = u.id
    WHERE pm.project_id = :pid
    ORDER BY u.full_name ASC
");
$memberStmt->execute(['pid' => $projectId]);
$members = $memberStmt->fetchAll();

// Fetch project tasks
$taskStmt = $pdo->prepare("
    SELECT t.*, u.full_name AS assignee_name
    FROM tasks t
    LEFT JOIN users u ON t.assigned_to = u.id
    WHERE t.project_id = :pid
    ORDER BY t.id DESC
");
$taskStmt->execute(['pid' => $projectId]);
$tasks = $taskStmt->fetchAll();
?>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="csrf-token" content="<?= htmlspecialchars(csrf_token(), ENT_QUOTES, 'UTF-8') ?>">
  <title><?= htmlspecialchars($project['title'], ENT_QUOTES, 'UTF-8') ?> - Task Hub</title>
  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">
  <style>
    .task-overdue {
      background-color: #f8d7da !important;
    }
  </style>
</head>
<body class="bg-light">

<?php require_once __DIR__ . '/includes/navbar.php'; ?>

<div class="container pb-5" id="project-view" data-project-id="<?= $projectId ?>">
  <div class="mb-3">
    <a href="/project-task-hub/dashboard.php" class="text-decoration-none small">&larr; Back to Dashboard</a>
  </div>

  <!-- Project Header -->
  <div class="card mb-4">
    <div class="card-body">
      <div class="d-flex flex-wrap justify-content-between align-items-start gap-2">
        <div>
          <h1 class="h4 mb-1"><?php echo htmlspecialchars($project['title']); ?></h1>
          <p class="text-muted mb-2"><?php echo htmlspecialchars($project['description'] ?? ''); ?></p>
        </div>
        <a href="/project-task-hub/task_form.php?project_id=<?= $projectId ?>" class="btn btn-sm btn-primary">+ Add Task</a>
      </div>

      <div class="row g-2 small mt-2">
        <div class="col-md-4">
          <strong>Deadline:</strong> <?= htmlspecialchars($project['deadline'] ?? 'N/A', ENT_QUOTES, 'UTF-8') ?>
        </div>
        <div class="col-md-8">
          <strong>Members:</strong>
          <?php if (empty($members)): ?>
            <span class="text-muted">None</span>
          <?php else: ?>
            <?php foreach ($members as $idx => $m): ?>
              <?= htmlspecialchars($m['full_name'], ENT_QUOTES, 'UTF-8') ?><?= $idx < count($members) - 1 ? ', ' : '' ?>
            <?php endforeach; ?>
          <?php endif; ?>
        </div>
      </div>
    </div>
  </div>

  <!-- Search & Filters -->
  <div class="card mb-4">
    <div class="card-body">
      <div class="row g-2">
        <div class="col-md-6">
          <input type="text" id="task-search" class="form-control form-control-sm" placeholder="Search tasks by title or description...">
        </div>
        <div class="col-6 col-md-3">
          <select id="task-status-filter" class="form-select form-select-sm">
            <option value="">All Statuses</option>
            <option value="pending">Pending</option>
            <option value="in_progress">In Progress</option>
            <option value="completed">Completed</option>
          </select>
        </div>
        <div class="col-6 col-md-3">
          <select id="task-priority-filter" class="form-select form-select-sm">
            <option value="">All Priorities</option>
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
          </select>
        </div>
      </div>
    </div>
  </div>

  <!-- Tasks Table -->
  <div class="card">
    <div class="table-responsive">
      <table class="table table-bordered align-middle mb-0" id="tasks-table">
        <thead class="table-light">
          <tr>
            <th>Title</th>
            <th>Assignee</th>
            <th>Priority</th>
            <th>Due Date</th>
            <th>Status</th>
            <th style="width: 110px;">Actions</th>
          </tr>
        </thead>
        <tbody id="tasks-tbody">
          <?php if (empty($tasks)): ?>
            <tr>
              <td colspan="6" class="text-center text-muted py-4">No tasks in this project.</td>
            </tr>
          <?php else: ?>
            <?php foreach ($tasks as $task): ?>
              <?php
                $isOverdue = ($task['status'] !== 'completed')
                    && !empty($task['due_date'])
                    && ($task['due_date'] < date('Y-m-d'));
                $priority = $task['priority'] ?? 'medium';
                $priorityClass = match($priority) {
                  'high' => 'bg-danger',
                  'low'  => 'bg-secondary',
                  default => 'bg-info text-dark',
                };
              ?>
              <tr class="<?= $isOverdue ? 'task-overdue' : '' ?>" data-task-id="<?= (int) $task['id'] ?>">
                <td class="fw-semibold"><?= htmlspecialchars($task['title'], ENT_QUOTES, 'UTF-8') ?></td>
                <td><?= htmlspecialchars($task['assignee_name'] ?? 'Unassigned', ENT_QUOTES, 'UTF-8') ?></td>
                <td><span class="badge <?= $priorityClass ?> task-priority-badge"><?= htmlspecialchars($priority, ENT_QUOTES, 'UTF-8') ?></span></td>
                <td><?= htmlspecialchars($task['due_date'] ?? '-', ENT_QUOTES, 'UTF-8') ?></td>
                <td>
                  <select class="form-select form-select-sm task-status-select" data-task-id="<?= (int) $task['id'] ?>">
                    <option value="pending" <?= $task['status'] === 'pending' ? 'selected' : '' ?>>pending</option>
                    <option value="in_progress" <?= $task['status'] === 'in_progress' ? 'selected' : '' ?>>in_progress</option>
                    <option value="completed" <?= $task['status'] === 'completed' ? 'selected' : '' ?>>completed</option>
                  </select>
                </td>
                <td>
                  <a href="/project-task-hub/task_form.php?id=<?= (int) $task['id'] ?>&project_id=<?= $projectId ?>" class="btn btn-sm btn-outline-secondary">Edit</a>
                </td>
              </tr>
            <?php endforeach; ?>
          <?php endif; ?>
        </tbody>
      </table>
    </div>
  </div>
</div>

<!-- Toast Container -->
<div class="toast-container position-fixed bottom-0 end-0 p-3" id="toast-container"></div>

<script src="https://code.jquery.com/jquery-3.7.1.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js"></script>
<script src="/project-task-hub/assets/js/app.js"></script>
</body>
</html>