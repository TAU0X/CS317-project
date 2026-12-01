<?php
require_once __DIR__ . '/includes/auth_check.php';
require_once __DIR__ . '/includes/functions.php';
require_once __DIR__ . '/includes/project_access.php';

if (!verify_csrf()) {
    http_response_code(400);
    echo json_encode(['ok' => false, 'message' => 'Invalid or expired page. Please reload.']);
    exit;
}

header('Content-Type: application/json; charset=utf-8');

$taskId = (int) ($_POST['task_id'] ?? 0);
$status = trim((string) ($_POST['status'] ?? ''));

if ($taskId <= 0 || !in_array($status, ['pending', 'in_progress', 'completed'], true)) {
    echo json_encode(['ok' => false, 'message' => 'Invalid task or status.']);
    exit;
}

$check = $pdo->prepare('SELECT project_id FROM tasks WHERE id = ?');
$check->execute([$taskId]);
$taskProject = (int) $check->fetchColumn();
if ($taskProject <= 0 || !can_access_project($pdo, current_user_id(), $taskProject)) {
    http_response_code(403);
    echo json_encode(['ok' => false, 'message' => 'Access denied.']);
    exit;
}

$stmt = $pdo->prepare("UPDATE tasks SET status = :status WHERE id = :id");
$ok = $stmt->execute([
    'status' => $status,
    'id'     => $taskId,
]);

echo json_encode(['ok' => (bool) $ok]);