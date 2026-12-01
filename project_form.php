<?php
require 'includes/auth_check.php';
require_once __DIR__ . '/includes/functions.php';
if ($_SERVER['REQUEST_METHOD'] === 'POST' && !verify_csrf()) {
    http_response_code(400);
    exit('Invalid or expired form. Please go back, reload the page and try again.');
}

$error = '';
$title = '';
$description = '';
$deadline = '';

$project_id = 0;
if (isset($_GET['id'])) {
    $project_id = (int) $_GET['id'];
}

$project = null;

if ($project_id > 0) {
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

    $title = $project['title'];
    $description = (string) $project['description'];
    $deadline = (string) $project['deadline'];
}

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $title = trim($_POST['title']);
    $description = trim($_POST['description']);
    $deadline = trim($_POST['deadline']);

    if ($title == '') {
        $error = 'Title is required.';
    } elseif (strlen($title) > 150) {
        $error = 'Title is too long.';
    } elseif (strlen($description) > 2000) {
        $error = 'Description is too long.';
    } else {
        $deadline_ok = true;

        if ($deadline != '') {
            $parts = explode('-', $deadline);
            if (count($parts) != 3 || !checkdate((int) $parts[1], (int) $parts[2], (int) $parts[0])) {
                $deadline_ok = false;
            }
        }

        if (!$deadline_ok) {
            $error = 'Enter a valid deadline date.';
        } else {
            $deadline_value = $deadline;
            if ($deadline == '') {
                $deadline_value = null;
            }

            if ($project) {
                $stmt = $pdo->prepare('UPDATE projects SET title = ?, description = ?, deadline = ? WHERE id = ?');
                $stmt->execute([$title, $description, $deadline_value, $project_id]);
            } else {
                $pdo->beginTransaction();

                $stmt = $pdo->prepare('INSERT INTO projects (title, description, owner_id, deadline) VALUES (?, ?, ?, ?)');
                $stmt->execute([$title, $description, $_SESSION['user_id'], $deadline_value]);

                $new_id = $pdo->lastInsertId();

                $stmt = $pdo->prepare('INSERT INTO project_members (project_id, user_id) VALUES (?, ?)');
                $stmt->execute([$new_id, $_SESSION['user_id']]);

                $pdo->commit();
            }

            header('Location: projects.php');
            exit;
        }
    }
}
?>
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title><?php echo $project ? 'Edit project' : 'New project'; ?></title>
  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body>
  <div class="container mt-4" style="max-width: 600px;">
    <h1 class="h3 mb-3"><?php echo $project ? 'Edit project' : 'New project'; ?></h1>

    <?php if ($error != '') { ?>
      <div class="alert alert-danger"><?php echo $error; ?></div>
    <?php } ?>

    <form method="post"><?php echo csrf_field(); ?>
      <div class="mb-3">
        <label for="title" class="form-label">Title</label>
        <input type="text" class="form-control" id="title" name="title" value="<?php echo htmlspecialchars($title); ?>" required>
      </div>
      <div class="mb-3">
        <label for="description" class="form-label">Description</label>
        <textarea class="form-control" id="description" name="description" rows="4"><?php echo htmlspecialchars($description); ?></textarea>
      </div>
      <div class="mb-3">
        <label for="deadline" class="form-label">Deadline (optional)</label>
        <input type="date" class="form-control" id="deadline" name="deadline" value="<?php echo htmlspecialchars($deadline); ?>">
      </div>
      <button type="submit" class="btn btn-primary"><?php echo $project ? 'Save changes' : 'Create project'; ?></button>
      <a href="projects.php" class="btn btn-outline-secondary">Cancel</a>
    </form>
  </div>
</body>
</html>