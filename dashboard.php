<?php
// main dashboard - shows quick stats + projects the user can see
require_once __DIR__ . '/includes/auth_check.php';
require_once __DIR__ . '/includes/functions.php';

$userId = current_user_id();
$role   = current_user_role();
$stats  = get_task_stats($pdo, $userId, $role);
$projects = get_accessible_projects($pdo, $userId, $role);
?>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Dashboard - Task Hub</title>
  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body class="bg-light">

<?php require_once __DIR__ . '/includes/navbar.php'; ?>

<div class="container pb-5">
  <div class="d-flex justify-content-between align-items-center mb-4">
    <div>
      <h1 class="h4 m-0">Dashboard</h1>
      <small class="text-muted">Welcome back</small>
    </div>
    <div>
      <button type="button" id="refresh-stats-btn" class="btn btn-sm btn-outline-secondary me-1">Refresh</button>
      <a href="/project-task-hub/reports_link.php" class="btn btn-sm btn-primary">Reports</a>
    </div>
  </div>

  <!-- quick numbers -->
  <div class="row g-3 mb-4">
    <div class="col-6 col-md-3">
      <div class="card">
        <div class="card-body">
          <div class="text-muted small">Pending</div>
          <div class="fs-4 fw-bold" id="stat-pending"><?php echo (int)$stats['pending']; ?></div>
        </div>
      </div>
    </div>
    <div class="col-6 col-md-3">
      <div class="card">
        <div class="card-body">
          <div class="text-muted small">In Progress</div>
          <div class="fs-4 fw-bold" id="stat-in-progress"><?php echo (int)$stats['in_progress']; ?></div>
        </div>
      </div>
    </div>
    <div class="col-6 col-md-3">
      <div class="card">
        <div class="card-body">
          <div class="text-muted small">Completed</div>
          <div class="fs-4 fw-bold" id="stat-completed"><?php echo (int)$stats['completed']; ?></div>
        </div>
      </div>
    </div>
    <div class="col-6 col-md-3">
      <div class="card border-danger">
        <div class="card-body">
          <div class="text-danger small">Overdue</div>
          <div class="fs-4 fw-bold text-danger" id="stat-overdue"><?php echo (int)$stats['overdue']; ?></div>
        </div>
      </div>
    </div>
  </div>

  <h2 class="h5 mb-3">My Projects</h2>

  <?php if (empty($projects)): ?>
    <p class="text-muted">No projects yet. Create one from the Projects page.</p>
  <?php else: ?>
    <div class="row g-3">
      <?php foreach ($projects as $project): 
        $total     = (int)($project['total_tasks'] ?? 0);
        $completed = (int)($project['completed_tasks'] ?? 0);
        $percent   = $total > 0 ? round(($completed / $total) * 100) : 0;
      ?>
        <div class="col-md-6">
          <div class="card h-100">
            <div class="card-body">
              <h5 class="card-title"><?php echo htmlspecialchars($project['title']); ?></h5>
              <?php if (!empty($project['description'])): ?>
                <p class="card-text text-muted small"><?php echo htmlspecialchars(mb_strimwidth($project['description'], 0, 120, '...')); ?></p>
              <?php endif; ?>
              <?php if (!empty($project['deadline'])): ?>
                <p class="small mb-2"><strong>Deadline:</strong> <?php echo htmlspecialchars($project['deadline']); ?></p>
              <?php endif; ?>
              <div class="small mb-1">Progress: <?php echo $completed; ?> / <?php echo $total; ?> (<?php echo $percent; ?>%)</div>
              <div class="progress mb-3" style="height: 8px;">
                <div class="progress-bar" role="progressbar" style="width: <?php echo $percent; ?>%;"></div>
              </div>
              <a href="/project-task-hub/project_view.php?project_id=<?php echo (int)$project['id']; ?>" class="btn btn-sm btn-outline-primary">View Project</a>
            </div>
          </div>
        </div>
      <?php endforeach; ?>
    </div>
  <?php endif; ?>
</div>

<script src="https://code.jquery.com/jquery-3.7.1.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js"></script>
<script src="/project-task-hub/assets/js/app.js"></script>
</body>
</html>
