<?php
require_once __DIR__ . '/includes/auth_check.php';
require_once __DIR__ . '/includes/functions.php';
require_once __DIR__ . '/includes/project_access.php';

header('Content-Type: application/json; charset=utf-8');

$projectId = (int) ($_GET['project_id'] ?? 0);
$q         = trim((string) ($_GET['q'] ?? ''));
$status    = trim((string) ($_GET['status'] ?? ''));
$priority  = trim((string) ($_GET['priority'] ?? ''));

if ($projectId <= 0) {
    echo json_encode(['tasks' => []]);
    exit;
}

if (!can_access_project($pdo, current_user_id(), $projectId)) {
    http_response_code(403);
    echo json_encode(['tasks' => []]);
    exit;
}

$sql = "
    SELECT t.id, t.title, t.description, t.priority, t.status, t.due_date,
           u.full_name AS assignee_name
    FROM tasks t
    LEFT JOIN users u ON t.assigned_to = u.id
    WHERE t.project_id = :pid
";
$params = ['pid' => $projectId];

if ($q !== '') {
    $sql .= " AND (t.title LIKE :q1 OR t.description LIKE :q2)";
    $params['q1'] = '%' . $q . '%';
    $params['q2'] = '%' . $q . '%';
}

if (in_array($status, ['pending', 'in_progress', 'completed'], true)) {
    $sql .= " AND t.status = :status";
    $params['status'] = $status;
}

if (in_array($priority, ['low', 'medium', 'high'], true)) {
    $sql .= " AND t.priority = :priority";
    $params['priority'] = $priority;
}

$sql .= " ORDER BY t.id DESC";

$stmt = $pdo->prepare($sql);
$stmt->execute($params);
$rows = $stmt->fetchAll();

$today = date('Y-m-d');
$result = [];
foreach ($rows as $r) {
    $result[] = [
        'id'            => (int) $r['id'],
        'title'         => $r['title'],
        'priority'      => $r['priority'],
        'status'        => $r['status'],
        'due_date'      => $r['due_date'],
        'assignee_name' => $r['assignee_name'] ?? 'Unassigned',
        'is_overdue'    => ($r['status'] !== 'completed') && !empty($r['due_date']) && ($r['due_date'] < $today),
    ];
}

echo json_encode(['tasks' => $result]);