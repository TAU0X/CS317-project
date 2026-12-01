<?php
require 'includes/auth_check.php';
require_once __DIR__ . '/includes/functions.php';
if ($_SERVER['REQUEST_METHOD'] === 'POST' && !verify_csrf()) {
    http_response_code(400);
    exit('Invalid or expired form. Please go back, reload the page and try again.');
}

$project_id = 0;
if (isset($_GET['id'])) {
    $project_id = (int) $_GET['id'];
}

$stmt = $pdo->prepare('SELECT * FROM projects WHERE id = ?');
$stmt->execute([$project_id]);
$project = $stmt->fetch();

if (!$project) {
    echo 'Project not found.';
    exit;
}

if ($project['owner_id'] != $_SESSION['user_id'] && $_SESSION['role'] != 'admin') {
    http_response_code(403);
    echo 'Access denied.';
    exit;
}

$error = '';
$success = '';

$action = '';
if (isset($_POST['action'])) {
    $action = $_POST['action'];
}

if ($_SERVER['REQUEST_METHOD'] === 'POST' && $action == 'add') {
    $email = trim($_POST['email']);

    if ($email == '') {
        $error = 'Enter an email address.';
    } else {
        $stmt = $pdo->prepare('SELECT id, full_name FROM users WHERE email = ?');
        $stmt->execute([$email]);
        $new_member = $stmt->fetch();

        if (!$new_member) {
            $error = 'No user found with that email.';
        } else {
            $stmt = $pdo->prepare('SELECT user_id FROM project_members WHERE project_id = ? AND user_id = ?');
            $stmt->execute([$project_id, $new_member['id']]);

            if ($stmt->fetch()) {
                $error = 'This user is already a member.';
            } else {
                $stmt = $pdo->prepare('INSERT INTO project_members (project_id, user_id) VALUES (?, ?)');
                $stmt->execute([$project_id, $new_member['id']]);
                $success = $new_member['full_name'] . ' was added.';
            }
        }
    }
}

if ($_SERVER['REQUEST_METHOD'] === 'POST' && $action == 'remove') {
    $remove_id = (int) $_POST['user_id'];

    if ($remove_id == $project['owner_id']) {
        $error = 'The owner cannot be removed.';
    } else {
        $pdo->beginTransaction();

        $stmt = $pdo->prepare('DELETE FROM project_members WHERE project_id = ? AND user_id = ?');
        $stmt->execute([$project_id, $remove_id]);

        $stmt = $pdo->prepare('UPDATE tasks SET assigned_to = NULL WHERE project_id = ? AND assigned_to = ?');
        $stmt->execute([$project_id, $remove_id]);

        $pdo->commit();
        $success = 'Member removed.';
    }
}

$stmt = $pdo->prepare('SELECT users.id, users.full_name, users.email
                       FROM project_members
                       JOIN users ON users.id = project_members.user_id
                       WHERE project_members.project_id = ?
                       ORDER BY users.full_name');
$stmt->execute([$project_id]);
$members = $stmt->fetchAll();
?>
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Members</title>
  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body>
  <div class="container mt-4" style="max-width: 650px;">
    <h1 class="h3 mb-1">Members</h1>
    <p class="text-muted">Project: <?php echo htmlspecialchars($project['title']); ?></p>

    <?php if ($error != '') { ?>
      <div class="alert alert-danger"><?php echo htmlspecialchars($error); ?></div>
    <?php } ?>

    <?php if ($success != '') { ?>
      <div class="alert alert-success"><?php echo htmlspecialchars($success); ?></div>
    <?php } ?>

    <form method="post" class="mb-4"><?php echo csrf_field(); ?>
      <input type="hidden" name="action" value="add">
      <label for="email" class="form-label">Add a member by email</label>
      <div class="input-group">
        <input type="email" class="form-control" id="email" name="email" required>
        <button type="submit" class="btn btn-primary">Add</button>
      </div>
    </form>

    <ul class="list-group mb-3">
      <?php foreach ($members as $member) { ?>
        <li class="list-group-item d-flex justify-content-between align-items-center">
          <span>
            <?php echo htmlspecialchars($member['full_name']); ?>
            <?php if ($member['id'] == $project['owner_id']) { ?>
              <span class="badge bg-secondary">Owner</span>
            <?php } ?>
            <br>
            <small class="text-muted"><?php echo htmlspecialchars($member['email']); ?></small>
          </span>

          <?php if ($member['id'] != $project['owner_id']) { ?>
            <form method="post" onsubmit="return confirm('Remove this member?');"><?php echo csrf_field(); ?>
              <input type="hidden" name="action" value="remove">
              <input type="hidden" name="user_id" value="<?php echo $member['id']; ?>">
              <button type="submit" class="btn btn-sm btn-outline-danger">Remove</button>
            </form>
          <?php } ?>
        </li>
      <?php } ?>
    </ul>

    <a href="projects.php" class="btn btn-outline-secondary">Back to projects</a>
  </div>
</body>
</html>