<?php
require_once __DIR__ . '/includes/auth_check.php';
require_once __DIR__ . '/includes/functions.php';

header('Content-Type: application/json; charset=utf-8');

$stats = get_task_stats($pdo, current_user_id(), current_user_role());
echo json_encode($stats);