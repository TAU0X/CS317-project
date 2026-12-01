<?php
require_once __DIR__ . '/includes/auth_check.php';
require_once __DIR__ . '/includes/functions.php';
require_admin();

function e($v) { return htmlspecialchars((string)$v, ENT_QUOTES, 'UTF-8'); }

$adminId = current_user_id();
$msg = $err = '';

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    if (!verify_csrf()) {
        $err = 'Invalid CSRF token.';
    } else {
        $act = $_POST['action'] ?? '';
        if ($act === 'role') {
            $uid = (int)($_POST['user_id'] ?? 0);
            $role = $_POST['role'] ?? '';
            if ($uid > 0 && in_array($role, ['admin', 'member'], true)) {
                $pdo->prepare("UPDATE users SET role=? WHERE id=?")->execute([$role, $uid]);
                $msg = 'Role updated.';
            }
        } elseif ($act === 'del_user') {
            $uid = (int)($_POST['user_id'] ?? 0);
            if ($uid === $adminId) {
                $err = 'Cannot delete your own account.';
            } elseif ($uid > 0) {
                $pdo->prepare("DELETE FROM users WHERE id=?")->execute([$uid]);
                $msg = 'User deleted.';
            }
        } elseif ($act === 'del_project') {
            $pid = (int)($_POST['project_id'] ?? 0);
            if ($pid > 0) {
                $pdo->prepare("DELETE FROM projects WHERE id=?")->execute([$pid]);
                $msg = 'Project deleted.';
            }
        }
    }
}

$users = $pdo->query("SELECT id, full_name, email, role FROM users ORDER BY id")->fetchAll();
$projects = $pdo->query("SELECT p.id, p.title, p.deadline, u.full_name AS owner FROM projects p LEFT JOIN users u ON p.owner_id=u.id ORDER BY p.id")->fetchAll();
?>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Admin - Task Hub</title>
  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body class="bg-light">
<?php require_once __DIR__ . '/includes/navbar.php'; ?>

<div class="container pb-5">
  <h1 class="h4 mb-3">Admin</h1>
  <?php if ($msg): ?><div class="alert alert-success py-2"><?= e($msg) ?></div><?php endif; ?>
  <?php if ($err): ?><div class="alert alert-danger py-2"><?= e($err) ?></div><?php endif; ?>

  <div class="card mb-4">
    <div class="card-header bg-white fw-semibold">Users</div>
    <div class="table-responsive">
      <table class="table table-bordered align-middle mb-0">
        <thead class="table-light"><tr><th>ID</th><th>Name</th><th>Email</th><th>Role</th><th>Delete</th></tr></thead>
        <tbody>
          <?php foreach ($users as $u): $uid = (int)$u['id']; ?>
          <tr>
            <td><?= $uid ?></td>
            <td><?= e($u['full_name']) ?></td>
            <td><?= e($u['email']) ?></td>
            <td>
              <form method="post" class="d-flex gap-1 m-0">
                <?= csrf_field() ?>
                <input type="hidden" name="action" value="role">
                <input type="hidden" name="user_id" value="<?= $uid ?>">
                <select name="role" class="form-select form-select-sm w-auto">
                  <option value="member" <?= $u['role']==='member'?'selected':'' ?>>member</option>
                  <option value="admin" <?= $u['role']==='admin'?'selected':'' ?>>admin</option>
                </select>
                <button class="btn btn-sm btn-outline-primary">Save</button>
              </form>
            </td>
            <td>
              <?php if ($uid === $adminId): ?>
                <span class="text-muted small">Self</span>
              <?php else: ?>
                <form method="post" class="m-0">
                  <?= csrf_field() ?>
                  <input type="hidden" name="action" value="del_user">
                  <input type="hidden" name="user_id" value="<?= $uid ?>">
                  <button class="btn btn-sm btn-outline-danger btn-delete-confirm" data-confirm-message="Delete <?= e($u['full_name']) ?>?">Delete</button>
                </form>
              <?php endif; ?>
            </td>
          </tr>
          <?php endforeach; ?>
        </tbody>
      </table>
    </div>
  </div>

  <div class="card">
    <div class="card-header bg-white fw-semibold">Projects</div>
    <div class="table-responsive">
      <table class="table table-bordered align-middle mb-0">
        <thead class="table-light"><tr><th>ID</th><th>Title</th><th>Owner</th><th>Deadline</th><th>Delete</th></tr></thead>
        <tbody>
          <?php foreach ($projects as $p): ?>
          <tr>
            <td><?= (int)$p['id'] ?></td>
            <td><?= e($p['title']) ?></td>
            <td><?= e($p['owner'] ?? '-') ?></td>
            <td><?= e($p['deadline'] ?? '-') ?></td>
            <td>
              <form method="post" class="m-0">
                <?= csrf_field() ?>
                <input type="hidden" name="action" value="del_project">
                <input type="hidden" name="project_id" value="<?= (int)$p['id'] ?>">
                <button class="btn btn-sm btn-outline-danger btn-delete-confirm" data-confirm-message="Delete <?= e($p['title']) ?>?">Delete</button>
              </form>
            </td>
          </tr>
          <?php endforeach; ?>
        </tbody>
      </table>
    </div>
  </div>
</div>

<div class="toast-container position-fixed bottom-0 end-0 p-3" id="toast-container"></div>
<script src="https://code.jquery.com/jquery-3.7.1.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js"></script>
<script src="/project-task-hub/assets/js/app.js"></script>
</body>
</html>