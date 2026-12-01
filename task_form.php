<?php
require 'includes/auth_check.php';
require 'includes/project_access.php';
require_once __DIR__ . '/includes/functions.php';
if ($_SERVER['REQUEST_METHOD'] === 'POST' && !verify_csrf()) {
    http_response_code(400);
    exit('Invalid or expired form. Please go back, reload the page and try again.');
}

$task_id = 0;
if (isset($_GET['id'])) {
    $task_id = (int) $_GET['id'];
}

$task = null;
$project_id = 0;

if ($task_id > 0) {
    $stmt = $pdo->prepare('SELECT * FROM tasks WHERE id = ?');
    $stmt->execute([$task_id]);
    $task = $stmt->fetch();

    if (!$task) {
        echo 'Task not found.';
        exit;
    }

    $project_id = (int) $task['project_id'];
} else {
    if (isset($_GET['project_id'])) {
        $project_id = (int) $_GET['project_id'];
    }
}

$stmt = $pdo->prepare('SELECT * FROM projects WHERE id = ?');
$stmt->execute([$project_id]);
$project = $stmt->fetch();

if (!$project) {
    echo 'Project not found.';
    exit;
}

if (!can_access_project($pdo, $_SESSION['user_id'], $project_id)) {
    http_response_code(403);
    echo 'Access denied.';
    exit;
}

$stmt = $pdo->prepare('SELECT users.id, users.full_name
                       FROM project_members
                       JOIN users ON users.id = project_members.user_id
                       WHERE project_members.project_id = ?
                       ORDER BY users.full_name');
$stmt->execute([$project_id]);
$members = $stmt->fetchAll();

$can_delete = false;
if ($task) {
    if ($_SESSION['role'] == 'admin' || $project['owner_id'] == $_SESSION['user_id'] || $task['assigned_to'] == $_SESSION['user_id']) {
        $can_delete = true;
    }
}

$error = '';
$title = '';
$description = '';
$assigned_to = '';
$status = 'pending';
$priority = 'medium';
$due_date = '';

if ($task) {
    $title = $task['title'];
    $description = (string) $task['description'];
    $assigned_to = (string) $task['assigned_to'];
    $status = $task['status'];
    $priority = $task['priority'];
    $due_date = (string) $task['due_date'];
}

$action = '';
if (isset($_POST['action'])) {
    $action = $_POST['action'];
}

if ($_SERVER['REQUEST_METHOD'] === 'POST' && $action == 'delete' && $task) {
    if (!$can_delete) {
        http_response_code(403);
        echo 'Access denied.';
        exit;
    }

    $stmt = $pdo->prepare('DELETE FROM tasks WHERE id = ?');
    $stmt->execute([$task_id]);

    header('Location: project_view.php?project_id=' . $project_id);
    exit;
}

if ($_SERVER['REQUEST_METHOD'] === 'POST' && $action == 'save') {
    $title = trim($_POST['title']);
    $description = trim($_POST['description']);
    $assigned_to = trim($_POST['assigned_to']);
    $status = $_POST['status'];
    $priority = $_POST['priority'];
    $due_date = trim($_POST['due_date']);

    $member_ids = [];
    foreach ($members as $member) {
        $member_ids[] = (int) $member['id'];
    }

    if ($title == '') {
        $error = 'Title is required.';
    } elseif (strlen($title) > 150) {
        $error = 'Title is too long.';
    } elseif (strlen($description) > 2000) {
        $error = 'Description is too long.';
    } elseif ($assigned_to != '' && !in_array((int) $assigned_to, $member_ids)) {
        $error = 'The person must be a member of this project.';
    } elseif (!in_array($status, ['pending', 'in_progress', 'completed'])) {
        $error = 'Choose a valid status.';
    } elseif (!in_array($priority, ['low', 'medium', 'high'])) {
        $error = 'Choose a valid priority.';
    } elseif ($due_date != '' && !is_valid_date($due_date)) {
        $error = 'Enter a valid due date.';
    } elseif (!$task && $due_date != '' && $due_date < date('Y-m-d')) {
        $error = 'The due date cannot be in the past.';
    } else {
        $assigned_value = null;
        if ($assigned_to != '') {
            $assigned_value = (int) $assigned_to;
        }

        $due_value = null;
        if ($due_date != '') {
            $due_value = $due_date;
        }

        if ($task) {
            $stmt = $pdo->prepare('UPDATE tasks SET title = ?, description = ?, assigned_to = ?, status = ?, priority = ?, due_date = ? WHERE id = ?');
            $stmt->execute([$title, $description, $assigned_value, $status, $priority, $due_value, $task_id]);
        } else {
            $stmt = $pdo->prepare('INSERT INTO tasks (project_id, title, description, assigned_to, status, priority, due_date) VALUES (?, ?, ?, ?, ?, ?, ?)');
            $stmt->execute([$project_id, $title, $description, $assigned_value, $status, $priority, $due_value]);
        }

        header('Location: project_view.php?project_id=' . $project_id);
        exit;
    }
}
?>
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title><?php echo $task ? 'Edit task' : 'New task'; ?></title>
  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body>
  <div class="container mt-4" style="max-width: 600px;">
    <p class="text-muted mb-1">Project: <?php echo htmlspecialchars($project['title']); ?></p>
    <h1 class="h3 mb-3"><?php echo $task ? 'Edit task' : 'New task'; ?></h1>

    <?php if ($error != '') { ?>
      <div class="alert alert-danger"><?php echo $error; ?></div>
    <?php } ?>

    <form method="post"><?php echo csrf_field(); ?>
      <input type="hidden" name="action" value="save">

      <div class="mb-3">
        <label for="title" class="form-label">Title</label>
        <input type="text" class="form-control" id="title" name="title" value="<?php echo htmlspecialchars($title); ?>" required>
      </div>

      <div class="mb-3">
        <label for="description" class="form-label">Description</label>
        <textarea class="form-control" id="description" name="description" rows="3"><?php echo htmlspecialchars($description); ?></textarea>
      </div>

      <div class="row">
        <div class="col-md-6 mb-3">
          <label for="assigned_to" class="form-label">Assigned to</label>
          <select class="form-select" id="assigned_to" name="assigned_to">
            <option value="">Nobody</option>
            <?php foreach ($members as $member) { ?>
              <option value="<?php echo $member['id']; ?>" <?php if ($assigned_to == $member['id']) { echo 'selected'; } ?>>
                <?php echo htmlspecialchars($member['full_name']); ?>
              </option>
            <?php } ?>
          </select>
        </div>

        <div class="col-md-6 mb-3">
          <label for="due_date" class="form-label">Due date</label>
          <input type="date" class="form-control" id="due_date" name="due_date" value="<?php echo htmlspecialchars($due_date); ?>">
        </div>

        <div class="col-md-6 mb-3">
          <label for="status" class="form-label">Status</label>
          <select class="form-select" id="status" name="status">
            <option value="pending" <?php if ($status == 'pending') { echo 'selected'; } ?>>Pending</option>
            <option value="in_progress" <?php if ($status == 'in_progress') { echo 'selected'; } ?>>In progress</option>
            <option value="completed" <?php if ($status == 'completed') { echo 'selected'; } ?>>Completed</option>
          </select>
        </div>

        <div class="col-md-6 mb-3">
          <label for="priority" class="form-label">Priority</label>
          <select class="form-select" id="priority" name="priority">
            <option value="low" <?php if ($priority == 'low') { echo 'selected'; } ?>>Low</option>
            <option value="medium" <?php if ($priority == 'medium') { echo 'selected'; } ?>>Medium</option>
            <option value="high" <?php if ($priority == 'high') { echo 'selected'; } ?>>High</option>
          </select>
        </div>
      </div>

      <button type="submit" class="btn btn-primary"><?php echo $task ? 'Save changes' : 'Create task'; ?></button>
      <a href="project_view.php?project_id=<?php echo $project_id; ?>" class="btn btn-outline-secondary">Cancel</a>
    </form>

    <?php if ($can_delete) { ?>
      <hr>
      <form method="post" onsubmit="return confirm('Delete this task?');"><?php echo csrf_field(); ?>
        <input type="hidden" name="action" value="delete">
        <button type="submit" class="btn btn-outline-danger btn-sm">Delete task</button>
      </form>
    <?php } ?>
  </div>
</body>
</html>
