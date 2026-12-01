<?php
// list of projects the current user can see
require 'includes/auth_check.php';

$user_id = $_SESSION['user_id'];
$role = $_SESSION['role'];

// optional search
$q = isset($_GET['q']) ? trim($_GET['q']) : '';

if ($role == 'admin') {
    if ($q !== '') {
        $stmt = $pdo->prepare("SELECT p.id, p.owner_id, p.title, p.description, p.deadline, u.full_name AS owner_name
                               FROM projects p
                               JOIN users u ON u.id = p.owner_id
                               WHERE p.title LIKE ? OR p.description LIKE ?
                               ORDER BY p.id DESC");
        $like = '%' . $q . '%';
        $stmt->execute([$like, $like]);
    } else {
        $stmt = $pdo->query("SELECT p.id, p.owner_id, p.title, p.description, p.deadline, u.full_name AS owner_name
                             FROM projects p
                             JOIN users u ON u.id = p.owner_id
                             ORDER BY p.id DESC");
    }
} else {
    if ($q !== '') {
        $stmt = $pdo->prepare("SELECT p.id, p.owner_id, p.title, p.description, p.deadline, u.full_name AS owner_name
                               FROM projects p
                               JOIN project_members pm ON pm.project_id = p.id
                               JOIN users u ON u.id = p.owner_id
                               WHERE pm.user_id = ? AND (p.title LIKE ? OR p.description LIKE ?)
                               ORDER BY p.id DESC");
        $like = '%' . $q . '%';
        $stmt->execute([$user_id, $like, $like]);
    } else {
        $stmt = $pdo->prepare("SELECT p.id, p.owner_id, p.title, p.description, p.deadline, u.full_name AS owner_name
                               FROM projects p
                               JOIN project_members pm ON pm.project_id = p.id
                               JOIN users u ON u.id = p.owner_id
                               WHERE pm.user_id = ?
                               ORDER BY p.id DESC");
        $stmt->execute([$user_id]);
    }
}

$projects = $stmt->fetchAll();
?>
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Projects - Task Hub</title>
  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body class="bg-light">

<?php 
// try to use the shared navbar if it exists
if (file_exists(__DIR__ . '/includes/navbar.php')) {
    require_once __DIR__ . '/includes/navbar.php';
} else {
?>
  <div class="container mt-3">
    <div class="d-flex justify-content-between">
      <span>Hello, <?php echo htmlspecialchars($_SESSION['full_name']); ?></span>
      <span>
        <a href="dashboard.php" class="me-2">Dashboard</a>
        <a href="logout.php">Logout</a>
      </span>
    </div>
  </div>
<?php } ?>

<div class="container mt-4 pb-5">
  <div class="d-flex justify-content-between align-items-center mb-3">
    <h1 class="h3 mb-0">Projects</h1>
    <a href="project_form.php" class="btn btn-primary">New project</a>
  </div>

  <form method="get" class="mb-3">
    <div class="input-group" style="max-width: 360px;">
      <input type="text" name="q" class="form-control" placeholder="Search projects..."
             value="<?php echo htmlspecialchars($q); ?>">
      <button class="btn btn-outline-secondary" type="submit">Search</button>
      <?php if ($q !== ''): ?>
        <a href="projects.php" class="btn btn-outline-secondary">Clear</a>
      <?php endif; ?>
    </div>
  </form>

  <?php if (count($projects) == 0): ?>
    <div class="alert alert-info">
      <?php echo $q !== '' ? 'No projects matched your search.' : 'No projects yet.'; ?>
    </div>
  <?php else: ?>
    <div class="row">
      <?php foreach ($projects as $project): ?>
        <div class="col-md-6 mb-3">
          <div class="card h-100">
            <div class="card-body">
              <h2 class="h5"><?php echo htmlspecialchars($project['title']); ?></h2>
              <p class="text-muted small mb-1">
                Owner: <?php echo htmlspecialchars($project['owner_name']); ?>
                <?php if ($project['deadline']): ?>
                  · Due <?php echo htmlspecialchars($project['deadline']); ?>
                <?php endif; ?>
              </p>
              <?php if ($project['description']): ?>
                <p><?php echo htmlspecialchars(mb_strimwidth($project['description'], 0, 140, '...')); ?></p>
              <?php endif; ?>
              <div class="mt-2">
                <a href="project_view.php?project_id=<?php echo $project['id']; ?>" class="btn btn-sm btn-outline-primary">Open</a>
                <?php if ($project['owner_id'] == $user_id || $role == 'admin'): ?>
                  <a href="project_form.php?id=<?php echo $project['id']; ?>" class="btn btn-sm btn-outline-secondary">Edit</a>
                  <a href="project_members.php?id=<?php echo $project['id']; ?>" class="btn btn-sm btn-outline-secondary">Members</a>
                <?php endif; ?>
              </div>
            </div>
          </div>
        </div>
      <?php endforeach; ?>
    </div>
  <?php endif; ?>
</div>
</body>
</html>
