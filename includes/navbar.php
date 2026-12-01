<?php
$currentPage = basename($_SERVER['PHP_SELF'] ?? '');
?>
<nav class="navbar navbar-expand-lg navbar-light bg-white border-bottom mb-4">
  <div class="container">
    <a class="navbar-brand" href="/project-task-hub/dashboard.php">Task Hub</a>
    <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#navMenu">
      <span class="navbar-toggler-icon"></span>
    </button>
    <div class="collapse navbar-collapse" id="navMenu">
      <ul class="navbar-nav me-auto">
        <li class="nav-item">
          <a class="nav-link <?= $currentPage === 'dashboard.php' ? 'active' : '' ?>" href="/project-task-hub/dashboard.php">Dashboard</a>
        </li>
        <li class="nav-item">
          <a class="nav-link <?= $currentPage === 'projects.php' ? 'active' : '' ?>" href="/project-task-hub/projects.php">Projects</a>
        </li>
        <li class="nav-item">
          <a class="nav-link" href="/project-task-hub/reports_link.php">Reports</a>
        </li>
        <?php if (function_exists('is_admin') && is_admin()): ?>
          <li class="nav-item">
            <a class="nav-link <?= $currentPage === 'admin.php' ? 'active' : '' ?>" href="/project-task-hub/admin.php">Admin</a>
          </li>
        <?php endif; ?>
      </ul>
      <span class="navbar-text text-muted small">
        <?= htmlspecialchars($_SESSION['full_name'] ?? '', ENT_QUOTES, 'UTF-8') ?>
      </span>
      <a class="btn btn-sm btn-outline-secondary ms-3" href="/project-task-hub/logout.php">Logout</a>
    </div>
  </div>
</nav>